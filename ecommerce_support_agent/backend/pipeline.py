import time
import uuid
from pathlib import Path
from backend.config import UPLOADS_DIR
from backend.context import RequestContext, set_request_context
from backend.guardrails import (
    validate_user_context,
    validate_message_input,
    validate_uploaded_file,
)
from backend.crew import execute_support_crew


def save_attachment(filename: str, content: bytes) -> str:
    """Persist validated attachment to data/uploads/ with a unique prefix."""
    safe_name = f"{uuid.uuid4().hex[:8]}_{Path(filename).name}"
    dest = UPLOADS_DIR / safe_name
    dest.write_bytes(content)
    return str(dest)


async def process_chat_request(
    user_id: str,
    message: str,
    file_name: str | None = None,
    file_bytes: bytes | None = None,
) -> dict:
    """End-to-end async backend pipeline: Guardrails -> ContextVar -> Attachment -> CrewAI."""
    start_time = time.perf_counter()

    # 1. Validate dropdown user context
    user = validate_user_context(user_id)

    # 2. Input safety & length guardrail
    is_valid_msg, msg_or_error = validate_message_input(message)
    if not is_valid_msg:
        return {
            "status": "blocked",
            "reply": msg_or_error,
            "user": user,
            "trace": {"guardrail": "Blocked at input validation", "latency_sec": 0.0},
        }

    # 3. Optional attachment guardrail
    saved_attachment_path = None
    if file_name and file_bytes is not None:
        is_valid_file, file_msg = validate_uploaded_file(file_name, len(file_bytes))
        if not is_valid_file:
            return {
                "status": "blocked",
                "reply": file_msg,
                "user": user,
                "trace": {"guardrail": "Blocked at file validation", "latency_sec": 0.0},
            }
        saved_attachment_path = save_attachment(file_name, file_bytes)

    # 4. Bind RequestContext for thread-safe/async-safe tool execution
    set_request_context(
        RequestContext(
            user_id=user["user_id"],
            user_name=user["user_name"],
            user_email=user["user_email"],
            attachment_path=saved_attachment_path,
        )
    )

    # 5. Execute CrewAI Multi-Agent Workflow asynchronously
    agent_output = await execute_support_crew(message=msg_or_error)

    elapsed = round(time.perf_counter() - start_time, 2)
    return {
        "status": "success",
        "reply": agent_output["reply"],
        "user": user,
        "trace": {
            "guardrail": "Passed",
            "orchestrator": agent_output["orchestrator"],
            "attachment": Path(saved_attachment_path).name if saved_attachment_path else "None",
            "latency_sec": elapsed,
        },
    }