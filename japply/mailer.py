"""Send an email, or save it to a file while no mail account is set up."""

import smtplib
from datetime import datetime
from email.message import EmailMessage

from japply.config import settings


def send(subject, body):
    """Return a short description of where the email went. Raises if sending fails."""
    if not settings.can_send_email:
        folder = settings.output_dir / "emails"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{datetime.now():%Y-%m-%d-%H%M%S-%f}.txt"
        path.write_text(f"Subject: {subject}\n\n{body}", encoding="utf-8")
        return f"saved to {path}"

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = settings.smtp_user
    message["To"] = settings.alert_email
    message.set_content(body)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as server:
        server.starttls()
        server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(message)
    return f"sent to {settings.alert_email}"
