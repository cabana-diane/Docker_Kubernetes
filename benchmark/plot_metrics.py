import matplotlib.pyplot as plt
import numpy as np

# Datos reales obtenidos en tus pruebas
t_sec = 2.5861
replicas = [1, 2, 4]
# tiempos_p = [54.8736, 31.9670, 32.7894]
tiempos_p = [54.8736, 31.9670, 27.3031]

total_tareas = 20000

# Cálculos de métricas paralelas
t1 = tiempos_p[0]
speedup = [t1 / tp for tp in tiempos_p]
eficiencia = [(s / p) * 100 for s, p in zip(speedup, replicas)]
throughput = [total_tareas / tp for tp in tiempos_p]

# Imprimir tabla resumen en consola
print("=" * 72)
print(f"{'Configuración':<18} {'P':<4} {'Tiempo (s)':<12} {'Speedup':<10} {'Efic. (%)':<12} {'Throughput':<12}")
print("-" * 72)
print(f"{'Secuencial':<18} {'-':<4} {t_sec:<12.4f} {'-':<10} {'-':<12} {total_tareas/t_sec:<12.2f}")
for p, tp, sp, ep, th in zip(replicas, tiempos_p, speedup, eficiencia, throughput):
    print(f"{'Distribuido':<18} {p:<4} {tp:<12.4f} {sp:<10.2f} {ep:<12.1f} {th:<12.2f}")
print("=" * 72)

# Crear figura con 2x2 subgráficos
fig, axs = plt.subplots(2, 2, figsize=(11, 8))
fig.suptitle("Análisis de Desempeño: Master-Worker en Kubernetes (20,000 XML/SOAP)", fontsize=13, fontweight="bold")

# 1. Tiempo de Ejecución (Tp)
axs[0, 0].bar([f"P={p}" for p in replicas], tiempos_p, color=["#4C72B0", "#55A868", "#C44E52"], width=0.5)
axs[0, 0].axhline(y=t_sec, color="black", linestyle="--", label=f"Secuencial ({t_sec:.2f} s)")
axs[0, 0].set_title("Tiempo Total de Ejecución (Tp)")
axs[0, 0].set_ylabel("Segundos (s)")
axs[0, 0].legend()
axs[0, 0].grid(axis="y", linestyle="--", alpha=0.5)
for i, v in enumerate(tiempos_p):
    axs[0, 0].text(i, v + 1.2, f"{v:.2f}s", ha="center", fontsize=9)

# 2. Speedup (Sp) vs Ideal
axs[0, 1].plot(replicas, speedup, marker="o", linewidth=2, color="#4C72B0", label="Speedup Real")
axs[0, 1].plot(replicas, replicas, linestyle="--", color="gray", label="Speedup Ideal")
axs[0, 1].set_title("Speedup Relativo (Sp = T1 / Tp)")
axs[0, 1].set_xlabel("Número de Workers (P)")
axs[0, 1].set_ylabel("Speedup (x)")
axs[0, 1].set_xticks(replicas)
axs[0, 1].legend()
axs[0, 1].grid(True, linestyle="--", alpha=0.5)
for x, y in zip(replicas, speedup):
    axs[0, 1].text(x, y + 0.12, f"{y:.2f}x", ha="center", fontsize=9)

# 3. Eficiencia Paralela (Ep)
axs[1, 0].bar([f"P={p}" for p in replicas], eficiencia, color=["#4C72B0", "#55A868", "#C44E52"], width=0.5)
axs[1, 0].set_title("Eficiencia Paralela (Ep = Sp / P)")
axs[1, 0].set_ylabel("Eficiencia (%)")
axs[1, 0].set_ylim(0, 115)
axs[1, 0].grid(axis="y", linestyle="--", alpha=0.5)
for i, v in enumerate(eficiencia):
    axs[1, 0].text(i, v + 2.5, f"{v:.1f}%", ha="center", fontsize=9)

# 4. Throughput
axs[1, 1].bar([f"P={p}" for p in replicas], throughput, color=["#4C72B0", "#55A868", "#C44E52"], width=0.5)
axs[1, 1].set_title("Throughput (Tareas por Segundo)")
axs[1, 1].set_ylabel("Tareas / s")
axs[1, 1].grid(axis="y", linestyle="--", alpha=0.5)
for i, v in enumerate(throughput):
    axs[1, 1].text(i, v + 15, f"{v:.1f}", ha="center", fontsize=9)

plt.tight_layout(rect=[0, 0.03, 1, 0.95])
plt.savefig("benchmark/benchmark_resultados.png", dpi=200)
print("\n[OK] Gráfico guardado en: benchmark/benchmark_resultados.png")