import os
import time
import socket
import hashlib
import xml.etree.ElementTree as ET
import redis

REDIS_HOST = os.getenv("REDIS_HOST", "redis-service")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
STREAM_NAME = os.getenv("STREAM_NAME", "invoice_stream")
GROUP_NAME = os.getenv("GROUP_NAME", "invoice_workers")
RESULTS_KEY = os.getenv("RESULTS_KEY", "invoice_results")
PROCESSED_SET = os.getenv("PROCESSED_SET", "processed_task_ids")
CLAIM_IDLE_MS = int(os.getenv("CLAIM_IDLE_MS", "10000"))
HASH_ROUNDS = int(os.getenv("HASH_ROUNDS", "50"))
CONSUMER_NAME = socket.gethostname()

# Script Lua atómico: evita condiciones de carrera y duplicados tras fallos
ATOMIC_COMMIT_LUA = """
local processed_set = KEYS[1]
local results_key = KEYS[2]
local stream_name = KEYS[3]

local group_name = ARGV[1]
local msg_id = ARGV[2]
local task_id = ARGV[3]
local tax_cents = tonumber(ARGV[4])
local total_cents = tonumber(ARGV[5])

local added = redis.call('SADD', processed_set, task_id)
if added == 1 then
    redis.call('HINCRBY', results_key, 'count', 1)
    redis.call('HINCRBY', results_key, 'tax_cents', tax_cents)
    redis.call('HINCRBY', results_key, 'total_cents', total_cents)
end
redis.call('XACK', stream_name, group_name, msg_id)
return added
"""

def connect_redis() -> redis.Redis:
    while True:
        try:
            r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
            r.ping()
            return r
        except redis.ConnectionError:
            print(f"[{CONSUMER_NAME}] Esperando a Redis en {REDIS_HOST}:{REDIS_PORT}...")
            time.sleep(2)

def ensure_group(r: redis.Redis):
    try:
        r.xgroup_create(STREAM_NAME, GROUP_NAME, id="0", mkstream=True)
    except redis.ResponseError as e:
        if "BUSYGROUP" not in str(e):
            raise

def process_invoice(xml_payload: str) -> tuple[int, int]:
    root = ET.fromstring(xml_payload)
    invoice = root.find(".//Invoice")
    tax_val = float(invoice.find("Tax").text)
    total_val = float(invoice.find("Total").text)

    digest = xml_payload.encode("utf-8")
    for _ in range(HASH_ROUNDS):
        digest = hashlib.sha256(digest).digest()

    return round(tax_val * 100), round(total_val * 100)

def handle_messages(r, commit_script, messages):
    for msg_id, fields in messages:
        if not fields:
            r.xack(STREAM_NAME, GROUP_NAME, msg_id)
            continue
        task_id = fields["task_id"]
        xml_payload = fields["xml"]
        tax_c, tot_c = process_invoice(xml_payload)
        commit_script(
            keys=[PROCESSED_SET, RESULTS_KEY, STREAM_NAME],
            args=[GROUP_NAME, msg_id, task_id, tax_c, tot_c],
        )

def main():
    r = connect_redis()
    ensure_group(r)
    commit_script = r.register_script(ATOMIC_COMMIT_LUA)
    print(f"[{CONSUMER_NAME}] Worker listo. Escuchando stream '{STREAM_NAME}'...")

    last_claim_check = 0.0
    while True:
        try:
            now = time.monotonic()
            # 1. Revisar tareas huérfanas de Pods que murieron (cada 2s)
            if now - last_claim_check >= 2.0:
                last_claim_check = now
                claimed = r.xautoclaim(
                    STREAM_NAME, GROUP_NAME, CONSUMER_NAME,
                    min_idle_time=CLAIM_IDLE_MS, start_id="0-0", count=50
                )
                # En redis-py, xautoclaim devuelve (next_id, messages, deleted_ids)
                if claimed and claimed[1]:
                    print(f"[{CONSUMER_NAME}] Reclamando {len(claimed[1])} tareas huérfanas...")
                    handle_messages(r, commit_script, claimed[1])

            # 2. Leer nuevas tareas en lotes de 25 para reducir latencia de red
            entries = r.xreadgroup(
                GROUP_NAME, CONSUMER_NAME,
                streams={STREAM_NAME: ">"}, count=25, block=1000
            )
            if entries:
                for _, messages in entries:
                    handle_messages(r, commit_script, messages)

        except redis.ConnectionError:
            print(f"[{CONSUMER_NAME}] Conexión perdida con Redis. Reconectando...")
            r = connect_redis()
            ensure_group(r)
            commit_script = r.register_script(ATOMIC_COMMIT_LUA)

if __name__ == "__main__":
    main()