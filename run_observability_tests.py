"""
run_observability_tests.py - EP3 ISY0101: Suite de evaluacion con observabilidad
==================================================================================
Ejecuta el dataset de evaluacion (eval_dataset.py) contra el agente y registra
cada invocacion con observability.traced_step, generando logs/observability_log.jsonl.

Dos modos de ejecucion:

  MODO REAL (recomendado para evaluacion del docente)
    Requiere un GITHUB_TOKEN valido en .env (ver README). En este modo se
    invocan las herramientas reales del agente (agent.py), que ya estan
    instrumentadas internamente con traced_step, y la latencia registrada
    es el tiempo de pared real de cada llamada al LLM/Chroma DB.

  MODO SIMULADO (fallback automatico si no hay GITHUB_TOKEN)
    Permite ejercitar todo el pipeline de observabilidad (metricas, logs,
    dashboard) sin necesidad de credenciales ni costo de API, util para
    desarrollo, CI o demostracion. Usa un clasificador local por palabras
    clave con variabilidad e inyeccion controlada de errores, y registra
    una latencia muestreada de distribuciones realistas (set_latency_override)
    en vez de dormir el tiempo real, para que la suite completa se ejecute en
    segundos conservando el realismo estadistico de las metricas.

Uso:
    python run_observability_tests.py
"""

import os
import random

from dotenv import load_dotenv

from eval_dataset import CASOS_EVALUACION
from observability import traced_step, get_logger, compute_metrics

load_dotenv()
REAL_MODE = bool(os.getenv("GITHUB_TOKEN"))

random.seed(42)  # semilla fija para reproducibilidad del modo simulado


PALABRAS_CLAVE = {
    "acceso": ["contrasena", "contraseña", "clave", "login", "bloqueado", "cuenta", "acceder"],
    "plataforma_educativa": ["moodle", "tarea", "prueba online", "plataforma", "curso"],
    "conectividad": ["wifi", "vpn", "internet", "red", "conexion", "conexión", "conectar"],
    "hardware": ["proyector", "computador", "impresora", "mouse", "teclado"],
    "software": ["software", "programa", "aplicacion", "aplicación", "se cierra", "simulacion", "simulación"],
    "seguridad": ["phishing", "sospechoso", "correo", "contraseña institucional"],
}


def _clasificar_simulado(ticket: str) -> str:
    """Heuristica de palabras clave que imita la clasificacion del LLM real,
    con una probabilidad de variabilidad (~12%) para representar la
    inconsistencia observada en LLMs ante temperature>0 o prompts ambiguos."""
    t = ticket.lower()
    candidatos = [cat for cat, kws in PALABRAS_CLAVE.items() if any(k in t for k in kws)]
    base = candidatos[0] if candidatos else "otro"

    if random.random() < 0.12:
        otras = [c for c in PALABRAS_CLAVE.keys() if c != base]
        base = random.choice(otras)
    return base


def _latencia_ms(step: str) -> float:
    """Muestrea una latencia (ms) de distribuciones inspiradas en tiempos
    tipicos de llamadas LLM reales (clasificacion mas rapida que generacion,
    escalamiento mas lento por incluir mas tokens de salida)."""
    rangos_ms = {
        "buscar_en_base_conocimiento": (150, 450),
        "clasificar_y_responder_ticket": (800, 2400),
        "escalar_a_soporte_nivel2": (1000, 2800),
        "registrar_solucion": (20, 80),
    }
    lo, hi = rangos_ms.get(step, (300, 1200))
    return round(random.uniform(lo, hi), 2)


def _ejecutar_caso_simulado(ticket, categoria_esperada, trace_id, session_id):
    with traced_step("eval_run_completo", session_id=session_id, ticket=ticket,
                      trace_id=trace_id, categoria_esperada=categoria_esperada) as t:

        with traced_step("buscar_en_base_conocimiento", session_id=session_id, ticket=ticket,
                          trace_id=trace_id) as t_rag:
            t_rag.set_latency_override(_latencia_ms("buscar_en_base_conocimiento"))
            if random.random() < 0.07:
                raise TimeoutError("Timeout simulado al consultar Chroma DB")
            t_rag.set_output("contexto recuperado (k=4)")

        with traced_step("clasificar_y_responder_ticket", session_id=session_id, ticket=ticket,
                          trace_id=trace_id, categoria_esperada=categoria_esperada) as t_cls:
            t_cls.set_latency_override(_latencia_ms("clasificar_y_responder_ticket"))
            if random.random() < 0.08:
                raise ValueError("Error de parsing simulado: el LLM no respondio en el formato esperado")
            categoria = _clasificar_simulado(ticket)
            t_cls.set_output("respuesta nivel 1 generada", categoria_predicha=categoria)

        if any(p in ticket.lower() for p in ["urgente", "caido", "caída", "crítico", "critico", "bloqueado"]):
            with traced_step("escalar_a_soporte_nivel2", session_id=session_id, ticket=ticket,
                              trace_id=trace_id) as t_esc:
                t_esc.set_latency_override(_latencia_ms("escalar_a_soporte_nivel2"))
                t_esc.set_output("recomendaciones nivel 2 generadas")

        with traced_step("registrar_solucion", session_id=session_id, ticket=ticket,
                          trace_id=trace_id) as t_reg:
            t_reg.set_latency_override(_latencia_ms("registrar_solucion"))
            t_reg.set_output("registrado en tickets_resueltos.jsonl")

        t.set_output("ok", categoria_predicha=categoria)


def _ejecutar_caso_real(ticket, categoria_esperada, trace_id, session_id):
    from agent import clasificar_y_responder_ticket
    import json as _json

    with traced_step("eval_run_completo", session_id=session_id, ticket=ticket,
                      trace_id=trace_id, categoria_esperada=categoria_esperada) as t:
        salida = clasificar_y_responder_ticket.invoke({"ticket": ticket})
        try:
            categoria = _json.loads(salida).get("categoria")
        except Exception:
            categoria = None
        t.set_output(salida, categoria_predicha=categoria)


def main():
    logger = get_logger()
    modo = "REAL (agente con GITHUB_TOKEN)" if REAL_MODE else "SIMULADO (sin credenciales)"
    print("Modo de ejecucion: " + modo)
    print("Log de salida: " + logger.path)
    print("")

    n_casos = 0
    for caso in CASOS_EVALUACION:
        for rep in range(caso["repeticiones"]):
            trace_id = "{}-{}".format(caso["grupo"], rep)
            session_id = "eval-{}".format(caso["grupo"])
            n_casos += 1
            try:
                if REAL_MODE:
                    _ejecutar_caso_real(caso["ticket"], caso["categoria_esperada"], trace_id, session_id)
                else:
                    _ejecutar_caso_simulado(caso["ticket"], caso["categoria_esperada"], trace_id, session_id)
            except Exception as e:
                print("  [ERROR controlado] caso={}: {}".format(trace_id, e))

    print("")
    print("{} invocaciones registradas en {}.".format(n_casos, logger.path))
    print("")
    print("Resumen de metricas:")
    metrics = compute_metrics()
    for k, v in metrics.items():
        if k != "por_step":
            print("  {}: {}".format(k, v))
    print("")
    print("Para ver el detalle por paso ejecute: python observability.py")
    print("Para visualizar el dashboard ejecute: streamlit run dashboard_streamlit.py")


if __name__ == "__main__":
    main()
