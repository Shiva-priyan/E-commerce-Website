import requests
import streamlit as st

API_BASE_URL = "http://127.0.0.1:8000"

FALLBACK_USERS = [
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

st.set_page_config(
    page_title="E-Commerce Multi-Agent Support",
    page_icon="🛍️",
    layout="wide",
)


@st.cache_data(ttl=60)
def fetch_users() -> list[dict]:
    try:
        resp = requests.get(f"{API_BASE_URL}/users", timeout=5)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return FALLBACK_USERS


def fetch_user_summary(user_id: str) -> dict:
    try:
        resp = requests.get(f"{API_BASE_URL}/user/{user_id}/summary", timeout=5)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return {"orders": [], "cart": []}


users = fetch_users()
user_labels = [f"{u['user_id']} - {u['user_name']}" for u in users]

# Top Header + Top-Right 10-User Dropdown
header_col, dropdown_col = st.columns([3.5, 1.5])
with header_col:
    st.title("🛍️ E-Commerce Support Agent")
    st.caption("200-Item Catalog & Substitutes • Cart Analytics DB • Document RAG • Gmail SMTP Escalation")

with dropdown_col:
    selected_label = st.selectbox(
        "Active Customer Profile",
        options=user_labels,
        index=0,
    )

selected_idx = user_labels.index(selected_label)
active_user = users[selected_idx]
active_uid = active_user["user_id"]

if "chat_histories" not in st.session_state:
    st.session_state.chat_histories = {}
if active_uid not in st.session_state.chat_histories:
    st.session_state.chat_histories[active_uid] = [
        {
            "role": "assistant",
            "content": (
                f"Hi **{active_user['user_name']}**! How can I help you today? "
                "You can browse or order from our 200-item catalog (with live stock, delivery times, "
                "ratings & cross-brand substitutes), check your orders, ask policy questions, or escalate a complaint."
            ),
            "trace": None,
        }
    ]

# Sidebar
with st.sidebar:
    st.subheader("👤 Active Session Context")
    st.markdown(f"**User ID:** `{active_user['user_id']}`")
    st.markdown(f"**Name:** {active_user['user_name']}")
    st.markdown(f"**Email:** `{active_user['user_email']}`")

    st.divider()
    st.subheader("📎 Optional Complaint Proof")
    uploaded_file = st.file_uploader(
        "Attach image or PDF (PNG, JPG, PDF ≤ 5MB)",
        type=["png", "jpg", "jpeg", "pdf"],
        key=f"uploader_{active_uid}",
    )

    st.divider()
    with st.expander("📚 Upload FAQ Knowledge Doc (RAG)"):
        faq_doc = st.file_uploader(
            "Upload Policy Doc (.pdf, .md, .txt)",
            type=["pdf", "md", "txt"],
            key="faq_doc_uploader",
        )
        if faq_doc is not None and st.button("Index FAQ Document"):
            try:
                res = requests.post(
                    f"{API_BASE_URL}/faq/upload",
                    files={"faq_file": (faq_doc.name, faq_doc.getvalue(), faq_doc.type or "application/octet-stream")},
                    timeout=30,
                )
                if res.status_code == 200:
                    info = res.json()
                    st.success(f"Indexed `{info['filename']}` ({info['indexed_chunks']} chunks).")
                else:
                    st.error(res.text)
            except Exception as e:
                st.error(f"Upload failed: {e}")

    st.divider()
    summary = fetch_user_summary(active_uid)
    st.subheader(f"📦 My Past Orders ({len(summary['orders'])})")
    if summary["orders"]:
        for o in summary["orders"]:
            st.markdown(f"- **{o['Order_ID']}**: {o['Product_Name']} (`{o['Status']}`)")
    else:
        st.caption("No past orders found.")

    st.subheader(f"🛒 My Cart ({len(summary['cart'])})")
    if summary["cart"]:
        for c in summary["cart"]:
            sub_tag = " *(Substitute)*" if str(c.get("Is_Substitute", "")).lower() == "yes" else ""
            st.markdown(
                f"- {c['Quantity']}x **{c['Product_Name']}** — ₹{c['Line_Total_INR']:,.0f}{sub_tag}"
            )
    else:
        st.caption("Cart is empty.")

# Render Conversation
for msg in st.session_state.chat_histories[active_uid]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("trace"):
            with st.expander("View Agent & Guardrail Trace"):
                st.json(msg["trace"])

# Chat Input
prompt = st.chat_input(f"Message as {active_user['user_name']}...")

if prompt:
    st.session_state.chat_histories[active_uid].append(
        {"role": "user", "content": prompt, "trace": None}
    )
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Managing Agent is routing your request..."):
            try:
                data = {"user_id": active_uid, "message": prompt}
                files = None
                if uploaded_file is not None:
                    files = {
                        "attachment": (
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            uploaded_file.type or "application/octet-stream",
                        )
                    }

                response = requests.post(
                    f"{API_BASE_URL}/chat",
                    data=data,
                    files=files,
                    timeout=180,
                )

                if response.status_code == 200:
                    res_json = response.json()
                    reply_text = res_json.get("reply", "No response returned.")
                    trace_info = res_json.get("trace")
                else:
                    reply_text = f"Backend Error ({response.status_code}): {response.text}"
                    trace_info = None
            except requests.exceptions.ConnectionError:
                reply_text = (
                    "Cannot connect to FastAPI backend at `http://127.0.0.1:8000`. "
                    "Make sure Uvicorn is running."
                )
                trace_info = None
            except Exception as exc:
                reply_text = f"Request failed: {exc}"
                trace_info = None

            st.markdown(reply_text)
            if trace_info:
                with st.expander("View Agent & Guardrail Trace"):
                    st.json(trace_info)

            st.session_state.chat_histories[active_uid].append(
                {"role": "assistant", "content": reply_text, "trace": trace_info}
            )
            st.rerun()