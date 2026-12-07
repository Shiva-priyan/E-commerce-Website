from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from backend.config import DEFAULT_USERS, FAQ_DIR, ALLOWED_FAQ_EXTENSIONS
from backend.data_init import initialize_all_data
from backend.storage import get_user_orders, get_user_cart
from backend.pipeline import process_chat_request
from backend.rag import rebuild_faq_vectorstore


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_all_data()
    yield


app = FastAPI(
    title="Multi-Agent E-Commerce Support API",
    version="2.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok"}


@app.get("/users")
def list_default_users() -> list[dict]:
    return DEFAULT_USERS


@app.get("/user/{user_id}/summary")
def user_snapshot(user_id: str) -> dict:
    """Return scoped orders and cart items for the Streamlit sidebar snapshot."""
    return {
        "orders": get_user_orders(user_id),
        "cart": get_user_cart(user_id),
    }


@app.post("/faq/upload")
async def upload_faq_document(faq_file: UploadFile = File(...)) -> dict:
    """Upload a FAQ policy document (.pdf, .md, .txt) to data/faq/ and rebuild the FAISS RAG index."""
    if not faq_file.filename:
        raise HTTPException(status_code=400, detail="No file provided.")

    ext = Path(faq_file.filename).suffix.lower()
    if ext not in ALLOWED_FAQ_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported FAQ format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_FAQ_EXTENSIONS))}",
        )

    dest = FAQ_DIR / Path(faq_file.filename).name
    dest.write_bytes(await faq_file.read())
    chunks_indexed = rebuild_faq_vectorstore()
    return {
        "status": "uploaded",
        "filename": dest.name,
        "indexed_chunks": chunks_indexed,
    }


@app.post("/chat")
async def chat_endpoint(
    user_id: str = Form(...),
    message: str = Form(...),
    attachment: UploadFile | None = File(default=None),
) -> dict:
    try:
        file_name = None
        file_bytes = None
        if attachment and attachment.filename:
            file_name = attachment.filename
            file_bytes = await attachment.read()

        return await process_chat_request(
            user_id=user_id,
            message=message,
            file_name=file_name,
            file_bytes=file_bytes,
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Agent execution error: {exc}")