"""Email ownership checks for password sign-up, and the link for a forgotten password (same row, so same cooldown and expiry).

Each check sends one email holding both a 6-digit code (typed on the verify screen, works across devices) and a link
(one click). Only HMAC hashes are stored. A code allows MAX_ATTEMPTS guesses, then the student must ask for a new one;
re-sending replaces the old code and link.
"""

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from html import escape

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.names import given_name
from app.models import EmailVerification, User
from app.services.email import Mail

MAX_ATTEMPTS = 5


def _hash(value: str) -> str:
    return hmac.new(get_settings().jwt_secret.encode(), value.encode(), hashlib.sha256).hexdigest()


def hash_code(code: str) -> str:
    return _hash(code)


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)  # SQLite hands back naive datetimes


def pending(db: Session, user: User, *, lock: bool = False) -> EmailVerification | None:
    stmt = select(EmailVerification).where(EmailVerification.user_id == user.id)
    return db.scalar(stmt.with_for_update().execution_options(populate_existing=True) if lock else stmt)


def resend_wait(db: Session, user: User) -> int:
    """Seconds until another email may be sent to this user (0 = now)."""
    row = pending(db, user)
    if not row:
        return 0
    elapsed = (datetime.now(UTC) - _aware(row.created_at)).total_seconds()
    return max(0, int(get_settings().email_resend_seconds - elapsed))


def start(db: Session, user: User, reset: bool = False) -> Mail:
    """Replace any pending check with a new code and link, and return the email to send. The caller commits.
    A password reset mail carries only its link."""
    s = get_settings()
    code = f"{secrets.randbelow(1_000_000):06d}"
    token = secrets.token_urlsafe(32)
    old = pending(db, user)
    if old:
        db.delete(old)
        db.flush()
    db.add(EmailVerification(
        user_id=user.id, code_hash=_hash(code), token_hash=_hash(token),
        expires_at=datetime.now(UTC) + timedelta(minutes=s.email_code_minutes), attempts=0,
    ))
    # The token travels in the URL fragment, which browsers never send to servers or in Referer headers.
    link = f"{s.web_app_url.rstrip('/')}/{'reset-password' if reset else 'verify-email'}#token={token}"
    return (_reset_mail(user, link, s.email_code_minutes) if reset else _mail(user, code, link, s.email_code_minutes))


def check_code(db: Session, user: User, code: str) -> str | None:
    """Return None when the code is right, else an error code: 'invalid', 'expired' or 'locked'."""
    row = pending(db, user, lock=True)  # guesses sent together wait their turn, so none escapes the count
    if not row:
        return "expired"
    if _aware(row.expires_at) < datetime.now(UTC):
        return "expired"
    if row.attempts >= MAX_ATTEMPTS:
        return "locked"
    if not hmac.compare_digest(row.code_hash, _hash(code)):
        row.attempts += 1
        return "locked" if row.attempts >= MAX_ATTEMPTS else "invalid"
    return None


def user_for_token(db: Session, token: str) -> tuple[User | None, str | None]:
    row = db.scalar(select(EmailVerification).where(EmailVerification.token_hash == _hash(token)))
    if not row:
        return None, "invalid"
    if _aware(row.expires_at) < datetime.now(UTC):
        return None, "expired"
    return db.get(User, row.user_id), None


def complete(db: Session, user: User) -> None:
    row = pending(db, user)
    if row:
        db.delete(row)
    user.email_verified_at = datetime.now(UTC)


def _mail(user: User, code: str, link: str, minutes: int) -> Mail:
    note = f"The code and link work for {minutes} minutes. If you didn't create an IccheGhuri account, ignore this email."
    text = (
        f"Hi {user.full_name.split(' ')[0]},\n\n"
        f"Your IccheGhuri verification code is {code}\n\n"
        f"Or open this link to verify your email:\n{link}\n\n{note}"
    )
    body = f"""<p style="margin:0 0 8px;font-size:15px;color:#4b5563">Your IccheGhuri verification code is</p>
      <p style="margin:0 0 24px;font-size:32px;font-weight:bold;letter-spacing:6px">{code}</p>"""
    return Mail(to=user.email, subject=f"{code} is your IccheGhuri verification code", text=text,
                html=_html(user, body, link, "Verify my email", note))


def work_email_mail(user: User, to: str, code: str) -> Mail:
    """The code that proves a teacher applicant can read the address their institution gave them."""
    s = get_settings()
    link = f"{s.web_app_url.rstrip('/')}/teach"
    lead = "Someone applied for a teacher account on IccheGhuri with this work email. If it was you, enter this code on your application:"
    note = f"The code works for {s.email_code_minutes} minutes. If you didn't apply, ignore this email and nothing happens."
    text = f"Hello,\n\n{lead}\n\n{code}\n\n{link}\n\n{note}"
    body = f"""<p style="margin:0 0 8px;font-size:15px;color:#4b5563">{lead}</p>
      <p style="margin:0 0 24px;font-size:32px;font-weight:bold;letter-spacing:6px">{code}</p>"""
    return Mail(to=to, subject=f"{code} is your IccheGhuri work email code", text=text, html=_html(user, body, link, "Open my application", note))


def teacher_decision_mail(user: User, approved: bool, reason: str = "") -> Mail:
    s = get_settings()
    link = f"{s.web_app_url.rstrip('/')}/{'login' if approved else 'teach'}"
    if approved:
        subject, button = "Your IccheGhuri teacher account is verified", "Sign in"
        lead = "Your teacher account is verified. Sign in again to write courses and review student projects."
    else:
        subject, button = "Your IccheGhuri teacher application needs a change", "Open my application"
        lead = f"We couldn't confirm your teacher application yet. {reason}"
    note = "You can reply to us through the contact page if something looks wrong."
    body = f'<p style="margin:0 0 24px;font-size:15px;color:#4b5563">{escape(lead)}</p>'
    return Mail(to=user.email, subject=subject, text=f"Hi {given_name(user.full_name)},\n\n{lead}\n\n{link}\n\n{note}",
                html=_html(user, body, link, button, note))


def _reset_mail(user: User, link: str, minutes: int) -> Mail:
    lead = "Someone asked to reset the password of your IccheGhuri account. Choose a new one here:"
    note = f"The link works once, for {minutes} minutes. If this wasn't you, ignore this email and your password stays the same."
    text = f"Hi {given_name(user.full_name)},\n\n{lead}\n{link}\n\n{note}"
    body = f'<p style="margin:0 0 24px;font-size:15px;color:#4b5563">{lead}</p>'
    return Mail(to=user.email, subject="Reset your IccheGhuri password", text=text, html=_html(user, body, link, "Choose a new password", note))


def _html(user: User, body: str, link: str, button: str, note: str) -> str:
    first = escape(given_name(user.full_name))
    return f"""<!doctype html>
<html><body style="margin:0;padding:24px;background:#f6f7f9;font-family:Arial,Helvetica,sans-serif;color:#172033">
  <table role="presentation" width="100%" style="max-width:480px;margin:0 auto;background:#ffffff;border:1px solid #e5e7eb;border-radius:16px">
    <tr><td style="padding:32px">
      <p style="margin:0 0 16px;font-size:16px">Hi {first},</p>
      {body}
      <p style="margin:0 0 24px">
        <a href="{escape(link)}" style="display:inline-block;padding:12px 20px;background:#ea580c;color:#ffffff;border-radius:10px;text-decoration:none;font-weight:bold">{button}</a>
      </p>
      <p style="margin:0;font-size:13px;color:#6b7280">{note}</p>
    </td></tr>
  </table>
</body></html>"""
