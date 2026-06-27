import os
from dotenv import load_dotenv
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import CharacterTextSplitter
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_community.vectorstores import Chroma

load_dotenv()

CHROMA_PATH = "chroma_db"
DATA_PATH = "data/info.txt"


def get_embeddings() -> OpenAIEmbeddings:
    """Retorna el modelo de embeddings configurado con GitHub Models API."""
    return OpenAIEmbeddings(
        model="text-embedding-3-small",
        openai_api_key=os.getenv("GITHUB_TOKEN"),
        openai_api_base=os.getenv("OPENAI_EMBEDDINGS_URL"),
    )


def get_llm() -> ChatOpenAI:
    """Retorna el LLM (GPT-4o-mini) configurado con GitHub Models API."""
    return ChatOpenAI(
        model="gpt-4o-mini",
        openai_api_key=os.getenv("GITHUB_TOKEN"),
        openai_api_base=os.getenv("OPENAI_BASE_URL"),
        temperature=0,
    )


def build_or_load_vectorstore() -> Chroma:
    """
    Carga la base vectorial existente o la crea desde cero si no existe.
    La base vectorial persiste en disco (CHROMA_PATH), actuando como
    memoria de largo plazo semántica del agente.
    """
    embeddings = get_embeddings()

    if os.path.exists(CHROMA_PATH):
        print("[RAG] Cargando base vectorial existente...")
        return Chroma(
            persist_directory=CHROMA_PATH,
            embedding_function=embeddings
        )

    print("[RAG] Creando base vectorial por primera vez...")
    loader = TextLoader(DATA_PATH, encoding="utf-8")
    documents = loader.load()

    # chunk_size=500, chunk_overlap=50: equilibrio entre contexto y precisión
    splitter = CharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    docs = splitter.split_documents(documents)

    db = Chroma.from_documents(
        docs, embeddings, persist_directory=CHROMA_PATH
    )
    db.persist()
    print(f"[RAG] Base vectorial creada con {len(docs)} fragmentos.")
    return db


def get_retriever(k: int = 2):
    """
    Retorna el retriever configurado con búsqueda semántica por similitud coseno.
    k=4: recupera los 4 fragmentos más relevantes por consulta.
    """
    db = build_or_load_vectorstore()
    return db.as_retriever(
        search_type="similarity",
        search_kwargs={"k": k}
    )


def add_documents_to_vectorstore(texts: list[str]) -> int:
    """
    Agrega nuevos documentos a la base vectorial en tiempo de ejecución.
    Permite actualizar la memoria largo plazo sin reiniciar el sistema.
    Retorna el número de fragmentos añadidos.
    """
    embeddings = get_embeddings()
    db = build_or_load_vectorstore()

    splitter = CharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    from langchain_core.documents import Document
    raw_docs = [Document(page_content=t) for t in texts]
    chunks = splitter.split_documents(raw_docs)

    db.add_documents(chunks)
    db.persist()
    print(f"[RAG] {len(chunks)} fragmentos añadidos a la base vectorial.")
    return len(chunks)
