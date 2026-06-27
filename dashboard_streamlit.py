import json
import os

import pandas as pd
import streamlit as st

from observability import compute_metrics, LOG_PATH

st.set_page_config(page_title="Observabilidad - Mesa de Ayuda TI", layout="wide")


@st.cache_data(ttl=5)
def load_events():
    if not os.path.exists(LOG_PATH):
        return pd.DataFrame()
    rows = []
    with open(LOG_PATH, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    df = pd.DataFrame(rows)
    if not df.empty:
        df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df


st.title("Dashboard de Observabilidad - Agente Mesa de Ayuda TI")
st.caption(
    "EP3 ISY0101 - Metricas de precision, latencia, consistencia, tasa de error "
    "y uso de recursos, calculadas a partir de logs/observability_log.jsonl"
)

df = load_events()

if df.empty:
    st.warning(
        "No hay eventos registrados todavia. Ejecute `python run_observability_tests.py` "
        "o use el agente normalmente para generar logs/observability_log.jsonl."
    )
    st.stop()

metrics = compute_metrics()

st.subheader("1. Indicadores globales (KPIs)")
c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Eventos registrados", metrics["n_eventos"])
c2.metric("Latencia promedio", "{} ms".format(metrics["latencia_avg_ms"]))
c3.metric("Latencia p95", "{} ms".format(metrics["latencia_p95_ms"]))
c4.metric("Tasa de error", "{:.1%}".format(metrics["tasa_error_global"]))
c5.metric(
    "Precision de clasificacion",
    "{:.1%}".format(metrics["precision_clasificacion"]) if metrics["precision_clasificacion"] is not None else "N/D",
)
c6.metric(
    "Consistencia",
    "{:.1%}".format(metrics["consistencia_promedio"]) if metrics["consistencia_promedio"] is not None else "N/D",
)

c7, c8, c9 = st.columns(3)
c7.metric("Errores totales", metrics["n_errores"])
c8.metric("CPU promedio", "{}%".format(metrics["cpu_percent_avg"]))
c9.metric("Memoria promedio", "{} MB".format(metrics["memory_mb_avg"]))

st.divider()

st.subheader("2. Latencia y tasa de error por paso (herramienta)")
por_step = metrics["por_step"]
df_steps = pd.DataFrame([
    {"step": step, **vals} for step, vals in por_step.items()
])
colA, colB = st.columns(2)
with colA:
    st.bar_chart(df_steps.set_index("step")["latencia_avg_ms"])
    st.caption("Latencia promedio (ms) por paso/herramienta")
with colB:
    st.bar_chart(df_steps.set_index("step")["tasa_error"])
    st.caption("Tasa de error por paso/herramienta")

st.dataframe(df_steps, use_container_width=True)

st.divider()

st.subheader("3. Tendencia temporal de latencia")
df_sorted = df.sort_values("timestamp")
st.line_chart(df_sorted.set_index("timestamp")["latency_ms"])

st.divider()

st.subheader("4. Trazabilidad - puntos criticos de falla")
df_err = df[df["success"] == False]
if df_err.empty:
    st.success("No se registraron errores en la ventana de datos actual.")
else:
    st.error("{} eventos con error detectados. Detalle de trazas:".format(len(df_err)))
    st.dataframe(
        df_err[["trace_id", "session_id", "step", "ticket_excerpt", "error", "timestamp"]],
        use_container_width=True,
    )
    st.caption(
        "Cada fila es una traza completa (trace_id) que permite reconstruir la secuencia "
        "de pasos del agente hasta el punto de falla, cruzando con el log completo abajo."
    )

st.divider()

st.subheader("5. Filtro de trazas por sesion / step")
sesiones = sorted(df["session_id"].dropna().unique().tolist())
steps = sorted(df["step"].dropna().unique().tolist())
col1, col2 = st.columns(2)
sel_session = col1.selectbox("Sesion", ["(todas)"] + sesiones)
sel_step = col2.selectbox("Paso", ["(todos)"] + steps)

df_filtrado = df.copy()
if sel_session != "(todas)":
    df_filtrado = df_filtrado[df_filtrado["session_id"] == sel_session]
if sel_step != "(todos)":
    df_filtrado = df_filtrado[df_filtrado["step"] == sel_step]

st.dataframe(
    df_filtrado[["timestamp", "trace_id", "session_id", "step", "success",
                 "latency_ms", "categoria_predicha", "categoria_esperada", "error"]],
    use_container_width=True,
)

st.caption(
    "Fuente de datos: {} eventos en {}. Dashboard generado para EP3 ISY0101 - "
    "Ingenieria de Soluciones con IA.".format(len(df), LOG_PATH)
)
