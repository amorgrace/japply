"""Send an email, or save it to a file while no mail account is set up."""

import smtplib
from datetime import datetime
from email.message import EmailMessage

from japply.config import settings


def send(subject, body, to=None, headers=None):
    """Email `to`, or ALERT_EMAIL by default. Return where it went. Raises if sending fails."""
    to = to or settings.alert_email
    if not (to and settings.can_send_email):
        folder = settings.output_dir / "emails"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{datetime.now():%Y-%m-%d-%H%M%S-%f}.txt"
        path.write_text(f"To: {to}\nSubject: {subject}\n\n{body}", encoding="utf-8")
        return f"saved to {path}"

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = settings.smtp_user
    message["To"] = to
    for name, value in (headers or {}).items():
        message[name] = value
    message.set_content(body)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as server:
        server.starttls()
        server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(message)
    return f"sent to {to}"
