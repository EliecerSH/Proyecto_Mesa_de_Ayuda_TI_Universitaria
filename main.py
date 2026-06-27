from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
import uuid

from agent import invoke_agent, memory_manager
from rag import add_documents_to_vectorstore

app = FastAPI(
    title="Agente Soporte TI Universitario - EP2",
    description="Agente LangChain funcional con memoria y planificación ReAct",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Modelos Pydantic
# ---------------------------------------------------------------------------

class TicketRequest(BaseModel):
    question: str
    session_id: Optional[str] = None  # Si None, se genera automáticamente


class KnowledgeRequest(BaseModel):
    texts: list[str]


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.post("/ask")
def ask_agent(req: TicketRequest):
    """
    Endpoint principal: procesa un ticket usando el agente con memoria.

    El agente planifica autónomamente qué herramientas invocar (ReAct):
    1. Clasifica y responde (Nivel 1)
    2. Escala si es necesario (Nivel 2)
    3. Registra la solución (memoria largo plazo)

    La memoria corto plazo (chat_history) mantiene coherencia entre turnos.
    """
    session_id = req.session_id or str(uuid.uuid4())
    try:
        result = invoke_agent(req.question, session_id)
        return {
            "session_id": session_id,
            "respuesta": result["output"],
            "session_info": result["session_info"],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/session/{session_id}")
def get_session_info(session_id: str):
    """Retorna el estado de memoria corto plazo de una sesión."""
    history = memory_manager.get_history(session_id)
    return {
        "session_id": session_id,
        "turns": len(history) // 2,
        "history": [
            {"role": "human" if i % 2 == 0 else "ai", "content": msg.content}
            for i, msg in enumerate(history)
        ]
    }


@app.delete("/session/{session_id}")
def clear_session(session_id: str):
    """Limpia la memoria corto plazo de una sesión."""
    memory_manager.clear_session(session_id)
    return {"message": f"Sesión {session_id} eliminada."}


@app.post("/knowledge")
def add_knowledge(req: KnowledgeRequest):
    """
    Agrega nuevo conocimiento a la base vectorial en tiempo real.
    Actualiza la memoria largo plazo sin reiniciar el sistema.
    """
    if not req.texts:
        raise HTTPException(status_code=400, detail="Lista de textos vacía.")
    count = add_documents_to_vectorstore(req.texts)
    return {"message": f"{count} fragmentos añadidos a la base de conocimiento."}


@app.get("/health")
def health_check():
    return {"status": "ok", "version": "2.0.0"}


# ---------------------------------------------------------------------------
# Punto de entrada
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=False)
