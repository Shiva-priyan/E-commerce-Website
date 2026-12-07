# 🛍️ Multi-Agent E-Commerce Customer Support & Order Assistant (v2.2)

An end-to-end **Multi-Agent AI Customer Support Prototype** built with **CrewAI**, **FastAPI**, **Streamlit**, **FAISS RAG**, and **Excel-backed transactional storage**. Designed for zero-login multi-user testing across 10 simulated customer profiles, the system automates product catalog discovery, cross-brand substitute recommendations, cart capture, dynamic PDF/Markdown FAQ retrieval, and automated Gmail SMTP complaint escalations.

---

## 🏗️ System Architecture Overview

1. **Frontend Layer (`frontend/app.py` — Streamlit UI):**
   - **Top-Right 10-User Profile Switcher:** Instant switching between `U001`–`U010` without login friction, automatically injecting `user_id`, `user_name`, and `user_email` into every backend payload.
   - **Sidebar Knowledge Base & Proof Uploader:** Supports uploading policy documents (`.pdf`, `.md`, `.txt`) to rebuild the FAISS vector index on the fly, alongside complaint proof attachments (`PNG`, `JPG`, `PDF` $\le$ 5 MB).
   - **Live Account Snapshot:** Real-time view of the active user's past orders (`orders_master.xlsx`) and active shopping cart (`cart_queries.xlsx`).

2. **Backend & Guardrails (`backend/` — FastAPI Async + CrewAI Sequential):**
   - **Input, File & Context Isolation Guardrails (`guardrails.py`, `context.py`):** Validates prompt safety, enforces file extension/size rules, and binds active user identity via `contextvars` so agents cannot cross-contaminate data across profiles.
   - **Agent 1 — Order & Product Catalog Specialist (`crew.py`, `tools.py`):** Searches the 200-item `products_catalog.xlsx` for pricing, stock status, delivery timelines, and quality ratings; recommends pre-mapped cross-brand substitutes when an item is out of stock; checks scoped order history; and writes confirmed items into `cart_queries.xlsx`.
   - **Agent 2 — Support & Escalation Specialist (`crew.py`, `rag.py`, `mailer.py`):** Queries uploaded FAQ policies via FAISS + OpenAI embeddings, enforces a **24-hour duplicate ticket guardrail** against `escalations_log.xlsx`, and dispatches formatted escalation emails with attachments via **Gmail SMTP**.

3. **Data Stores & External Integrations (`data/`):**
   - `products_catalog.xlsx`: 200-item read-only catalog across 5 categories with stock levels, delivery SLAs, quality ratings, and cross-brand substitutes.
   - `orders_master.xlsx`: User-scoped historical orders for `U001`–`U010`.
   - `cart_queries.xlsx`: Write-enabled analytics workbook (`Cart_Items` + live `Cart_Analytics` summary formulas).
   - `escalations_log.xlsx`: Audit trail of all dispatched support tickets (`TKT-XXXXXX`).
   - `data/faiss_index/`: Persistent FAISS vector store built from uploaded policy documents.

---

## 🔄 Architectural Deviations from Initial Blueprint (v1.0 $\rightarrow$ v2.2)

During implementation and testing, the architecture intentionally evolved from the initial v1.0 specification to improve reliability, latency, and business realism:

| Component | Initial Blueprint (v1.0) | Revised Architecture (v2.2) | Rationale for Deviation |
| :--- | :--- | :--- | :--- |
| **Agent Orchestration** | `Process.hierarchical` with a 3rd Managing Supervisor LLM delegating dynamically | `Process.sequential` 2-Agent Pipeline (`Order Specialist` $\rightarrow$ `Support & Escalation Specialist`) | Hierarchical delegation added 5–8 LLM round-trips per query, exceeding 90s read timeouts. Sequential execution with shared task `context=[order_task]` cut latency to ~6–12 seconds while preserving multi-agent separation. |
| **Product Catalog & Substitutes** | Free-text cart logging without product validation | 200-item `products_catalog.xlsx` with stock checks, ratings, delivery SLAs & cross-brand substitutes | Prevents hallucinated SKUs/prices and introduces realistic retail fallback logic (`Is_Substitute = Yes`) when requested items are `Out of Stock`. |
| **Cart Data Model** | Flat 6-column log (`Timestamp`, `User_ID`, `Product_Name`, `Quantity`) | Dual-sheet workbook (`Cart_Items` + `Cart_Analytics` formula dashboard) | Enables structured unit pricing, line totals, substitute conversion tracking, and automated Excel KPI aggregation. |
| **FAQ RAG Ingestion** | Hardcoded static Markdown FAQ string initialized on startup | Dynamic UI/API uploader supporting `.pdf`, `.md`, and `.txt` (`POST /faq/upload`) with `pypdf` extraction | Allows non-technical operators to upload consolidated policy manuals (e.g., `ecommerce_master_policies_faq.pdf`) and re-index FAISS without touching source code. |

---

## 🛠️ Engineering Corrections & Troubleshooting Log

The following runtime issues were identified and resolved during local macOS (`zsh` / `.venv`) integration:

1. **Async Event Loop Collision (`RuntimeError` / HTTP 500):**
   - **Symptom:** Calling synchronous `crew.kickoff()` inside FastAPI's `async def chat_endpoint()` threw: *"Agent execution was invoked synchronously from within a running event loop."*
   - **Correction:** Refactored `execute_support_crew()` (`backend/crew.py`), `process_chat_request()` (`backend/pipeline.py`), and `chat_endpoint()` (`backend/main.py`) to native `async`/`await` using `await crew.kickoff_async()`, preserving `contextvars` user isolation across async boundaries.

2. **Streamlit Read Timeout (`ReadTimeout: read timeout=90`):**
   - **Symptom:** Multi-tool queries involving catalog search, RAG retrieval, and SMTP dispatch timed out at 90 seconds.
   - **Correction:** Replaced `Process.hierarchical` with `Process.sequential`,