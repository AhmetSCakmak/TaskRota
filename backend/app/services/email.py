"""E-mail sending. "console" logs the e-mail; "smtp" sends it; tests read ``outbox``."""

import logging
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage

from app.config import get_settings

log = logging.getLogger("taskrota.email")


@dataclass
class Sent:
    to: str
    subject: str
    body: str


outbox: list[Sent] = []


class EmailError(Exception):
    pass


def send_email(to: str, subject: str, body: str) -> None:
    s = get_settings()
    if s.email_backend == "smtp":
        msg = EmailMessage()
        msg["From"] = s.email_from
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(body)
        try:
            with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=15) as smtp:
                smtp.starttls()
                if s.smtp_user:
                    smtp.login(s.smtp_user, s.smtp_password)
                smtp.send_message(msg)
        except (OSError, smtplib.SMTPException) as e:
            # Logged here because "Forgot password?" must not tell the visitor about it.
            log.error(
                "E-mail via %s:%s failed: %s: %s", s.smtp_host, s.smtp_port, type(e).__name__, e
            )
            raise EmailError(str(e)) from e
    else:
        log.info("E-mail to %s: %s", to, subject)
    outbox.append(Sent(to, subject, body))
