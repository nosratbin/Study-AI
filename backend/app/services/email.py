"""Outgoing email: Resend's HTTPS API when RESEND_API_KEY is set, otherwise plain SMTP (Resend, Brevo, Gmail, ...).

The API path exists because some hosts block outbound SMTP ports; Railway does below the Pro plan, where SMTP
connections just time out. When neither is configured, development and tests "send" by logging the message and keeping it in OUTBOX, which
tests read to get verification codes. Production never pretends: callers check settings.email_enabled first.
"""

import logging
import smtplib
import ssl
import time
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import make_msgid

import httpx

from app.core.config import get_settings

log = logging.getLogger("iccheghuri.email")

RESEND_URL = "https://api.resend.com/emails"
RESEND_BATCH = 100  # most emails Resend takes in one call


def _client() -> httpx.Client:
    """Overridden in tests with an httpx.MockTransport."""
    return httpx.Client(timeout=20)


@dataclass
class Mail:
    to: str
    subject: str
    text: str
    html: str


# Dev/test only: the last messages "sent" without SMTP. Bounded so a long dev session can't grow it forever.
OUTBOX: list[Mail] = []


def send(mail: Mail) -> None:
    """Deliver one message. Runs in a background task, so failures are logged, never raised to the request."""
    s = get_settings()
    if mail.to.endswith(".invalid"):  # made-up people and guests: a real send would only bounce
        return
    if not s.email_enabled:
        OUTBOX.append(mail)
        del OUTBOX[:-50]
        log.warning("Email not configured; email to %s not sent. Subject: %s\n%s", mail.to, mail.subject, mail.text)
        return
    if s.resend_api_key:
        _send_resend(mail)
    else:
        _send_smtp(mail)


def send_many(mails: list[Mail]) -> None:
    """Deliver many messages, such as an institution's invites. One request each would run into Resend's rate limit."""
    s = get_settings()
    if not (s.email_enabled and s.resend_api_key):
        for mail in mails:
            send(mail)
        return
    for i in range(0, len(mails), RESEND_BATCH):
        _send_resend_batch(mails[i:i + RESEND_BATCH])


def _send_resend_batch(mails: list[Mail]) -> None:
    def post() -> httpx.Response:
        with _client() as http:
            return http.post(f"{RESEND_URL}/batch", json=[_resend_body(m) for m in mails],
                             headers={"Authorization": f"Bearer {get_settings().resend_api_key}"})

    try:
        r = post()
        if r.status_code == 429:
            wait = r.headers.get("retry-after", "")
            time.sleep(min(int(wait), 10) if wait.isdigit() else 1)
            r = post()
    except httpx.HTTPError:  # it may have arrived, so sending again could mail everyone twice
        log.exception("Sending a batch of %s emails failed", len(mails))
        return
    if r.status_code in (400, 422):  # one address Resend refuses must not stop the others
        log.warning("Resend refused a batch of %s emails, sending them one by one: %s", len(mails), r.text[:500])
        for mail in mails:
            _send_resend(mail)
    elif r.status_code >= 400:
        log.error("Sending a batch of %s emails failed: Resend %s %s", len(mails), r.status_code, r.text[:500])


def _resend_body(mail: Mail) -> dict:
    return {"from": get_settings().smtp_from, "to": [mail.to], "subject": mail.subject, "text": mail.text, "html": mail.html}


def _send_resend(mail: Mail) -> None:
    s = get_settings()
    try:
        with _client() as http:
            r = http.post(RESEND_URL, json=_resend_body(mail), headers={"Authorization": f"Bearer {s.resend_api_key}"})
        if r.status_code >= 400:
            # Resend's error body names the problem (unverified domain, bad key) and never echoes the key.
            log.error("Sending email to %s failed: Resend %s %s", mail.to, r.status_code, r.text[:500])
    except httpx.HTTPError:
        log.exception("Sending email to %s failed", mail.to)


def _send_smtp(mail: Mail) -> None:
    s = get_settings()
    msg = EmailMessage()
    msg["From"] = s.smtp_from
    msg["To"] = mail.to
    msg["Subject"] = mail.subject
    msg["Message-ID"] = make_msgid(domain=s.smtp_from.rsplit("@", 1)[-1].strip("> ") or None)
    msg.set_content(mail.text)
    msg.add_alternative(mail.html, subtype="html")
    try:
        if s.smtp_security == "ssl":
            server: smtplib.SMTP = smtplib.SMTP_SSL(s.smtp_host, s.smtp_port, timeout=20, context=ssl.create_default_context())
        else:
            server = smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=20)
        with server:
            if s.smtp_security == "starttls":
                server.starttls(context=ssl.create_default_context())
            if s.smtp_username:
                server.login(s.smtp_username, s.smtp_password)
            server.send_message(msg)
    except (smtplib.SMTPException, OSError):
        # The address is the user's; the exception text can include the provider's reply, never our password.
        log.exception("Sending email to %s failed", mail.to)
