@module Module 1 · How web apps work
@lesson HTTP requests and responses | 30
# HTTP requests and responses

A **full-stack** web app has a front end (what runs in the browser), a back end (a program on a server) and usually a database. In this course you build one: a notice board where class members sign in and post notices. You need Python functions, basic SQL and JavaScript, including `fetch`.

## A conversation in text

The browser and the server talk with **HTTP**. The browser sends a request and the server sends one response. In HTTP/1.1 both are readable text:

```http
POST /api/notices HTTP/1.1
Host: board.example
Content-Type: application/json
Cookie: session=k3J9x

{"title": "Lab moved", "body": "Physics lab is in Room 204."}
```

```http
HTTP/1.1 201 Created
Content-Type: application/json

{"id": 7, "title": "Lab moved"}
```

A request has a **method** and a **path**, then headers, an empty line and sometimes a body. A response has a **status code**, headers and usually a body. HTTP/2 and HTTP/3 pack the same parts in a faster binary form.

## Methods

| Method | Meaning | Repeating it is safe? |
|---|---|---|
| GET | Read | Yes, it changes nothing |
| POST | Create, or start an action | No, you may create two |
| PUT | Replace | Yes, the result is the same |
| PATCH | Change a part | It depends on the change |
| DELETE | Remove | Yes, it stays removed |

An operation that you can repeat with the same final result is **idempotent**. This matters on a weak mobile connection: the phone sends a request, the answer gets lost, and the phone tries again.

Never let a GET change data. Browsers, search engines and link previews open GET links without asking anyone.

## Status codes

| Code | Meaning |
|---|---|
| 200 OK, 201 Created, 204 No Content | It worked |
| 301, 302, 304 | Look elsewhere, or use your saved copy |
| 400 Bad Request, 422 Unprocessable Content | Your data is wrong |
| 401 Unauthorized | I don't know who you are |
| 403 Forbidden | I know who you are, and the answer is no |
| 404 Not Found, 409 Conflict, 429 Too Many Requests | Missing, clashes with something, slow down |
| 500, 502, 503 | The server's side failed |

The first digit tells you who should act: 4xx is for the client to fix, 5xx is for the server.

## HTTP forgets

HTTP is **stateless**: each request stands alone. The server doesn't remember that you signed in one second ago. So the browser sends proof with every request, usually in a **cookie**. You will build that in Module 2.

## See it yourself

Open any site, then **Inspect → Network**, and reload. Click a line to see its method, status, headers and body. In a terminal, `curl` shows the same:

```bash
curl -i https://example.com
```

## Practice

1. A student presses "Pay" and the connection drops. Why is it risky to send the POST again automatically?
2. Which code fits: a username that is already taken; a visitor who isn't signed in; a bug in your Python?
3. Open the Network tab on a site you use. Find one GET that returns JSON.

*Answers: 1. The first request may have worked, so you could pay twice. Payment systems send a unique key with each payment to detect repeats. 2. 409, 401, 500.*

@lesson Designing a REST API | 30
# Designing a REST API

An **API** is the set of requests that your server understands. A good one is predictable: after seeing two addresses, a developer can guess the third.

## Think in things, not actions

In the **REST** style, the path names a thing and the method says what to do with it.

| Don't | Do |
|---|---|
| `GET /getAllNotices` | `GET /api/notices` |
| `POST /createNotice` | `POST /api/notices` |
| `GET /deleteNotice?id=7` | `DELETE /api/notices/7` |

Use plural nouns. Show belonging with one level of nesting, such as `/api/notices/7/comments`. Deeper paths become hard to use.

Some actions aren't things. `POST /api/login` is fine. Clear beats pure.

## The notice board API

| Request | Who | Success | Errors |
|---|---|---|---|
| `GET /api/notices` | Anyone | 200, a list | |
| `GET /api/notices/{id}` | Anyone | 200, one notice | 404 |
| `POST /api/notices` | Signed in | 201, the new notice | 401, 422 |
| `DELETE /api/notices/{id}` | Its author | 204 | 401, 403, 404 |
| `POST /api/signup` | Anyone | 201 | 409, 422 |
| `POST /api/login` | Anyone | 200 and a cookie | 401 |
| `POST /api/logout` | Anyone | 204 | |

Write this table before the code. Changing a row in a table takes seconds. Changing an API that a mobile app already uses can take months, because people don't update their apps.

## Lists need limits

Today there are 20 notices. In three years there are 20,000, and one request returns them all. Add a limit from the first day:

```http
GET /api/notices?limit=20&before=381
```

This means "20 notices older than number 381". It is called **cursor pagination**. The other way, `?limit=20&offset=40`, is simpler, but if a notice arrives while someone is reading, the next page repeats an item.

## One shape for errors

FastAPI, which we use next, reports an error as:

```json
{"detail": "Notice not found."}
```

Whatever shape you choose, use it everywhere, so that the front end needs one piece of code to show errors. Write messages that a person can act on. Never return a Python traceback: it tells attackers about your code.

## Changing an API safely

- **Adding** a field to a response is usually safe.
- **Removing or renaming** a field breaks old clients.
- **Making an optional field required** breaks them too.

For a breaking change, add a new version such as `/api/v2/notices` and keep the old one while people move.

## Dates and money

- Send times in UTC in ISO 8601 form: `2026-03-01T04:30:00Z`. Show local time only on the screen. That one is 10:30 in Dhaka.
- Send money as whole poisha (`19900` for ৳199), not as a decimal fraction.

## Practice

1. Design paths and methods for a library: list the books, see one book, borrow it, return it.
2. What is wrong with `GET /api/users/5/delete`?
3. A mobile app reads `author`. You want to rename it `author_name`. Give a safe plan.

*Answers: 1. For example `GET /api/books`, `GET /api/books/{id}`, `POST /api/loans` and `POST /api/loans/{id}/return`. 2. A GET must not change data, and the action is in the path. 3. Send both fields, update the app, wait until few people use the old version, then remove `author`.*

@lesson A FastAPI backend | 35
# A FastAPI backend

**FastAPI** is a Python framework for APIs. You describe the data with type hints, and it checks requests and writes the documentation.

## Set up

```bash
mkdir board
cd board
python -m venv .venv
.venv\Scripts\activate          # macOS and Linux: source .venv/bin/activate
pip install "fastapi[standard]" pytest
```

## The first version

It keeps notices in a dictionary, so they disappear when the program stops. The database comes in the next lesson.

```python
# main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Class notice board")
notices = {}


class NoticeIn(BaseModel):
    title: str = Field(min_length=3, max_length=100)
    body: str = Field(min_length=1, max_length=2000)


@app.get("/api/notices")
def list_notices():
    return list(notices.values())


@app.get("/api/notices/{notice_id}")
def get_notice(notice_id: int):
    if notice_id not in notices:
        raise HTTPException(404, "Notice not found.")
    return notices[notice_id]


@app.post("/api/notices", status_code=201)
def create_notice(notice: NoticeIn):
    new_id = len(notices) + 1
    notices[new_id] = {"id": new_id, **notice.model_dump()}
    return notices[new_id]
```

Start it:

```bash
fastapi dev main.py
```

`fastapi dev` restarts the program whenever you save a file. Open `http://127.0.0.1:8000/docs`: you get a page where you can try each request.

## What the parts do

- `@app.get("/api/notices")` connects a method and a path to a function.
- `{notice_id}` in the path becomes an argument. Because of `int`, a request for `/api/notices/abc` gets a 422 without any code from you.
- `NoticeIn` describes the JSON body. FastAPI reads it, checks it and gives you an object.
- `HTTPException` stops the function and sends an error.
- Whatever you return becomes JSON.

## Validation at the door

Send `{"title": "Hi"}` and the server answers with status 422 and a list. Each item has the place and the reason:

| `loc` | `msg` |
|---|---|
| `["body", "title"]` | String should have at least 3 characters |
| `["body", "body"]` | Field required |

The front end should check these rules too, because people like quick answers. But that check is only for comfort: anyone can send a request with `curl` and skip your page. **Every rule that matters must be on the server.**

## `def` or `async def`?

FastAPI runs a normal `def` function in a separate thread, so a slow one doesn't block the others. An `async def` function runs on the main event loop: inside it, use only libraries that you can `await`. One slow ordinary call there makes every visitor wait. When you aren't sure, use `def`.

## Practice

1. Add a `category` field that must be `"exam"`, `"event"` or `"general"`, with `"general"` as the default.
2. Add `GET /api/health`, which returns `{"status": "ok"}`.
3. What goes wrong with `len(notices) + 1` once you can delete notices?

*Answers: 1. `category: Literal["exam", "event", "general"] = "general"`, with `from typing import Literal`. 3. With notices 1, 2 and 3, delete 1. The next id is 3 again, and it overwrites a notice. A database gives out ids properly.*

@module Module 2 · Data and users
@lesson Storing data with SQL | 35
# Storing data with SQL

The dictionary forgets everything at each restart. We move the data to **SQLite**, which comes with Python and keeps a whole database in one file.

## The database file

```python
# db.py
import os
import sqlite3

DB_PATH = os.environ.get("DB_PATH", "board.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS notices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    author_id INTEGER NOT NULL REFERENCES users(id),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
INSERT OR IGNORE INTO users (id, username, password_hash) VALUES (1, 'demo', '');
"""


def connect():
    db = sqlite3.connect(DB_PATH, check_same_thread=False)
    db.row_factory = sqlite3.Row              # read columns by name
    db.execute("PRAGMA foreign_keys = ON")    # SQLite leaves this off
    return db


def init_db():
    db = connect()
    db.executescript(SCHEMA)
    db.close()


def get_db():
    db = connect()
    try:
        yield db
    finally:
        db.close()
```

The `demo` user is the author of everything until we have real accounts. `AUTOINCREMENT` makes sure that the id of a deleted notice is never used again.

## The new main.py

```python
# main.py
import sqlite3
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from db import get_db, init_db


@asynccontextmanager
async def lifespan(app):
    init_db()          # runs once, at the start
    yield


app = FastAPI(title="Class notice board", lifespan=lifespan)
Db = Annotated[sqlite3.Connection, Depends(get_db)]

SELECT = """SELECT n.id, n.title, n.body, n.created_at, u.username AS author
            FROM notices n JOIN users u ON u.id = n.author_id"""


class NoticeIn(BaseModel):
    title: str = Field(min_length=3, max_length=100)
    body: str = Field(min_length=1, max_length=2000)


def find_notice(db, notice_id):
    row = db.execute(SELECT + " WHERE n.id = ?", (notice_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Notice not found.")
    return dict(row)


@app.get("/api/notices")
def list_notices(db: Db, limit: Annotated[int, Query(ge=1, le=100)] = 20, before: int | None = None):
    rows = db.execute(SELECT + " WHERE ? IS NULL OR n.id < ? ORDER BY n.id DESC LIMIT ?",
                      (before, before, limit))
    return [dict(row) for row in rows]


@app.get("/api/notices/{notice_id}")
def get_notice(notice_id: int, db: Db):
    return find_notice(db, notice_id)


@app.post("/api/notices", status_code=201)
def create_notice(notice: NoticeIn, db: Db):
    with db:
        cur = db.execute("INSERT INTO notices (title, body, author_id) VALUES (?, ?, ?)",
                         (notice.title, notice.body, 1))
    return find_notice(db, cur.lastrowid)
```

## Three ideas to notice

**Dependencies.** `db: Db` asks FastAPI to call `get_db`, give you the connection and close it afterwards, even if your function fails. We use `check_same_thread=False` because FastAPI may open and use the connection in different threads. That is safe here: each request has its own connection.

**Transactions.** `with db:` saves the changes if the block finishes and undoes them all if it raises an error. A write outside it, with no commit, is lost.

**Placeholders.** Each `?` keeps the data separate from the SQL. Never build a query by joining text that a user typed. The security lesson shows what happens if you do.

## SQLite or PostgreSQL?

SQLite is a real choice for a small site on one server. It allows one writer at a time, and the file lives on that server's disk. Choose **PostgreSQL** when several servers need the same data or many people write at once. The SQL here needs only small changes, such as `%s` instead of `?` with the psycopg library.

## Changing tables later

`CREATE TABLE IF NOT EXISTS` doesn't change a table that already exists. In real projects each change is a small numbered file, a **migration**, that runs once on every copy of the database. Alembic is a common tool for this in Python.

## Practice

1. Post two notices, restart the server and check that they are still there.
2. Add `GET /api/notices?q=lab`, which searches titles. Use `LIKE ?` and put the `%` signs in the value.
3. Why does the list use a `JOIN` and not a separate query for each author?

*Answer to 3: with 20 notices you would send 21 queries and not one. This is the "N+1" problem, a common reason for slow pages.*

@lesson Passwords, sessions and logins | 40
# Passwords, sessions and logins

**Authentication** asks "who are you?". **Authorisation** asks "may you do this?". This lesson builds the first.

## Never store a password

If your database leaks, plain passwords open your users' other accounts too, because many people reuse them. Store a **hash**: a value that is easy to compute from the password and practically impossible to turn back.

Ordinary hashes such as SHA-256 are the wrong tool, because they are fast. An attacker can try billions of guesses a second. Password hashes such as **Argon2**, **scrypt** and **bcrypt** are slow on purpose. Each password also gets a random **salt**, so two people with the same password have different hashes.

```python
# auth.py
import hashlib
import hmac
import secrets
import time

SESSION_SECONDS = 7 * 24 * 60 * 60


def _scrypt(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=5)


def hash_password(password):
    salt = secrets.token_bytes(16)
    return f"{salt.hex()}${_scrypt(password, salt).hex()}"


def check_password(password, stored):
    salt, _, digest = stored.partition("$")
    return hmac.compare_digest(_scrypt(password, bytes.fromhex(salt)).hex(), digest)


def _token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def start_session(db, user_id):
    token = secrets.token_urlsafe(32)
    with db:
        db.execute("INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
                   (_token_hash(token), user_id, int(time.time()) + SESSION_SECONDS))
    return token


def session_user(db, token):
    return db.execute("""SELECT u.id, u.username FROM sessions s JOIN users u ON u.id = s.user_id
                         WHERE s.token_hash = ? AND s.expires_at > ?""",
                      (_token_hash(token), int(time.time()))).fetchone()


def end_session(db, token):
    with db:
        db.execute("DELETE FROM sessions WHERE token_hash = ?", (_token_hash(token),))
```

A fast hash is fine for the session token. The token is 32 random bytes, so nobody can guess it.

Add this table to `SCHEMA` in `db.py`:

```sql
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    expires_at INTEGER NOT NULL
);
```

## How a session works

1. You sign in. The server creates a long random token and sends it in a cookie.
2. The browser returns the cookie with each request.
3. The server looks the token up and knows who you are.
4. You sign out. The server deletes the session, so the token is useless.

## The routes

```python
# main.py, add this at the end
from fastapi import Cookie, Response

import auth


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=30, pattern=r"^[a-z0-9_]+$")
    password: str = Field(min_length=10, max_length=128)


def current_user(db: Db, session: Annotated[str | None, Cookie()] = None):
    user = auth.session_user(db, session) if session else None
    if user is None:
        raise HTTPException(401, "Please sign in.")
    return user


User = Annotated[sqlite3.Row, Depends(current_user)]


@app.post("/api/signup", status_code=201)
def signup(data: Credentials, db: Db):
    try:
        with db:
            db.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)",
                       (data.username, auth.hash_password(data.password)))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "That username is taken.")
    return {"username": data.username}


@app.post("/api/login")
def login(data: Credentials, db: Db, response: Response):
    row = db.execute("SELECT id, password_hash FROM users WHERE username = ?", (data.username,)).fetchone()
    if row is None or not auth.check_password(data.password, row["password_hash"]):
        raise HTTPException(401, "Wrong username or password.")
    response.set_cookie("session", auth.start_session(db, row["id"]), max_age=auth.SESSION_SECONDS,
                        httponly=True, secure=True, samesite="lax")
    return {"username": data.username}


@app.post("/api/logout", status_code=204)
def logout(db: Db, response: Response, session: Annotated[str | None, Cookie()] = None):
    if session:
        auth.end_session(db, session)
    response.delete_cookie("session")


@app.get("/api/me")
def me(user: User):
    return {"username": user["username"]}
```

Now only signed-in people may post. Remove the old `create_notice` and put this one at the end of the file:

```python
# main.py, replace create_notice
@app.post("/api/notices", status_code=201)
def create_notice(notice: NoticeIn, db: Db, user: User):
    with db:
        cur = db.execute("INSERT INTO notices (title, body, author_id) VALUES (?, ?, ?)",
                         (notice.title, notice.body, user["id"]))
    return find_notice(db, cur.lastrowid)
```

The author comes from the session. Never take it from the request body: anyone could write another person's name there.

## The cookie's settings

| Setting | What it stops |
|---|---|
| `httponly` | JavaScript can't read the cookie, so an injected script can't steal it |
| `secure` | The browser sends it only over HTTPS (Chrome and Firefox also allow `localhost`) |
| `samesite="lax"` | Other websites can't send POST requests as you |

## Small choices that matter

- "Wrong username or password" doesn't reveal which one was wrong. A careful attacker can still measure that unknown usernames get a faster answer, and signing up also shows which names are taken.
- A minimum length helps more than rules about symbols. Let people paste from a password manager.
- For a real product, consider a tested login library or service. You also need password reset, two-step sign-in and limits on guessing.

## Practice

1. Hash the same password twice. Why are the results different, and how can `check_password` still work?
2. Sign in, copy the cookie, sign out and send the old cookie again. What do you get?
3. How would you add "sign out on all devices"?

*Answers: 1. Each hash has a new salt, which is stored in front of the `$`. 2. 401, because the session was deleted. 3. Delete every row in `sessions` with that `user_id`.*

@lesson A front end with React | 40
# A front end with React

You could update the page by hand with `document.querySelector`. As the page grows, it becomes hard to keep every part correct. With **React** you describe how the screen looks for the current data, and React updates the page when the data changes.

## Create the project

You need Node.js. In the `board` folder:

```bash
npm create vite@latest web -- --template react
cd web
npm install
```

If it asks questions, keep the default answers. **Vite** is the tool that serves your files while you work and builds small ones for the real site. During development the page and the API have different addresses, so let Vite pass API requests on:

```js
// web/vite.config.js
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
});
```

Run `fastapi dev main.py` in one terminal and `npm run dev` in another.

## Three ideas

- A **component** is a function that returns what to show. Its name starts with a capital letter.
- **Props** are its inputs: `<Notice notice={n} />`.
- **State** is data that changes: `const [notices, setNotices] = useState([])`. When you call `setNotices`, React shows the component again. Give it a new array and don't change the old one, or React won't see the difference.

## One place for requests

```js
// web/src/api.js
export async function api(path, method = "GET", data) {
  const response = await fetch("/api" + path, {
    method,
    headers: data ? { "Content-Type": "application/json" } : {},
    body: data ? JSON.stringify(data) : undefined,
  });
  if (response.status === 204) return null;
  const result = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = result?.detail;
    throw new Error(typeof detail === "string" ? detail : "Please check what you typed.");
  }
  return result;
}
```

## The app

```jsx
// web/src/App.jsx
import { useEffect, useState } from "react";
import { api } from "./api";

function Notice({ notice }) {
  return (
    <article>
      <h2>{notice.title}</h2>
      <p>{notice.body}</p>
      <small>{notice.author}, {new Date(notice.created_at).toLocaleString()}</small>
    </article>
  );
}

function Form({ fields, button, onSend }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    const form = event.currentTarget;
    setBusy(true);
    setError("");
    try {
      await onSend(Object.fromEntries(new FormData(form)));
      form.reset();
    } catch (problem) {
      setError(problem.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit}>
      {fields.map((f) => (
        <label key={f.name}>{f.label} <input required {...f} /></label>
      ))}
      <button disabled={busy}>{busy ? "Sending…" : button}</button>
      {error && <p role="alert">{error}</p>}
    </form>
  );
}

const LOGIN = [
  { name: "username", label: "Username", autoComplete: "username" },
  { name: "password", label: "Password", type: "password", autoComplete: "current-password" },
];
const NOTICE = [
  { name: "title", label: "Title", minLength: 3, maxLength: 100 },
  { name: "body", label: "Notice", maxLength: 2000 },
];

export default function App() {
  const [notices, setNotices] = useState(null);
  const [user, setUser] = useState(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    api("/notices").then(setNotices).catch(() => setFailed(true));
    api("/me").then(setUser).catch(() => setUser(null));
  }, []);

  async function login(data) {
    setUser(await api("/login", "POST", data));
  }

  async function post(data) {
    const created = await api("/notices", "POST", data);
    setNotices((old) => [created, ...(old ?? [])]);
  }

  return (
    <main>
      <h1>Class notice board</h1>
      {user ? <Form key="post" fields={NOTICE} button="Post" onSend={post} />
            : <Form key="login" fields={LOGIN} button="Sign in" onSend={login} />}
      {failed && <p role="alert">The notices didn't load. Please reload the page.</p>}
      {!failed && notices === null && <p>Loading…</p>}
      {notices?.length === 0 && <p>No notices yet.</p>}
      {notices?.map((n) => <Notice key={n.id} notice={n} />)}
    </main>
  );
}
```

There is no sign-up form yet, so create a user on the API's `/docs` page first.

## What to notice

- `useEffect(…, [])` runs after the component first appears. In development, React's strict mode runs it twice to reveal mistakes, so you see each request twice.
- `key` tells React which item is which. Use the id and not the position in the list.
- The screen handles **four states**: loading, failed, empty and full. Beginners often forget the first three, and real users with weak connections see them every day.
- The button is disabled while it sends, so a double click doesn't post twice.

## Practice

1. Add a "Sign out" button that calls `POST /logout` and sets the user to `null`.
2. Add a sign-up form. You can reuse `Form`.
3. Stop the backend and reload the page. What does a visitor see?

*Answer to 3: the message that the notices didn't load, and a sign-in form.*

@module Module 3 · Shipping
@lesson Testing a web app | 30
# Testing a web app

Every change can break something that worked yesterday. **Automated tests** check it all again in seconds.

## Test through the front door

FastAPI's `TestClient` sends requests to your app without starting a server. You test what the outside world sees, so you can rewrite the inside freely.

```python
# test_main.py
import pytest
from fastapi.testclient import TestClient

import db
from main import app

ASHA = {"username": "asha", "password": "mango-tree-river"}
LAB = {"title": "Lab moved", "body": "Physics lab is in Room 204."}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    with TestClient(app, base_url="https://testserver") as c:
        yield c


def sign_in(client, person=ASHA):
    client.post("/api/signup", json=person)
    assert client.post("/api/login", json=person).status_code == 200


def test_visitor_can_read_but_not_post(client):
    assert client.get("/api/notices").json() == []
    assert client.post("/api/notices", json=LAB).status_code == 401


def test_member_can_post(client):
    sign_in(client)
    created = client.post("/api/notices", json=LAB)
    assert created.status_code == 201
    assert created.json()["author"] == "asha"
    assert client.get("/api/notices").json() == [created.json()]


@pytest.mark.parametrize("bad", [{}, {"title": "Hi", "body": "x"}, {"title": "Fine", "body": ""}])
def test_bad_notices_are_refused(client, bad):
    sign_in(client)
    assert client.post("/api/notices", json=bad).status_code == 422


def test_wrong_password(client):
    client.post("/api/signup", json=ASHA)
    wrong = {**ASHA, "password": "not-the-password"}
    assert client.post("/api/login", json=wrong).status_code == 401


def test_username_is_unique(client):
    assert client.post("/api/signup", json=ASHA).status_code == 201
    assert client.post("/api/signup", json=ASHA).status_code == 409


def test_old_cookie_stops_working_after_logout(client):
    sign_in(client)
    cookie = client.cookies["session"]
    client.post("/api/logout")
    client.cookies.set("session", cookie)
    assert client.get("/api/me").status_code == 401
```

```bash
python -m pytest -q
```

The last line should start with `8 passed`. A deprecation warning from a library is fine. There are six functions, and the one with `parametrize` runs three times.

## How it works

- A **fixture** prepares something for each test. Here every test gets its own empty database in a temporary folder, so tests can't affect each other or your real data.
- `with TestClient(app)` runs the `lifespan` function, which creates the tables.
- The address starts with `https` because our cookie is `secure`. With `http` the client wouldn't send it back.

## What should you test?

Start with what would hurt most if it broke:

1. Who may do what: visitors, members, other members.
2. Money, marks and anything you can't undo.
3. Bad input and edges: empty, too long, zero, missing.
4. Every bug you fix. Write a test that fails first, then fix the code.

| Kind | Checks | Speed |
|---|---|---|
| Unit | One function | Very fast |
| API (above) | Routes, rules and database together | Fast |
| End to end | A real browser clicks through the app | Slow |

Have many of the first two and a few of the last, for the most important journeys such as "sign in and post". Playwright is a popular tool for browser tests.

## Does the test test anything?

A test that can't fail is useless. Break the code on purpose: remove `user: User` from `create_notice` and run the tests. If nothing turns red, your tests have a hole.

## Run them automatically

With **continuous integration** (CI), a server runs the tests at every push. In `.github/workflows/test.yml`:

```yaml
name: tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"
      - run: pip install "fastapi[standard]" pytest
      - run: python -m pytest -q
```

## Practice

1. Write a test that asks for notice 999 and expects a 404.
2. Write a test for the limit: post three notices, request `?limit=2` and check that you get the newest two.
3. Your list test passes with an empty database only. Which bug could it miss?

*Answer to 3: for example a wrong order, or a JOIN that loses rows. Always test lists with at least two items.*

@lesson Web security essentials | 35
# Web security essentials

Assume that someone will send your app the worst input they can think of. Test only apps that you own or have written permission to test. Trying these on other people's sites is a crime.

## 1. Broken access control

This is the first item on the **OWASP Top 10**, a well-known list of web risks. The app checks that you are signed in and forgets to check that the thing is yours. You change `/api/notices/7` to `/api/notices/8` and delete another person's notice.

Hiding the button isn't enough, because anyone can send the request. Check on the server, every time:

```python
# main.py, add this at the end
@app.delete("/api/notices/{notice_id}", status_code=204)
def delete_notice(notice_id: int, db: Db, user: User):
    if find_notice(db, notice_id)["author"] != user["username"]:
        raise HTTPException(403, "You can only delete your own notices.")
    with db:
        db.execute("DELETE FROM notices WHERE id = ?", (notice_id,))
```

And prove it with a test:

```python
# test_main.py, add this at the end
def test_only_the_author_can_delete(client):
    sign_in(client)
    url = f"/api/notices/{client.post('/api/notices', json=LAB).json()['id']}"
    sign_in(client, {"username": "rafi", "password": "blue-boat-seven"})
    assert client.delete(url).status_code == 403
    sign_in(client)
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
```

## 2. Injection

This code builds SQL from what the user typed:

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE users (name TEXT, phone TEXT)")
db.executemany("INSERT INTO users VALUES (?, ?)", [("asha", "0170"), ("rafi", "0180")])

typed = "x' OR '1'='1"
bad = db.execute(f"SELECT * FROM users WHERE name = '{typed}'").fetchall()
good = db.execute("SELECT * FROM users WHERE name = ?", (typed,)).fetchall()
print(len(bad), len(good))    # 2 0
```

The bad query became `WHERE name = 'x' OR '1'='1'`, which is true for every row. With a placeholder, the text stays text.

## 3. Cross-site scripting (XSS)

Someone posts a notice with this body:

```html
<img src="x" onerror="alert('This could be any script')">
```

If your page inserts it as HTML, the script runs for every reader, as that reader. React shows `{notice.body}` as plain text, so you are safe until you use `dangerouslySetInnerHTML`. In plain JavaScript use `textContent` and not `innerHTML`. If you must accept HTML, clean it with a tested library such as DOMPurify. Check links from users too: allow only `http:` and `https:`.

## 4. Requests from other sites (CSRF)

Another site can contain a form that sends a POST to yours, and the browser might add your cookie. `SameSite=Lax` stops that for POST. It doesn't stop GET links, which is one more reason why a GET must never change data.

## 5. Guessing passwords

Without a limit, a program can try thousands of passwords. Allow, for example, five wrong attempts per account and address in 15 minutes, then answer 429. Often your host or proxy can do this for you.

## 6. Secrets

- Keep keys in environment variables, never in code or in the front end. Everything that you send to a browser is public.
- Add `.env` and `*.db` to `.gitignore`.
- If a key reaches Git, replace the key. Deleting the line isn't enough: the history keeps it.

## 7. Other people's code

Your app runs hundreds of packages. Run `npm audit` and `pip-audit` regularly, update often and remove what you don't use.

## A short checklist

| Question | Yes? |
|---|---|
| Does each route check who may use it, and for which rows? | |
| Do all queries use placeholders? | |
| Is all input checked on the server? | |
| Is HTTPS on everywhere? | |
| Do errors hide the details, and do logs leave out passwords and tokens? | |
| Do you collect only the data you need? | |

## Practice

1. `GET /api/users/12/marks` returns marks to anyone who is signed in. What is the bug called, and what is the fix?
2. Add a "Delete" button that appears only on your own notices. Why do you still need the check on the server?
3. Post the `<img …>` notice on your own board. What do you see?

*Answers: 1. Broken access control: compare the user in the session with user 12, and allow staff only by an explicit rule. 3. The text itself, and no alert.*

@lesson Deploying and monitoring | 35
# Deploying and monitoring

An app on your laptop helps nobody. **Deploying** puts it on a computer that is always on. **Monitoring** tells you when it breaks, before your users do.

## One app to deploy

Build the front end:

```bash
cd web
npm run build
cd ..
```

This creates `web/dist` with small, ready files. Let FastAPI serve them, together with a health check. The `mount` line must stay at the very end, because it catches every path that no route has taken:

```python
# main.py, add this at the end
import logging
import os
import time

from fastapi import Request
from fastapi.staticfiles import StaticFiles

log = logging.getLogger("uvicorn.error")


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    ms = (time.perf_counter() - start) * 1000
    log.info("%s %s -> %s in %.0f ms", request.method, request.url.path, response.status_code, ms)
    return response


@app.get("/api/health")
def health(db: Db):
    db.execute("SELECT 1 FROM notices LIMIT 1")
    return {"status": "ok"}


if os.path.isdir("web/dist"):          # missing in tests and while you develop
    app.mount("/", StaticFiles(directory="web/dist", html=True))
```

Now the page and the API share one address, so you don't need the proxy or any cross-origin settings.

## What a host needs

List your packages in `requirements.txt`:

```text
fastapi[standard]
```

For a real project, pin exact versions, so that a new release can't surprise you. Then tell the host three things:

| Setting | Value |
|---|---|
| Build | `pip install -r requirements.txt && npm --prefix web ci && npm --prefix web run build` |
| Start | `fastapi run main.py --port $PORT` |
| Environment | `DB_PATH=/data/board.db`, and any secret keys |

`fastapi run` is the version for real use: it doesn't restart when files change, and it accepts connections from outside. Many hosts pass the port in `PORT`, but read your host's guide.

**Check the disk.** Many cloud hosts give your app a temporary disk that is wiped at each deploy, and your SQLite file goes with it. Attach a permanent disk (above, at `/data`) or use a hosted PostgreSQL.

You also need **HTTPS**. Most hosts set it up for you. On your own server, the Caddy web server gets certificates automatically.

## Before each release

1. Tests pass in CI.
2. Database changes run before the new code needs them, and the old code still works with them.
3. You know how to go back to the last version.
4. Afterwards, open the site and try the main journey yourself.

Release small changes often. When something breaks after a change of 20 lines, you know where to look.

## Back up, and practise the restore

```bash
sqlite3 /data/board.db ".backup '/backups/board-2026-03-01.db'"
```

Don't just copy the file while the app is writing to it: the copy may be broken. Do this every day by schedule and keep copies in another place. A backup that you have never restored is only a hope, so test one.

## Know when it breaks

| Signal | Question | Tool |
|---|---|---|
| Uptime | Does `/api/health` answer? | A service that checks every few minutes |
| Errors | What failed, where, for whom? | An error tracker such as Sentry |
| Speed | How long do the slowest 5% of requests take? | Request logs or metrics |
| Resources | Is the disk nearly full? | Your host's charts |

Look at the slowest 5% and not only at the average. If 95 requests take 100 ms and 5 take 4 seconds, the average is 295 ms, which sounds fine, while one visitor in 20 waits 4 seconds.

An alert should mean "a person must act now". If it rings every day for nothing, people stop reading it.

## When something breaks

First bring the site back, usually by returning to the last version. Then find the cause. Write down what happened, why, and what will stop it next time, without blaming anyone. People hide mistakes when they are punished for them.

## Practice

1. Deploy your board on a free plan. Check the host's current limits first.
2. Break something on purpose, such as a wrong `DB_PATH`. How quickly do you notice?
3. Calculate the average above yourself.

*Answer to 3: (95 × 100 + 5 × 4000) ÷ 100 = 29,500 ÷ 100 = 295 ms.*

## What's next

Add one feature that your own class needs, such as categories, comments or a Bangla version, and ask five people to try it. Then continue with **MLOps & Model Deployment** or **SQL & Databases**, or put your board in Project Lab.
