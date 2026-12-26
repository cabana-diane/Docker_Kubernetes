import os
import time
import random
import hashlib
import xml.etree.ElementTree as ET

TOTAL_TASKS = int(os.getenv("TOTAL_TASKS", "20000"))
HASH_ROUNDS = int(os.getenv("HASH_ROUNDS", "50"))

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

def process_invoice(xml_payload: str, hash_rounds: int = HASH_ROUNDS) -> tuple[int, int]:
    """Devuelve (tax_cents, total_cents) para evitar errores de redondeo flotante."""
    root = ET.fromstring(xml_payload)
    ns = {"soap": "http://schemas.xmlsoap.org/soap/envelope/"}
    invoice = root.find(".//Invoice", ns)
    if invoice is None:
        invoice = root.find(".//Invoice")

    tax_val = float(invoice.find("Tax").text)
    total_val = float(invoice.find("Total").text)

    # Carga de CPU simulada (validación de firma criptográfica)
    digest = xml_payload.encode("utf-8")
    for _ in range(hash_rounds):
        digest = hashlib.sha256(digest).digest()

    return round(tax_val * 100), round(total_val * 100)

def main():
    print(f"Iniciando ejecución secuencial para {TOTAL_TASKS} comprobantes...")
    t0 = time.perf_counter()

    total_tax_cents = 0
    total_amount_cents = 0
    processed = 0

    for task_id in range(1, TOTAL_TASKS + 1):
        xml_data = generate_invoice_xml(task_id)
        tax_c, tot_c = process_invoice(xml_data)
        total_tax_cents += tax_c
        total_amount_cents += tot_c
        processed += 1

    elapsed = time.perf_counter() - t0
    print("-" * 50)
    print(f"Procesados       : {processed}")
    print(f"Impuesto Total   : {total_tax_cents / 100:.2f}")
    print(f"Monto Total      : {total_amount_cents / 100:.2f}")
    print(f"Tiempo Secuencial: {elapsed:.4f} s")
    print(f"Throughput       : {processed / elapsed:.2f} tareas/s")
    print("-" * 50)

if __name__ == "__main__":
    main()