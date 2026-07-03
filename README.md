# Agente de Soporte TI Universitario — EP2 + EP3 (Observabilidad)

**ISY0101 · Ingeniería de Soluciones con IA**  
**Estudiante:** Eliecer Salgado  
**Docente:** Claudio González  

---

## Descripción

Agente LangChain funcional que automatiza la atención de tickets de soporte TI universitario. Evoluciona el pipeline RAG de EP1 hacia un **agente con herramientas, memoria y planificación autónoma** (EP2), y en EP3 se instrumenta con una **capa de observabilidad y trazabilidad** (métricas de precisión, latencia, consistencia, tasa de error y uso de recursos) y un **dashboard de monitoreo**.

Informe técnico EP3: `Informe_3_EP3_ISY0101.docx`. Protocolo de seguridad y uso responsable: `security_policy.md`.

---

## Arquitectura del Sistema

```
┌─────────────────────────────────────────────────────────────────┐
│                        USUARIO / FRONTEND                        │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP POST /ask
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FASTAPI BACKEND (main.py)                      │
│   - Gestión de sesiones    - Enrutamiento de requests            │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   AGENT EXECUTOR (agent.py)                       │
│                                                                   │
│   ┌─────────────────┐     ┌───────────────────────────────────┐ │
│   │  MEMORIA CORTO  │     │      LLM: GPT-4o-mini             │ │
│   │    PLAZO        │◄───►│   (Planificación ReAct)           │ │
│   │  chat_history   │     └──────────────┬────────────────────┘ │
│   │  (por sesión,   │                    │ Decide qué tool usar  │
│   │  ventana=10)    │                    ▼                       │
│   └─────────────────┘   ┌───────────────────────────────────┐   │
│                          │         HERRAMIENTAS              │   │
│                          │                                   │   │
│                          │  1. buscar_en_base_conocimiento   │   │
│                          │  2. clasificar_y_responder_ticket │   │
│                          │  3. escalar_a_soporte_nivel2      │   │
│                          │  4. registrar_solucion            │   │
│                          └──────────────┬────────────────────┘   │
└─────────────────────────────────────────┼───────────────────────┘
                                          │
                                          ▼
┌─────────────────────────────────────────────────────────────────┐
│              MEMORIA LARGO PLAZO — RAG (rag.py)                   │
│                                                                   │
│   ┌─────────────────────────┐   ┌──────────────────────────┐    │
│   │  Chroma DB (disco)      │   │  text-embedding-3-small   │    │
│   │  - Fragmentos indexados │◄──│  (vectorización semántica)│    │
│   │  - Similitud coseno     │   └──────────────────────────┘    │
│   │  - Persistencia entre   │                                    │
│   │    sesiones             │   ┌──────────────────────────┐    │
│   └─────────────────────────┘   │  data/info.txt           │    │
│                                  │  data/tickets_resueltos  │    │
│                                  │  .jsonl                  │    │
│                                  └──────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

### Flujo de Decisión del Agente (ReAct)

```
Ticket recibido
     │
     ▼
¿Necesita contexto? ──YES──► buscar_en_base_conocimiento
     │                              │
     ▼                              ▼
clasificar_y_responder_ticket ◄─────┘
     │
     ├── ¿Caso complejo/crítico? ──YES──► escalar_a_soporte_nivel2
     │                                          │
     └── registrar_solucion ◄──────────────────┘
```

---

## Estructura del Proyecto

```
rag-agente-ep2/
├── agent.py          # Agente LangChain: tools + memoria + ReAct
├── main.py           # FastAPI backend con gestión de sesiones
├── rag.py            # Pipeline RAG (memoria largo plazo)
├── planning.py       # Estrategias de planificación (demo IL2.3)
├── data/
│   ├── info.txt      # Base de conocimiento institucional
│   └── tickets_resueltos.jsonl  # Log de soluciones (auto-generado)
├── chroma_db/        # Base vectorial persistente (auto-generado)
├── frontend_mesa_ayuda.html
├── .env.example
├── requirements.txt
│
│   # --- EP3: Observabilidad y trazabilidad ---
├── observability.py              # Instrumentación: traced_step, TraceLogger, compute_metrics
├── eval_dataset.py                # Dataset de evaluación con variabilidad (consistencia/precisión)
├── run_observability_tests.py     # Arnés de pruebas (modo REAL o SIMULADO) -> genera logs/
├── dashboard_streamlit.py         # Dashboard interactivo de monitoreo (Streamlit)
├── generar_graficos_informe.py    # Genera charts/ (PNG estáticos) para el informe escrito
├── logs/
│   └── observability_log.jsonl    # Evidencia de pruebas (JSONL, auto-generado)
├── charts/                        # Gráficos estáticos generados (evidencia visual)
├── security_policy.md             # Protocolo de seguridad y uso responsable (IE6)
├── Informe_3_EP3_ISY0101.docx     # Informe técnico EP3 (máx. 5 páginas)
└── README.md
```

---

## Requisitos

- Python 3.10+
- Cuenta GitHub con acceso a GitHub Models (GPT-4o-mini + text-embedding-3-small)

---

## Instalación

```bash
# 1. Clonar repositorio
git clone https://github.com/<usuario>/rag-agente-ep2.git
cd rag-agente-ep2

# 2. Crear entorno virtual
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows

# 3. Instalar dependencias
pip install -r requirements.txt
pip install streamlit
pip install -U langchain-chroma
pip install matplotlib

# 4. Configurar variables de entorno
cp .env.example .env
# Editar .env con tu GITHUB_TOKEN
```

---

## Configuración (.env)

```env
GITHUB_TOKEN=ghp_xxxxxxxxxxxxxxxxxxxx
OPENAI_BASE_URL=https://models.inference.ai.azure.com
OPENAI_EMBEDDINGS_URL=https://models.inference.ai.azure.com
```

---

## Ejecución

```bash
# Iniciar el servidor
python main.py
# → Servidor en http://127.0.0.1:8000

# Abrir frontend
# → Abrir frontend_mesa_ayuda.html en navegador

# Demo de planificación
python planning.py

# API interactiva (Swagger)
# → http://127.0.0.1:8000/docs
```

---

## Uso de la API

### Enviar ticket (con sesión persistente)
```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "No puedo acceder a Moodle", "session_id": "user-001"}'
```

### Consultar historial de sesión
```bash
curl http://127.0.0.1:8000/session/user-001
```

### Agregar nuevo conocimiento
```bash
curl -X POST http://127.0.0.1:8000/knowledge \
  -H "Content-Type: application/json" \
  -d '{"texts": ["Nuevo procedimiento: para resetear token MFA contactar a soporte@universidad.cl"]}'
```

### comando de estadisticas de api
```bash
     -Generar datos de prueba (esto es obligatorio antes de ver cualquier gráfico)
     python(o py) run_observability_tests.py

     -Ver el dashboard interactivo
     python(o py) -m streamlit run dashboard_streamlit.py

     -Generar las imágenes estáticas (las que están en el Word)
     python(o py) generar_graficos_informe.py
```

---

## Dependencias principales

| Paquete | Versión | Uso |
|---------|---------|-----|
| langchain | ≥0.2 | Framework agente + tools |
| langch