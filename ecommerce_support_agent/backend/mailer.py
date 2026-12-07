import mimetypes
import smtplib
from email.message import EmailMessage
from pathlib import Path
from backend.config import (
    SMTP_HOST,
    SMTP_PORT,
    SMTP_EMAIL,
    SMTP_APP_PASSWORD,
    ESCALATION_TARGET_EMAIL,
)


def send_escalation_email(
    ticket_id: str,
    user_id: str,
    user_name: str,
    user_email: str,
    order_id: str,
    issue_summary: str,
    attachment_path: str | None = None,
) -> tuple[bool, str]:
    """Send an escalation email via Gmail SMTP with optional MIME file attachment."""
    if not SMTP_EMAIL or not SMTP_APP_PASSWORD or not ESCALATION_TARGET_EMAIL:
        return (
            False,
            "Gmail SMTP credentials are missing in .env (SMTP_EMAIL, SMTP_APP_PASSWORD, ESCALATION_TARGET_EMAIL).",
        )

    msg = EmailMessage()
    msg["Subject"] = f"[Escalation {ticket_id}] Customer Complaint - {user_name} ({user_id})"
    msg["From"] = SMTP_EMAIL
    msg["To"] = ESCALATION_TARGET_EMAIL
    msg["Reply-To"] = user_email

    body = f"""E-Commerce Customer Support Escalation
==================================================
Ticket ID      : {ticket_id}
Customer Name  : {user_name}
User ID        : {user_id}
Customer Email : {user_email}
Order ID       : {order_id or 'Not Specified'}
Attachment     : {Path(attachment_path).name if attachment_path else 'None'}

Issue Summary:
{issue_summary}
==================================================
Generated automatically by Multi-Agent E-Commerce Support System.
"""
    msg.set_content(body)

    if attachment_path:
        file_path = Path(attachment_path)
        if file_path.exists() and file_path.is_file():
            mime_type, _ = mimetypes.guess_type(str(file_path))
            maintype, subtype = (mime_type or "application/octet-stream").split("/", 1)
            msg.add_attachment(
                file_path.read_bytes(),
                maintype=maintype,
                subtype=subtype,
                filename=file_path.name,
            )

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(SMTP_EMAIL, SMTP_APP_PASSWORD.replace(" ", ""))
            server.send_message(msg)
        return True, f"Escalation email sent to {ESCALATION_TARGET_EMAIL} (Ticket: {ticket_id})."
    except Exception as exc:
        return False, f"Failed to send Gmail escalation: {exc}"