# Sistema Distribuido Master-Worker en Kubernetes (20,000 XML/SOAP)

Implementación de una arquitectura paralela **Master-Worker** contenerizada con **Docker** y orquestada en **Kubernetes** usando **Redis Streams** como broker de mensajería asíncrona, para procesar en paralelo **20,000 comprobantes XML/SOAP simulados**.

## Arquitectura y Estructura
* `sequential/` — Ejecución secuencial de referencia en memoria local.
* `master/` — Job coordinador que limpia Redis, encola las 20,000 tareas y consolida los resultados.
* `worker/` — Deployment escalable ($P = 1, 2, 4$) con `XREADGROUP`, recuperación de tareas huérfanas (`XAUTOCLAIM`) y script **Lua atómico** (`SADD` + `HINCRBY` + `XACK`) para garantizar *exactly-once*.
* `k8s/` — Manifiestos YAML (`configmap.yaml`, `redis.yaml`, `worker-deployment.yaml`, `master-job.yaml`).
* `benchmark/` — Script `plot_metrics.py` y gráfico comparativo de desempeño (`benchmark_resultados.png`).

## Resultados de Desempeño (20,000 comprobantes)

| Configuración | $P$ | Tiempo ($T_p$) | Speedup ($S_p$) | Eficiencia ($E_p$) | Throughput (tareas/s) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Secuencial** | — | 2.5861 s | — | — | 7,733.65 |
| **Distribuido** | 1 | 54.8736 s | 1.00x | 100.0% | 364.47 |
| **Distribuido** | 2 | 31.9670 s | 1.72x | 85.8% | 625.65 |
| **Distribuido** | 4 | 27.3031 s | 2.01x | 50.2% | 732.52 |

**Validación exacta (Secuencial = Distribuido):**
* Procesados: `20000`
* Impuesto Total: `8900884.71`
* Monto Total: `58350253.78`

## Despliegue en Kubernetes
```bash
# Construir imágenes
docker build -t distributed-master:v1 ./master
docker build -t distributed-worker:v1 ./worker

# Desplegar todo el clúster
kubectl apply -f k8s/

# Escalar workers (1, 2 o 4 réplicas)
kubectl scale deployment worker-deployment --replicas=4

# Ver resultados del Master
kubectl logs -f job/master-job

# Prueba de tolerancia a fallos (eliminar un worker en vivo)
kubectl delete pod -l app=worker --wait=false
