"""Send an email, or save it to a file while no mail account is set up."""

import base64
import smtplib
from datetime import datetime
from email.message import EmailMessage
from email.utils import formataddr

from japply.config import settings

SENDER_NAME = "Japply"


def send(email, to=None, unsubscribe=None):
    """Send to `to`, or ALERT_EMAIL by default. Return where it went. Raises if sending fails."""
    to = to or settings.alert_email
    text, html = email.as_text(unsubscribe), email.as_html(unsubscribe)
    picture = email.picture.read_bytes()
    if not (to and settings.can_send_email):
        folder = settings.output_dir / "emails"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{datetime.now():%Y-%m-%d-%H%M%S-%f}.txt"
        path.write_text(f"To: {to}\nSubject: {email.subject}\n\n{text}", encoding="utf-8")
        inline = f"data:image/png;base64,{base64.b64encode(picture).decode()}"
        path.with_suffix(".html").write_text(
            html.replace("cid:picture", inline), encoding="utf-8"
        )
        return f"saved to {path}"

    message = EmailMessage()
    message["Subject"] = email.subject
    message["From"] = formataddr((SENDER_NAME, settings.mail_from or settings.smtp_user))
    message["To"] = to
    if settings.reply_to:
        message["Reply-To"] = settings.reply_to
    if unsubscribe:
        message["List-Unsubscribe"] = f"<{unsubscribe}>"
    message.set_content(text)
    message.add_alternative(html, subtype="html")
    message.get_payload()[1].add_related(
        picture, "image", "png", cid="<picture>", disposition="inline", filename="japply.png"
    )
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as server:
        server.starttls()
        server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(message)
    return f"sent to {to}"
