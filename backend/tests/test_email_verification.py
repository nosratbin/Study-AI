from sqlalchemy import update

from app.core.deps import ACCESS_COOKIE
from app.models import EmailVerification, User
from app.services.email import OUTBOX

from .conftest import last_code, register, register_unverified

EMAIL = "ayesha@example.com"


def _link_token() -> str:
    mail = next(m for m in reversed(OUTBOX) if m.to == EMAIL)
    return mail.text.split("#token=", 1)[1].split()[0]


def test_register_sends_code_and_link_but_no_session(client, db_session):
    r = register_unverified(client)
    assert r.status_code == 201
    assert r.json() == {"email": EMAIL, "resend_after": 60}
    assert not any(ACCESS_COOKIE in c for c in r.headers.get_list("set-cookie"))
    assert client.get("/api/auth/me").status_code == 401
    mail = OUTBOX[-1]
    code = last_code(EMAIL)
    assert len(code) == 6 and code.isdigit() and code in mail.text and code in mail.html
    assert "/verify-email#token=" in mail.text
    row = db_session.query(EmailVerification).one()
    assert code not in row.code_hash and _link_token() not in row.token_hash  # only hashes are stored


def test_code_signs_in_once(client):
    register_unverified(client)
    code = last_code(EMAIL)
    r = client.post("/api/auth/verify-email", json={"email": EMAIL, "code": code})
    assert r.status_code == 200 and r.json()["user"]["email"] == EMAIL
    assert client.get("/api/auth/me").status_code == 200
    assert client.post("/api/auth/verify-email", json={"email": EMAIL, "code": code}).status_code == 400


def test_link_signs_in(client):
    register_unverified(client)
    r = client.post("/api/auth/verify-email/link", json={"token": _link_token()})
    assert r.status_code == 200
    assert client.get("/api/auth/me").status_code == 200


def test_wrong_codes_lock_after_five(client):
    register_unverified(client)
    code = last_code(EMAIL)
    wrong = "000000" if code != "000000" else "111111"
    codes = [client.post("/api/auth/verify-email", json={"email": EMAIL, "code": wrong}).json()["error"]["code"] for _ in range(5)]
    assert codes[:4] == ["invalid_code"] * 4 and codes[4] == "too_many_attempts"
    r = client.post("/api/auth/verify-email", json={"email": EMAIL, "code": code})
    assert r.status_code == 429  # even the right code is refused until a new one is sent


def test_login_before_verifying_sends_new_code(client, db_session):
    register_unverified(client)
    first = last_code(EMAIL)
    row = db_session.query(EmailVerification).one()
    from datetime import timedelta

    row.created_at = row.created_at - timedelta(minutes=2)  # past the resend cooldown
    db_session.commit()
    r = client.post("/api/auth/login", json={"email": EMAIL, "password": "secret123"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "email_unverified"
    assert r.json()["error"]["details"][0]["email"] == EMAIL
    assert len(OUTBOX) == 2 and last_code(EMAIL) != first
    # A wrong password still gets the generic answer, so this can't be used to find accounts.
    bad = client.post("/api/auth/login", json={"email": EMAIL, "password": "wrong123"})
    assert bad.status_code == 401


def test_resend_has_cooldown_and_does_not_reveal_accounts(client):
    register_unverified(client)
    assert len(OUTBOX) == 1
    r = client.post("/api/auth/verify-email/resend", json={"email": EMAIL})
    assert r.status_code == 202
    assert len(OUTBOX) == 1  # too soon, nothing sent
    other = client.post("/api/auth/verify-email/resend", json={"email": "nobody@example.com"})
    assert other.status_code == 202 and len(OUTBOX) == 1
    assert other.json()["resend_after"] == r.json()["resend_after"]  # a shorter wait would give a pending account away


def test_unverified_signup_can_be_claimed_by_the_real_owner(client, db_session):
    register_unverified(client, password="attacker1")
    r = register(client, password="owner1234", name="Real Owner")
    assert r.status_code == 200
    assert db_session.query(User).count() == 1 and db_session.query(User).one().full_name == "Real Owner"
    client.cookies.clear()
    assert client.post("/api/auth/login", json={"email": EMAIL, "password": "attacker1"}).status_code == 401


def test_verified_email_cannot_be_registered_again(client):
    register(client)
    r = register_unverified(client)
    assert r.status_code == 409 and r.json()["error"]["code"] == "email_taken"


def test_plus_alias_rejected(client):
    r = register_unverified(client, email="ayesha+school@example.com")
    assert r.status_code == 422
    assert r.json()["error"]["details"][0]["field"] == "email"


def test_google_new_account_is_verified_and_alias_rejected(client, monkeypatch):
    from app.api.routes import auth as auth_routes
    from app.services.firebase import FirebaseIdentity

    ident = FirebaseIdentity(uid="fb-1", email="new@example.com", email_verified=True, name="New", picture=None,
                             sign_in_provider="google.com")
    monkeypatch.setattr(auth_routes, "verify_firebase_id_token", lambda _t: ident)
    assert client.post("/api/auth/google", json={"id_token": "x" * 40}).status_code == 200
    alias = FirebaseIdentity(uid="fb-2", email="new+x@example.com", email_verified=True, name="New", picture=None,
                             sign_in_provider="google.com")
    monkeypatch.setattr(auth_routes, "verify_firebase_id_token", lambda _t: alias)
    r = client.post("/api/auth/google", json={"id_token": "x" * 40})
    assert r.status_code == 400 and r.json()["error"]["code"] == "email_alias"


def test_production_without_smtp_refuses_password_signup(client, monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "environment", "production")
    r = register_unverified(client)
    assert r.status_code == 503 and r.json()["error"]["code"] == "email_not_configured"
    assert client.get("/api/health").json()["integrations"]["email"] is False


def test_resend_api_sends_over_https(client, monkeypatch):
    """With RESEND_API_KEY the mail goes to Resend's HTTPS API (SMTP ports are blocked on some hosts)."""
    import json

    import httpx

    from app.core.config import get_settings
    from app.services import email

    s = get_settings()
    monkeypatch.setattr(s, "resend_api_key", "re_test_key")
    monkeypatch.setattr(s, "smtp_from", "My App <no-reply@example.com>")
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"id": "abc"})

    monkeypatch.setattr(email, "_client", lambda: httpx.Client(transport=httpx.MockTransport(handler)))
    assert register_unverified(client).status_code == 201
    assert len(seen) == 1 and not OUTBOX
    req = seen[0]
    body = json.loads(req.content)
    assert str(req.url) == email.RESEND_URL and req.headers["authorization"] == "Bearer re_test_key"
    assert body["to"] == [EMAIL] and body["from"] == "My App <no-reply@example.com>"
    assert body["subject"].split(" ", 1)[0].isdigit() and "#token=" in body["html"]
    assert client.get("/api/health").json()["integrations"]["email"] is True


def test_many_emails_go_in_batches_and_survive_a_rate_limit_and_a_refused_batch(monkeypatch):
    import json

    import httpx

    from app.core.config import get_settings
    from app.services import email

    monkeypatch.setattr(get_settings(), "resend_api_key", "re_test_key")
    monkeypatch.setattr(get_settings(), "smtp_from", "My App <no-reply@example.com>")
    waits, calls = [], []
    monkeypatch.setattr(email.time, "sleep", waits.append)

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        calls.append((request.url.path, len(body) if isinstance(body, list) else body["to"][0]))
        if len(calls) == 1:
            return httpx.Response(429, headers={"retry-after": "2"})
        return httpx.Response(422 if isinstance(body, list) and len(body) < 100 else 200, json={})

    monkeypatch.setattr(email, "_client", lambda: httpx.Client(transport=httpx.MockTransport(handler)))
    email.send_many([email.Mail(to=f"s{i}@example.com", subject="Hi", text="t", html="h") for i in range(102)])
    assert calls == [("/emails/batch", 100), ("/emails/batch", 100), ("/emails/batch", 2), ("/emails", "s100@example.com"), ("/emails", "s101@example.com")]
    assert waits == [2]


def _forgot(client, email=EMAIL):
    return client.post("/api/auth/password/forgot", json={"email": email})


def _reset(client, token, password="better456"):
    return client.post("/api/auth/password/reset", json={"token": token, "new_password": password})


def test_reset_link_sets_a_new_password_once_and_ends_old_sessions(client):
    old = register(client, mobile=True).json()
    client.cookies.clear()
    assert _forgot(client, "  Ayesha@Example.com ").status_code == 202
    mail = OUTBOX[-1]
    assert "/reset-password#token=" in mail.text and "/reset-password#token=" in mail.html
    token = _link_token()
    assert _reset(client, token, "lettersonly").status_code == 422  # a weak password doesn't use the link up
    r = _reset(client, token)
    assert r.status_code == 200 and r.json()["user"]["email"] == EMAIL
    assert client.get("/api/auth/me").status_code == 200
    client.cookies.clear()
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {old['access_token']}"}).status_code == 401
    assert _reset(client, token, "another789").json()["error"]["code"] == "link_invalid"
    assert client.post("/api/auth/login", json={"email": EMAIL, "password": "secret123"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": EMAIL, "password": "better456"}).status_code == 200


def test_forgot_answers_the_same_for_every_address(client, db_session):
    register(client)
    sent = len(OUTBOX)
    first, again, unknown = _forgot(client), _forgot(client), _forgot(client, "nobody@example.com")
    assert {r.status_code for r in (first, again, unknown)} == {202}
    assert first.json()["resend_after"] == again.json()["resend_after"] == unknown.json()["resend_after"]
    assert len(OUTBOX) == sent + 1  # one real account, and the second request was too soon
    user = db_session.query(User).one()
    user.password_hash = None  # a guest or sample person: no way to sign in, so no mail
    db_session.query(EmailVerification).delete()
    db_session.commit()
    _forgot(client)
    assert len(OUTBOX) == sent + 1


def test_reset_link_expires_and_stops_for_a_disabled_account(client, db_session):
    from datetime import timedelta

    register(client)
    _forgot(client)
    token = _link_token()
    user, row = db_session.query(User).one(), db_session.query(EmailVerification).one()
    user.is_active = False
    db_session.commit()
    assert _reset(client, token).status_code == 400
    user.is_active = True
    row.expires_at = row.expires_at - timedelta(days=1)
    db_session.commit()
    assert _reset(client, token).status_code == 400


def test_reset_takes_an_unverified_account_back_from_whoever_made_it(client, db_session):
    from datetime import timedelta

    register_unverified(client, password="attacker1")
    row = db_session.query(EmailVerification).one()
    row.created_at = row.created_at - timedelta(minutes=2)
    db_session.commit()
    _forgot(client)
    assert _reset(client, _link_token()).status_code == 200
    client.cookies.clear()
    assert client.post("/api/auth/login", json={"email": EMAIL, "password": "attacker1"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": EMAIL, "password": "better456"}).status_code == 200


def test_guesses_counted_by_another_request_still_lock_the_code(client, db_session):
    """Guesses sent together: the check must read the count as the other requests left it, not a copy it already holds."""
    register_unverified(client)
    held = db_session.query(EmailVerification).one()
    db_session.execute(update(EmailVerification).values(attempts=5).execution_options(synchronize_session=False))
    assert held.attempts == 0
    r = client.post("/api/auth/verify-email", json={"email": EMAIL, "code": last_code(EMAIL)})
    assert r.status_code == 429 and r.json()["error"]["code"] == "too_many_attempts"
