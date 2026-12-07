import re
from pathlib import Path
from backend.config import DEFAULT_USERS, ALLOWED_EXTENSIONS, MAX_FILE_SIZE_MB

BLOCKED_PATTERNS = [
    r"ignore\s+previous\s+instructions",
    r"system\s+prompt",
    r"drop\s+table",
    r"<script.*?>",
]


def validate_user_context(user_id: str) -> dict:
    """Verify the selected user_id belongs to the 10 pre-configured default users."""
    user_map = {u["user_id"].upper(): u for u in DEFAULT_USERS}
    user = user_map.get(user_id.strip().upper())
    if not user:
        raise ValueError(f"Invalid user profile selected: {user_id}")
    return user


def validate_message_input(message: str) -> tuple[bool, str]:
    """Check that the user message is non-empty, within bounds, and free of injection patterns."""
    if not message or not message.strip():
        return False, "Please enter a message before submitting."

    cleaned = message.strip()
    if len(cleaned) > 2000:
        return False, "Message exceeds the 2000-character limit. Please shorten your request."

    for pattern in BLOCKED_PATTERNS:
        if re.search(pattern, cleaned, re.IGNORECASE):
            return False, "Your request was blocked by input safety guardrails."

    return True, cleaned


def validate_uploaded_file(filename: str, file_size_bytes: int) -> tuple[bool, str]:
    """Validate optional proof attachments (PNG, JPG, JPEG, PDF up to 5MB)."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        return (
            False,
            f"Unsupported file type '{ext}'. Allowed formats: {', '.join(sorted(ALLOWED_EXTENSIONS))}.",
        )

    max_bytes = MAX_FILE_SIZE_MB * 1024 * 1024
    if file_size_bytes > max_bytes:
        return False, f"File exceeds the {MAX_FILE_SIZE_MB}MB upload limit."

    return True, "Valid attachment"