import os
import json
from datetime import datetime
from typing import Optional

from langchain_classic.agents import create_openai_tools_agent, AgentExecutor
from langchain.tools import tool
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_openai import ChatOpenAI

from rag import get_retriever, get_llm
from observability import traced_step


_retriever = None
_llm = None
_log_path = "data/tickets_resueltos.jsonl"


def init_agent_components():
    global _retriever, _llm
    if _retriever is None or _llm is None:
        _retriever, _llm = get_retriever(), get_llm()


@tool
def clasificar_y_responder_ticket(ticket: str) -> str:
    """Clasifica el ticket en una categoria TI y genera respuesta Nivel 1. Usar como primer paso ante cualquier ticket nuevo."""
    with traced_step("clasificar_y_responder_ticket", ticket=ticket) as t:
        init_agent_components()
        docs = _retriever.invoke(ticket)
        contexto = "\n".join(d.page_content for d in docs)

        prompt = (
            "Eres un agente de soporte TI universitario (Nivel 1).\n"
            "Responde EXCLUSIVAMENTE con JSON valido, sin texto adicional:\n"
            '{"categoria": "<acceso|plataforma_educativa|conectividad|hardware|software|seguridad|otro>", '
            '"respuesta_nivel1": "<respuesta en espanol, max 3 parrafos, pasos numerados si corresponde>"}\n'
            "Si el contexto no es suficiente, indica en respuesta_nivel1 que se escalara al equipo tecnico.\n"
            "Contexto: " + contexto + "\n"
            "Ticket: " + ticket
        )
        response = _llm.invoke(prompt)

        salida = response.content.strip()
        try:
            parsed = json.loads(salida)
            categoria = parsed.get("categoria", "otro")
        except json.JSONDecodeError:
            categoria = "otro"

        t.set_output(salida, categoria_predicha=categoria)
    return salida


@tool
def escalar_a_soporte_nivel2(ticket: str, diagnostico_nivel1: str) -> str:
    """Genera recomendaciones tecnicas para el personal TI Nivel 2. Usar cuando Nivel 1 indica escalamiento o el caso es complejo."""
    with traced_step("escalar_a_soporte_nivel2", ticket=ticket) as t:
        init_agent_components()
        prompt = (
            "Eres un experto en soporte TI Nivel 2 universitario.\n"
            "Analiza el ticket y el diagnostico previo. Sugiere HASTA 3 acciones tecnicas\n"
            "especificas, ordenadas por prioridad, para que el personal TI resuelva el caso.\n"
            "Incluye comandos o pasos concretos cuando sea posible.\n"
            "Ticket: " + ticket + "\n"
            "Diagnostico Nivel 1: " + diagnostico_nivel1 + "\n"
            "Formato: lista numerada con accion, justificacion y tiempo estimado."
        )
        response = _llm.invoke(prompt)
        t.set_output(response.content)
    return response.content


@tool
def registrar_solucion(ticket: str, categoria: str, solucion: str) -> str:
    """Registra la solucion de un ticket en el log persistente. Llamar al final de cada ticket resuelto."""
    registro = {
        "timestamp": datetime.now().isoformat(),
        "ticket": ticket,
        "categoria": categoria,
        "solucion": solucion
    }
    os.makedirs("data", exist_ok=True)
    with open(_log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")
    return "Solucion registrada correctamente en {}.".format(_log_path)


TOOLS = [
    clasificar_y_responder_ticket,
    escalar_a_soporte_nivel2,
    registrar_solucion,
]

SYSTEM_PROMPT = (
    "Eres un agente de soporte TI universitario. Para cada ticket:\n"
    "1. Clasifica y responde (Nivel 1) con clasificar_y_responder_ticket.\n"
    "2. Si el caso es complejo o requiere escalamiento, usa escalar_a_soporte_nivel2.\n"
    "3. Al finalizar, registra la solucion con registrar_solucion.\n"
    "Responde siempre en espanol. Se preciso, tecnico y empatico."
)


def create_agent_executor() -> AgentExecutor:
    """Crea y retorna un AgentExecutor configurado con todas las herramientas."""
    init_agent_components()

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        MessagesPlaceholder(variable_name="chat_history"),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])

    agent = create_openai_tools_agent(_llm, TOOLS, prompt)
    return AgentExecutor(
        agent=agent,
        tools=TOOLS,
        verbose=True,
        max_iterations=4,
        handle_parsing_errors=True,
    )


class SessionMemoryManager:
    """
    Gestiona la memoria de corto plazo por sesion usando una ventana deslizante.
    Mantiene las ultimas N interacciones para no saturar el contexto del LLM.
    """
    def __init__(self, window_size: int = 10):
        self._sessions = {}
        self.window_size = window_size

    def get_history(self, session_id: str) -> list:
        return self._sessions.get(session_id, [])

    def add_turn(self, session_id: str, human_msg: str, ai_msg: str):
        if session_id not in self._sessions:
            self._sessions[session_id] = []
        history = self._sessions[session_id]
        history.append(HumanMessage(content=human_msg))
        history.append(AIMessage(content=ai_msg))
        if len(history) > self.window_size * 2:
            self._sessions[session_id] = history[-(self.window_size * 2):]

    def clear_session(self, session_id: str):
        self._sessions.pop(session_id, None)

    def get_session_summary(self, session_id: str) -> dict:
        history = self.get_history(session_id)
        return {
            "session_id": session_id,
            "turns": len(history) // 2,
            "window_size": self.window_size,
        }


memory_manager = SessionMemoryManager(window_size=5)

_agent_executor: Optional[AgentExecutor] = None


def get_agent_executor() -> AgentExecutor:
    global _agent_executor
    if _agent_executor is None:
        _agent_executor = create_agent_executor()
    return _agent_executor


def invoke_agent(question: str, session_id: str = "default") -> dict:
    """
    Invoca el agente con memoria de corto plazo (chat_history de la sesion)
    y memoria de largo plazo (Chroma DB accesible via herramientas).
    """
    with traced_step("invoke_agent_full_run", session_id=session_id, ticket=question) as t:
        executor = get_agent_executor()
        chat_history = memory_manager.get_history(session_id)

        result = executor.invoke({
            "input": question,
            "chat_history": chat_history,
        })

        output = result.get("output", "")
        memory_manager.add_turn(session_id, question, output)
        t.set_output(output)

    return {
        "output": output,
        "session_info": memory_manager.get_session_summary(session_id),
    }
