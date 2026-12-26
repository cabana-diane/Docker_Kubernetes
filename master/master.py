import os
import time
import random
import redis

REDIS_HOST = os.getenv("REDIS_HOST", "redis-service")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
STREAM_NAME = os.getenv("STREAM_NAME", "invoice_stream")
GROUP_NAME = os.getenv("GROUP_NAME", "invoice_workers")
RESULTS_KEY = os.getenv("RESULTS_KEY", "invoice_results")
PROCESSED_SET = os.getenv("PROCESSED_SET", "processed_task_ids")
TOTAL_TASKS = int(os.getenv("TOTAL_TASKS", "20000"))

def generate_invoice_xml(task_id: int) -> str:
    rng = random.Random(42 + task_id)
    subtotal = round(rng.uniform(10.0, 5000.0), 2)
    tax = round(subtotal * 0.18, 2)
    total = round(subtotal + tax, 2)
    return (
        f'<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">'
        f'<soap:Body><Invoice id="{task_id}">'
        f'<Subtotal>{subtotal:.2f}</Subtotal>'
        f'<Tax>{tax:.2f}</Tax>'
        f'<Total>{total:.2f}</Total>'
        f'</Invoice></soap:Body></soap:Envelope>'
    )

def main():
    r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
    while True:
        try:
            r.ping()
            break
        except redis.ConnectionError:
            print(f"[MASTER] Esperando a Redis en {REDIS_HOST}:{REDIS_PORT}...")
            time.sleep(2)

    # Limpiar estado previo para que cada corrida sea limpia
    print("[MASTER] Limpiando estado previo en Redis...")
    r.delete(STREAM_NAME, RESULTS_KEY, PROCESSED_SET)
    r.xgroup_create(STREAM_NAME, GROUP_NAME, id="0", mkstream=True)

    print(f"[MASTER] Encolando {TOTAL_TASKS} tareas en '{STREAM_NAME}'...")
    t0 = time.perf_counter()

    pipe = r.pipeline()
    for task_id in range(1, TOTAL_TASKS + 1):
        pipe.xadd(STREAM_NAME, {
            "task_id": str(task_id),
            "xml": generate_invoice_xml(task_id)
        })
        if task_id % 1000 == 0:
            pipe.execute()
    pipe.execute()
    enqueue_time = time.perf_counter() - t0
    print(f"[MASTER] Encolado completado en {enqueue_time:.2f} s. Esperando a los Workers...")

    last_log = 0.0
    while True:
        done = r.scard(PROCESSED_SET)
        now = time.monotonic()
        if now - last_log >= 2.0 or done >= TOTAL_TASKS:
            pct = (done / TOTAL_TASKS) * 100
            print(f"[MASTER] Progreso: {done}/{TOTAL_TASKS} ({pct:.1f}%)")
            last_log = now
        if done >= TOTAL_TASKS:
            break
        time.sleep(0.5)

    total_elapsed = time.perf_counter() - t0
    results = r.hgetall(RESULTS_KEY)
    count = int(results.get("count", 0))
    tax_cents = int(results.get("tax_cents", 0))
    total_cents = int(results.get("total_cents", 0))

    print("=" * 50)
    print(f"RESULTADO DISTRIBUIDO CONSOLIDADO")
    print(f"Procesados       : {count}")
    print(f"Impuesto Total   : {tax_cents / 100:.2f}")
    print(f"Monto Total      : {total_cents / 100:.2f}")
    print(f"Tiempo Total (Tp): {total_elapsed:.4f} s")
    print(f"Throughput       : {count / total_elapsed:.2f} tareas/s")
    print("=" * 50)

if __name__ == "__main__":
    main()