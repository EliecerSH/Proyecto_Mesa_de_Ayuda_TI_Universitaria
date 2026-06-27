# Protocolo de Seguridad y Uso Responsable

EP3 ISY0101 - Ingenieria de Soluciones con IA. Agente de soporte TI universitario (Mesa de Ayuda).

## 1. Privacidad y datos personales

- Los tickets pueden contener datos personales (nombres, correos institucionales, RUT en casos de validacion de identidad). Se aplican los principios de la Ley 19.628 sobre Proteccion de la Vida Privada (Chile): finalidad, minimizacion y conservacion limitada de los datos.
- Los logs de observabilidad (`logs/observability_log.jsonl`) truncan el contenido del ticket a 120 caracteres (`ticket_excerpt`) y la salida a 160 caracteres (`output_excerpt`); no se almacena el ticket completo ni metadatos de identidad en el log de metricas.
- Se recomienda anonimizar o seudonimizar el campo `ticket_excerpt` (por ejemplo, enmascarar correos y RUT con regex) antes de exponer el dashboard a personal no autorizado.
- Acceso al dashboard (`dashboard_streamlit.py`) y a los logs debe restringirse al personal de TI Nivel 1/2 y a quien audite el sistema (docente evaluador), mediante autenticacion de red interna o despliegue detras de VPN institucional; no se expone publicamente.

## 2. Uso responsable del modelo de lenguaje

- El agente opera bajo el principio de "respuesta asistida, no autonoma vinculante": las respuestas de Nivel 1 son sugerencias; los casos complejos o de alto impacto se escalan a personal humano de Nivel 2 (`escalar_a_soporte_nivel2`), preservando supervision humana ("human-in-the-loop").
- El prompt del sistema restringe al LLM a usar unicamente el contexto recuperado por RAG para responder (mitigacion de alucinaciones); cuando el contexto es insuficiente, el agente debe declarar que escalara el caso en lugar de inventar una solucion.
- Las metricas de precision y consistencia (modulo `observability.py`) permiten auditar de forma continua si el modelo mantiene un desempeno aceptable y detectar sesgos sistematicos de clasificacion por categoria (ver `compute_metrics()["por_step"]`).

## 3. Seguridad tecnica

- Credenciales del proveedor de LLM (`GITHUB_TOKEN`) se gestionan via variables de entorno (`.env`, excluido de control de versiones) y nunca se registran en los logs de trazabilidad.
- El modo simulado de pruebas (`run_observability_tests.py`) permite ejercitar y auditar el pipeline de observabilidad sin exponer credenciales reales ni generar costos de API, reduciendo superficie de riesgo en entornos de desarrollo/CI.
- Las excepciones se capturan dentro de `traced_step` (try/except) para evitar que fallos de un componente (por ejemplo, timeout de Chroma DB) detengan el servicio completo; el error queda trazado con `trace_id` para su revision.

## 4. Transparencia y trazabilidad

- Cada evento de log incluye `trace_id` (identifica toda la secuencia de pasos de un mismo ticket) y `session_id`, permitiendo reconstruir el recorrido completo de una solicitud ante una auditoria o reclamo de un usuario.
- El dashboard expone una vista filtrable de trazas con error (seccion "Trazabilidad - puntos criticos de falla"), facilitando rendicion de cuentas sobre decisiones automatizadas.

## 5. Retencion y limpieza de datos

- Se recomienda una politica de retencion de `logs/observability_log.jsonl` de 90 dias, tras lo cual los eventos deben archivarse de forma agregada (sin texto de ticket) o eliminarse, conforme al principio de minimizacion de datos.
