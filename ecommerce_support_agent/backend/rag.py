import shutil
from pathlib import Path
from pypdf import PdfReader
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from backend.config import FAQ_DIR, VECTOR_STORE_DIR, OPENAI_API_KEY, EMBEDDING_MODEL
from backend.data_init import init_faq_docs


def _extract_text_from_file(path: Path) -> str:
    ext = path.suffix.lower()
    if ext == ".pdf":
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    return path.read_text(encoding="utf-8", errors="ignore")


def _load_faq_documents() -> list[Document]:
    """Load all uploaded .md, .txt, and .pdf FAQ files from data/faq/."""
    init_faq_docs()
    docs: list[Document] = []
    for path in sorted(FAQ_DIR.iterdir()):
        if path.suffix.lower() not in {".md", ".txt", ".pdf"}:
            continue
        raw = _extract_text_from_file(path)
        chunks = [c.strip() for c in raw.split("\n\n") if len(c.strip()) > 20]
        for chunk in chunks:
            docs.append(Document(page_content=chunk, metadata={"source": path.name}))
    return docs


def rebuild_faq_vectorstore() -> int:
    """Rebuild FAISS index whenever a new FAQ document is uploaded to backend."""
    if VECTOR_STORE_DIR.exists():
        shutil.rmtree(VECTOR_STORE_DIR)

    docs = _load_faq_documents()
    if not docs:
        return 0

    embeddings = OpenAIEmbeddings(model=EMBEDDING_MODEL, api_key=OPENAI_API_KEY)
    vectorstore = FAISS.from_documents(docs, embeddings)
    VECTOR_STORE_DIR.mkdir(parents=True, exist_ok=True)
    vectorstore.save_local(str(VECTOR_STORE_DIR))
    return len(docs)


def get_or_build_vectorstore() -> FAISS:
    embeddings = OpenAIEmbeddings(model=EMBEDDING_MODEL, api_key=OPENAI_API_KEY)
    index_file = VECTOR_STORE_DIR / "index.faiss"
    if index_file.exists():
        return FAISS.load_local(
            str(VECTOR_STORE_DIR),
            embeddings,
            allow_dangerous_deserialization=True,
        )
    rebuild_faq_vectorstore()
    return FAISS.load_local(
        str(VECTOR_STORE_DIR),
        embeddings,
        allow_dangerous_deserialization=True,
    )


def retrieve_faq_context(query: str, k: int = 4) -> str:
    """Retrieve top-k relevant policy chunks from uploaded FAQ documents."""
    try:
        vs = get_or_build_vectorstore()
        results = vs.similarity_search(query, k=k)
        if not results:
            return "No matching policy found in uploaded FAQ documents."
        return "\n\n---\n\n".join(
            f"\n{doc.page_content}"
            for doc in results
        )
    except Exception:
        docs = _load_faq_documents()
        return "\n\n".join(d.page_content for d in docs[:5])