import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
FAQ_DIR = DATA_DIR / "faq"
UPLOADS_DIR = DATA_DIR / "uploads"
VECTOR_STORE_DIR = DATA_DIR / "faiss_index"

ORDERS_XLSX = DATA_DIR / "orders_master.xlsx"
PRODUCTS_XLSX = DATA_DIR / "products_catalog.xlsx"
CART_XLSX = DATA_DIR / "cart_queries.xlsx"
ESCALATIONS_XLSX = DATA_DIR / "escalations_log.xlsx"

FAQ_DIR.mkdir(parents=True, exist_ok=True)
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL_NAME = os.getenv("OPENAI_MODEL_NAME", os.getenv("MODEL", "gpt-4o-mini"))
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_EMAIL = os.getenv("SMTP_EMAIL", "")
SMTP_APP_PASSWORD = os.getenv("SMTP_APP_PASSWORD", "")
ESCALATION_TARGET_EMAIL = os.getenv("ESCALATION_TARGET_EMAIL", "")

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".pdf"}
ALLOWED_FAQ_EXTENSIONS = {".md", ".txt", ".pdf"}
MAX_FILE_SIZE_MB = 5

DEFAULT_USERS = [
    {"user_id": "U001", "user_name": "Aarav Sharma", "user_email": "aarav.sharma@example.com"},
    {"user_id": "U002", "user_name": "Priya Nair", "user_email": "priya.nair@example.com"},
    {"user_id": "U003", "user_name": "Karthik Rajan", "user_email": "karthik.rajan@example.com"},
    {"user_id": "U004", "user_name": "Ananya Iyer", "user_email": "ananya.iyer@example.com"},
    {"user_id": "U005", "user_name": "Vikram Menon", "user_email": "vikram.menon@example.com"},
    {"user_id": "U006", "user_name": "Meera Krishnan", "user_email": "meera.krishnan@example.com"},
    {"user_id": "U007", "user_name": "Rohan Verma", "user_email": "rohan.verma@example.com"},
    {"user_id": "U008", "user_name": "Divya Sundaram", "user_email": "divya.sundaram@example.com"},
    {"user_id": "U009", "user_name": "Siddharth Rao", "user_email": "siddharth.rao@example.com"},
    {"user_id": "U010", "user_name": "Sneha Pillai", "user_email": "sneha.pillai@example.com"},
]
