import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from observability import compute_metrics, LOG_PATH

OUT_DIR = "charts"
os.makedirs(OUT_DIR, exist_ok=True)

with open(LOG_PATH, "r", encoding="utf-8") as f:
    eventos = [json.loads(l) for l in f if l.strip()]
df = pd.DataFrame(eventos)
df["timestamp"] = pd.to_datetime(df["timestamp"])
metrics = compute_metrics()

plt.rcParams.update({"font.size": 10})

# 1. KPIs globales (panel de tarjetas simulado con barras horizontales normalizadas)
fig, ax = plt.subplots(figsize=(7, 3.2))
kpis = {
    "Precision clasif.": metrics["precision_clasificacion"] or 0,
    "Consistencia": metrics["consistencia_promedio"] or 0,
    "Tasa de exito (1-error)": 1 - metrics["tasa_error_global"],
}
ax.barh(list(kpis.keys()), list(kpis.values()), color=["#4C72B0", "#55A868", "#C44E52"])
for i, (k, v) in enumerate(kpis.items()):
    ax.text(v + 0.01, i, "{:.1%}".format(v), va="center")
ax.set_xlim(0, 1.15)
ax.set_title("KPIs globales de observabilidad - Agente Mesa de Ayuda TI")
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "01_kpis_globales.png"), dpi=160)
plt.close(fig)

# 2. Latencia promedio por step
por_step = metrics["por_step"]
df_steps = pd.DataFrame([{"step": s, **v} for s, v in por_step.items()]).sort_values("latencia_avg_ms")
fig, ax = plt.subplots(figsize=(7, 3.2))
ax.barh(df_steps["step"], df_steps["latencia_avg_ms"], color="#4C72B0")
ax.set_xlabel("Latencia promedio (ms)")
ax.set_title("Latencia promedio por paso / herramienta del agente")
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "02_latencia_por_step.png"), dpi=160)
plt.close(fig)

# 3. Tasa de error por step
fig, ax = plt.subplots(figsize=(7, 3.2))
df_steps_e = df_steps.sort_values("tasa_error")
colors = ["#C44E52" if v > 0 else "#55A868" for v in df_steps_e["tasa_error"]]
ax.barh(df_steps_e["step"], df_steps_e["tasa_error"], color=colors)
ax.set_xlabel("Tasa de error")
ax.set_title("Tasa de error por paso / herramienta - puntos criticos de falla")
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "03_tasa_error_por_step.png"), dpi=160)
plt.close(fig)

# 4. Latencia en el tiempo (orden de ejecucion)
df_sorted = df.sort_values("timestamp").reset_index(drop=True)
fig, ax = plt.subplots(figsize=(7.5, 3))
colors_pts = ["#C44E52" if not s else "#4C72B0" for s in df_sorted["success"]]
ax.scatter(df_sorted.index, df_sorted["latency_ms"], c=colors_pts, s=14)
ax.set_xlabel("Orden de ejecucion del evento")
ax.set_ylabel("Latencia (ms)")
ax.set_title("Latencia por evento (rojo = error) - traza completa de la suite")
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "04_latencia_temporal.png"), dpi=160)
plt.close(fig)

# 5. Matriz de fallas: step x tipo de error
df_err = df[df["success"] == False].copy()
if not df_err.empty:
    df_err["tipo_error"] = df_err["error"].str.split(":").str[0]
    tabla = pd.crosstab(df_err["step"], df_err["tipo_error"])
    fig, ax = plt.subplots(figsize=(7, 2.5 + 0.4 * len(tabla)))
    im = ax.imshow(tabla.values, cmap="Reds")
    ax.set_xticks(range(len(tabla.columns)))
    ax.set_xticklabels(tabla.columns, rotation=20, ha="right")
    ax.set_yticks(range(len(tabla.index)))
    ax.set_yticklabels(tabla.index)
    for i in range(tabla.shape[0]):
        for j in range(tabla.shape[1]):
            ax.text(j, i, tabla.values[i, j], ha="center", va="center")
    ax.set_title("Matriz de puntos criticos de falla (paso x tipo de error)")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "05_matriz_fallas.png"), dpi=160)
    plt.close(fig)
else:
    print("Sin errores registrados; se omite matriz de fallas.")

print("Graficos generados en", OUT_DIR)
print(json.dumps(metrics, indent=2, ensure_ascii=False))
