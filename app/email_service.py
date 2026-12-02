import smtplib
from email.message import EmailMessage
from sqlalchemy.orm import Session
from app.config import settings
from app.models import EmailLog


def send_password_reset_email(
    db: Session,
    recipient_email: str,
    full_name: str,
    temp_password: str,
    admin_note: str = "",
) -> EmailLog:
    """
    Sends password reset approval email via SMTP if configured in .env.
    Always records the outgoing email in PostgreSQL `email_logs` so local
    testing and offline demonstrations show the full email delivery trace.
    """
    subject = "Diorite — Password Reset Approved"
    note_section = f"\nAdmin Note: {admin_note}\n" if admin_note.strip() else ""
    body = (
        f"Hello {full_name},\n\n"
        f"Your password reset request on Diorite has been APPROVED by an administrator.\n\n"
        f"Temporary Password: {temp_password}\n"
        f"{note_section}\n"
        f"Please sign in at http://127.0.0.1:8000/login using this temporary password, "
        f"then immediately update it from your Profile -> Change Password page.\n\n"
        f"— Diorite Security Team"
    )

    delivery_mode = "local_outbox"
    status_text = "delivered_local_outbox"

    if settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD:
        try:
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = settings.SMTP_FROM_EMAIL
            msg["To"] = recipient_email
            msg.set_content(body)

            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
                if settings.SMTP_USE_TLS:
                    server.starttls()
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.send_message(msg)

            delivery_mode = "smtp"
            status_text = "sent_via_smtp"
        except Exception as exc:
            delivery_mode = "local_outbox"
            status_text = f"smtp_fallback_logged ({type(exc).__name__})"

    log_entry = EmailLog(
        recipient_email=recipient_email,
        subject=subject,
        body=body,
        delivery_mode=delivery_mode,
        status=status_text,
    )
    db.add(log_entry)
    db.commit()
    db.refresh(log_entry)
    return log_entry