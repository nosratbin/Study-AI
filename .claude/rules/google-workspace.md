---
paths:
  - "backend/app/services/google.py"
  - "backend/app/api/routes/{google,planner}.py"
  - "backend/tests/test_google.py"
  - "web/src/app/**/google/**/*"
  - "web/src/components/google/**/*"
---

# Google Workspace

- **Google Workspace**: `app/services/google.py` does OAuth (PKCE, a signed `la_gstate` cookie on path `/api/google`) and Drive/Docs/Calendar REST over httpx. Tests patch `google._client` with `httpx.MockTransport` and `google.verify_id_token`. Tokens are Fernet-encrypted (`GOOGLE_TOKEN_KEY`). Only an `invalid_grant` refresh error deletes a connection.
