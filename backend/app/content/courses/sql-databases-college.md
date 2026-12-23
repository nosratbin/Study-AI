@module Module 1 · Relational databases
@lesson Tables, rows and keys | 20
# Tables, rows and keys

A spreadsheet works for one person and a few hundred rows. An app with thousands of users needs more: many people reading and writing at once, rules that stop bad data, and quick answers. That is the job of a **database**.

A **relational database** stores data in **tables**. **SQL** (Structured Query Language) is the language you use to define, change and ask about them. The same ideas work in PostgreSQL, MySQL, SQLite and SQL Server, with small differences.

## Try it yourself

Everything in this course runs in **SQLite**, which comes with Python. In a notebook:

```python
import sqlite3

con = sqlite3.connect(":memory:")      # a temporary database; use a file name to keep it
con.execute("PRAGMA foreign_keys = ON")
con.execute("SELECT 'hello'").fetchall()    # [('hello',)]
```

You can also use a free online SQLite editor. Where PostgreSQL differs, the lesson says so.

## A table

```sql
CREATE TABLE students (
    id        INTEGER PRIMARY KEY,
    name      TEXT NOT NULL,
    district  TEXT NOT NULL
);

INSERT INTO students (id, name, district) VALUES
    (1, 'Asha',   'Dhaka'),
    (2, 'Babu',   'Khulna'),
    (3, 'Chitra', 'Dhaka'),
    (4, 'Dipu',   'Sylhet');
```

- Each **row** is one student. Each **column** has a name and a type.
- `NOT NULL` means that the value is required.
- SQL statements end with a semicolon. Keywords aren't case-sensitive, but writing them in capitals makes queries easier to read.

## Primary keys

A **primary key** identifies each row. It must be unique and never empty. Names make bad keys because two students can both be called Asha. A number the database gives out, or a random UUID, is safer than real-life values such as phone numbers, which people change.

## Foreign keys

Which student took which course? Keep courses in their own table, and record each enrolment as a pair of ids:

```sql
CREATE TABLE courses (
    id     INTEGER PRIMARY KEY,
    title  TEXT NOT NULL UNIQUE,
    fee    INTEGER NOT NULL
);

CREATE TABLE enrolments (
    student_id  INTEGER NOT NULL REFERENCES students(id),
    course_id   INTEGER NOT NULL REFERENCES courses(id),
    mark        INTEGER,
    PRIMARY KEY (student_id, course_id)
);
```

`REFERENCES` makes a **foreign key**: the value must exist in the other table. With it, you can't enrol student 99 if there is no student 99. The primary key here is a **pair**, so a student can't be enrolled twice in the same course.

(SQLite checks foreign keys only after `PRAGMA foreign_keys = ON`. PostgreSQL always checks them.)

## NULL

`mark` may be **NULL**, which means "unknown" or "not yet". NULL isn't 0 and isn't an empty string.

## Practice

1. Which of these is a good primary key for a table of library books: title, author, ISBN, or a number the database gives out? What if the library owns three copies of the same book?
2. What does the primary key `(student_id, course_id)` prevent? What does it allow?
3. Write `CREATE TABLE teachers` with an id, a required name and an optional phone number.

@lesson Designing a schema | 25
# Designing a schema

A **schema** is the plan of your tables and how they connect. Fixing a plan takes minutes. Changing a schema full of real data can take days.

## Start from the sentences

Describe the system in plain words, then underline the nouns:

> A **library** lends **books** to **members**. A book can have several **authors**. A member borrows a book on a date and returns it later.

Nouns become tables: `books`, `members`, `authors`. The action "borrows" connects two of them and has its own facts (dates), so it becomes a table too: `loans`.

## Three kinds of relationship

| Kind | Example | How to store it |
|---|---|---|
| **One to many** | one member has many loans | a foreign key on the "many" side: `loans.member_id` |
| **Many to many** | books and authors | a table in between: `book_authors` |
| **One to one** | a member and their card | a foreign key with `UNIQUE` |

```
members 1 ──── * loans * ──── 1 books 1 ──── * book_authors * ──── 1 authors
```

## Writing it

```sql
CREATE TABLE members (
    id      INTEGER PRIMARY KEY,
    name    TEXT NOT NULL,
    email   TEXT NOT NULL UNIQUE
);
CREATE TABLE authors (
    id      INTEGER PRIMARY KEY,
    name    TEXT NOT NULL
);
CREATE TABLE books (
    id      INTEGER PRIMARY KEY,
    title   TEXT NOT NULL,
    copies  INTEGER NOT NULL DEFAULT 1 CHECK (copies >= 0)
);
CREATE TABLE book_authors (
    book_id    INTEGER NOT NULL REFERENCES books(id),
    author_id  INTEGER NOT NULL REFERENCES authors(id),
    PRIMARY KEY (book_id, author_id)
);
CREATE TABLE loans (
    id           INTEGER PRIMARY KEY,
    book_id      INTEGER NOT NULL REFERENCES books(id),
    member_id    INTEGER NOT NULL REFERENCES members(id),
    borrowed_on  TEXT NOT NULL,
    returned_on  TEXT,
    CHECK (returned_on IS NULL OR returned_on >= borrowed_on)
);
```

## Let the database protect you

- `NOT NULL`: this value is required.
- `UNIQUE`: no two rows share it.
- `CHECK`: a rule that every row must follow.
- `DEFAULT`: the value used when none is given.

Your app should check input too, to show friendly messages. But apps have bugs, and data can also arrive from scripts and other tools. The database is the last line of defence.

## Choosing types

| Data | Good choice |
|---|---|
| Money | whole poisha as an integer, or `NUMERIC(10,2)` in PostgreSQL. **Never a float**: 0.1 + 0.2 isn't exactly 0.3 |
| Dates | `DATE` or `TIMESTAMPTZ` in PostgreSQL; in SQLite, text as `YYYY-MM-DD`, which also sorts correctly |
| Phone numbers | text, because a number would lose the leading 0 |
| Yes or no | `BOOLEAN` (SQLite stores 0 and 1) |

## Practice

1. A school has teachers, classes and subjects. A teacher can teach many subjects, and a subject can have many teachers. Which tables do you need?
2. Why does `loans` have its own id instead of the primary key `(book_id, member_id)`?
3. Draw a schema for a tea stall that sells on credit: customers, items, sales and payments.

*Answer to 2: the same member may borrow the same book again later.*

@lesson Normalisation | 25
# Normalisation

**Normalisation** means organising tables so that each fact is stored **once**. When a fact is stored in many places, sooner or later two of them disagree.

## The problem

| order_id | customer | phone | items |
|---|---|---|---|
| 1 | Rahim | 01700-000001 | rice, oil |
| 2 | Karim | 01700-000002 | oil |
| 3 | Rahim | 01700-000001 | lentils |

What goes wrong?

- **Update**: Rahim's number changes. Update one row, forget the other, and now Rahim has two numbers.
- **Insert**: a new customer with no orders yet has nowhere to go.
- **Delete**: remove order 2 and Karim's phone number is lost.
- **Search**: "Which orders include oil?" means searching inside text. (Would "oil" also match "foil"?)

## First normal form (1NF): one value in each cell

No lists in a cell. Give each item its own row:

| order_id | item | qty |
|---|---|---|
| 1 | rice | 2 |
| 1 | oil | 1 |
| 2 | oil | 3 |

Columns called `item1`, `item2`, `item3` are the same mistake in disguise. The fourth item has nowhere to go.

## Second normal form (2NF): facts about the whole key

The key above is `(order_id, item)`. Suppose we add `item_price`. The price depends only on the **item**, which is part of the key, so it belongs in an `items` table.

## Third normal form (3NF): facts about nothing but the key

If `orders` has `customer_id`, `customer_name` and `phone`, then the name and phone depend on the customer, not on the order. Move them to `customers`.

A sentence to remember: every column depends on **the key, the whole key, and nothing but the key**.

## The result

```sql
CREATE TABLE customers (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT NOT NULL UNIQUE
);
CREATE TABLE items (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, price INTEGER NOT NULL
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id), ordered_on TEXT NOT NULL
);
CREATE TABLE order_lines (
    order_id    INTEGER NOT NULL REFERENCES orders(id),
    item_id     INTEGER NOT NULL REFERENCES items(id),
    qty         INTEGER NOT NULL CHECK (qty > 0),
    unit_price  INTEGER NOT NULL,
    PRIMARY KEY (order_id, item_id)
);
```

Why is `unit_price` in `order_lines` when `items` already has a price? Because they are different facts. `items.price` is the price **today**. `order_lines.unit_price` is what the customer **paid then**. Without it, raising a price would rewrite every old receipt.

## When to break the rules

Reports over millions of rows sometimes keep a ready-made total or a copied name for speed. This is **denormalisation**. Do it only after you have measured a real problem, and decide who keeps the copy up to date.

## Practice

1. Which normal form does a column `subjects = "Maths, Physics"` break?
2. A table `exam_results(student_id, subject_id, mark, teacher_name)` has the key `(student_id, subject_id)`, and each subject has one teacher. What is wrong, and how do you fix it?
3. Take a messy spreadsheet you know (a class list, a club budget) and split it into normalised tables.

*Answers: (1) First. (2) `teacher_name` depends only on `subject_id`, part of the key, which breaks 2NF. Move it to the `subjects` table, or better, store a `teacher_id` there.*

@module Module 2 · Querying
@lesson SELECT, WHERE and ORDER BY | 25
# SELECT, WHERE and ORDER BY

We'll use one small table for this lesson and the next:

```sql
CREATE TABLE sales (
    id INTEGER PRIMARY KEY, shop TEXT NOT NULL, item TEXT NOT NULL,
    qty INTEGER NOT NULL, price INTEGER NOT NULL, sold_on TEXT NOT NULL, note TEXT
);
INSERT INTO sales VALUES
    (1, 'Mirpur', 'rice',    10,  70, '2026-01-03', NULL),
    (2, 'Mirpur', 'oil',      4, 180, '2026-01-03', 'credit'),
    (3, 'Uttara', 'rice',     6,  72, '2026-01-04', NULL),
    (4, 'Uttara', 'oil',      5, 185, '2026-01-05', NULL),
    (5, 'Uttara', 'lentils',  3, 130, '2026-01-05', 'credit'),
    (6, 'Mirpur', 'rice',     8,  70, '2026-02-01', NULL);
```

## Choosing columns

```sql
SELECT item, qty * price AS total
FROM sales
WHERE shop = 'Mirpur';
```

| item | total |
|---|---|
| rice | 700 |
| oil | 720 |
| rice | 560 |

`AS` names a column in the result. `SELECT *` returns every column, which is handy while exploring. In an app, name the columns you need.

Text goes in **single** quotes. In standard SQL, double quotes are for names of tables and columns.

## Conditions

| Condition | Meaning |
|---|---|
| `qty >= 5 AND item = 'rice'` | both are true |
| `item IN ('oil', 'lentils')` | one of a list |
| `qty BETWEEN 4 AND 8` | 4 and 8 are included |
| `item LIKE 'r%'` | starts with r (`%` = any text, `_` = one character) |
| `NOT shop = 'Uttara'` | the opposite |

`AND` is worked out before `OR`, so use brackets when you mix them:

```sql
SELECT id FROM sales
WHERE (item = 'oil' OR item = 'lentils') AND qty > 3
ORDER BY id;
```

| id |
|---|
| 2 |
| 4 |

Without the brackets it would mean "all oil, or lentils over 3".

## NULL needs IS

NULL means unknown, and unknown = unknown isn't true, it's unknown. So `note = NULL` never matches anything. Write `IS NULL` or `IS NOT NULL`:

```sql
SELECT id FROM sales WHERE note IS NOT NULL ORDER BY id;
```

| id |
|---|
| 2 |
| 5 |

There is a trap here: `WHERE note <> 'credit'` returns **no rows** from this table, because for the other rows the note is NULL and the comparison is unknown.

## Sorting and limiting

```sql
SELECT id, item, qty FROM sales
ORDER BY qty DESC, id
LIMIT 3;
```

| id | item | qty |
|---|---|---|
| 1 | rice | 10 |
| 6 | rice | 8 |
| 3 | rice | 6 |

Without `ORDER BY` the database may return rows in **any** order, even if they look sorted today. When values can tie, add a unique column such as `id` so the order is always the same.

`SELECT DISTINCT shop FROM sales` removes repeated rows from the result.

## Practice

Write queries for:

1. Sales in January 2026, newest first.
2. The three different items sold, in alphabetical order.
3. Sales worth 700 taka or more.

*Answers: (1) `WHERE sold_on >= '2026-01-01' AND sold_on < '2026-02-01' ORDER BY sold_on DESC, id`. (2) `SELECT DISTINCT item FROM sales ORDER BY item`. (3) `WHERE qty * price >= 700`, which gives ids 1, 2 and 4.*

@lesson Aggregates and GROUP BY | 25
# Aggregates and GROUP BY

An **aggregate** turns many rows into one value. This lesson uses the `sales` table from the previous lesson.

```sql
SELECT COUNT(*) AS rows, SUM(qty * price) AS income, MIN(qty) AS smallest, MAX(qty) AS largest
FROM sales;
```

| rows | income | smallest | largest |
|---|---|---|---|
| 6 | 3727 | 3 | 10 |

`COUNT(*)` counts rows. `COUNT(note)` counts only the rows where `note` isn't NULL, and `COUNT(DISTINCT item)` counts different values:

```sql
SELECT COUNT(*), COUNT(note), COUNT(DISTINCT item) FROM sales;
```

| all | with a note | items |
|---|---|---|
| 6 | 2 | 3 |

## One result for each group

```sql
SELECT shop, COUNT(*) AS sales, SUM(qty * price) AS income
FROM sales
GROUP BY shop
ORDER BY income DESC;
```

| shop | sales | income |
|---|---|---|
| Mirpur | 3 | 1980 |
| Uttara | 3 | 1747 |

The rule: every column in `SELECT` must be in `GROUP BY` or inside an aggregate. `SELECT shop, item, SUM(qty) ... GROUP BY shop` makes no sense, because each shop has several items. PostgreSQL refuses it. SQLite picks an item from any row, which is worse, because the result looks fine.

## Filtering groups with HAVING

`WHERE` filters **rows before** grouping. `HAVING` filters **groups after**:

```sql
SELECT item, SUM(qty) AS units
FROM sales
WHERE sold_on < '2026-02-01'
GROUP BY item
HAVING SUM(qty) >= 5
ORDER BY units DESC;
```

| item | units |
|---|---|
| rice | 16 |
| oil | 9 |

The rice sold on 1 February was removed by `WHERE`. Lentils (3 units) were removed by `HAVING`.

## The order SQL works in

You write `SELECT` first, but the database works like this:

```
FROM → WHERE → GROUP BY → HAVING → SELECT → ORDER BY → LIMIT
```

That is why `WHERE SUM(qty) > 5` is an error: when `WHERE` runs, there are no groups yet.

## Grouping by month, and conditional sums

```sql
SELECT substr(sold_on, 1, 7) AS month,
       SUM(CASE WHEN item = 'rice' THEN qty ELSE 0 END) AS rice_units,
       SUM(qty) AS all_units
FROM sales
GROUP BY month
ORDER BY month;
```

| month | rice_units | all_units |
|---|---|---|
| 2026-01 | 16 | 28 |
| 2026-02 | 8 | 8 |

`CASE WHEN ... THEN ... ELSE ... END` is SQL's if/else. With real dates in PostgreSQL, use `date_trunc('month', sold_on)`.

## Averages

`AVG` skips NULLs. Is a missing mark "not taken" or "zero"? The two give different averages, so decide first. `AVG(COALESCE(mark, 0))` treats missing marks as zero, because `COALESCE` returns the first value that isn't NULL.

## Practice

1. Find the total units and the average price for each item.
2. Which shops have more than one sale on credit?
3. Explain in one sentence the difference between `WHERE` and `HAVING`.

*Answer to 2: none. `WHERE note = 'credit' GROUP BY shop HAVING COUNT(*) > 1` returns no rows, because each shop has one.*

@lesson JOINs | 30
# JOINs

Normalised tables keep each fact once. A **join** puts them back together when you need an answer. We continue with `students`, `courses` and `enrolments` from the first lesson and add some rows:

```sql
INSERT INTO courses VALUES (1, 'Python', 500), (2, 'SQL', 400), (3, 'Statistics', 450);
INSERT INTO enrolments VALUES (1, 1, 82), (1, 2, 75), (2, 1, 64), (3, 2, NULL);
```

## INNER JOIN: only the matches

```sql
SELECT s.name, c.title, e.mark
FROM enrolments AS e
JOIN students AS s ON s.id = e.student_id
JOIN courses  AS c ON c.id = e.course_id
ORDER BY s.name, c.title;
```

| name | title | mark |
|---|---|---|
| Asha | Python | 82 |
| Asha | SQL | 75 |
| Babu | Python | 64 |
| Chitra | SQL | NULL |

`ON` says how rows match: the foreign key equals the primary key. Short **aliases** (`s`, `c`, `e`) keep the query readable. `JOIN` on its own means `INNER JOIN`.

Dipu isn't in the result, because there is no enrolment for Dipu.

## LEFT JOIN: keep everything on the left

```sql
SELECT s.name, COUNT(e.course_id) AS courses
FROM students AS s
LEFT JOIN enrolments AS e ON e.student_id = s.id
GROUP BY s.id, s.name
ORDER BY s.name;
```

| name | courses |
|---|---|
| Asha | 2 |
| Babu | 1 |
| Chitra | 1 |
| Dipu | 0 |

Where there is no match, the columns from the right table are NULL. That is why we count `e.course_id`, not `*`: `COUNT(*)` would give Dipu 1, for the row full of NULLs.

## Finding what is missing

```sql
SELECT c.title
FROM courses AS c
LEFT JOIN enrolments AS e ON e.course_id = c.id
WHERE e.course_id IS NULL;
```

| title |
|---|
| Statistics |

"Customers who never ordered" and "products never sold" follow the same pattern.

## A common bug

A condition on the right table inside `WHERE` turns a left join back into an inner join:

```sql
SELECT s.name, e.mark
FROM students AS s
LEFT JOIN enrolments AS e ON e.student_id = s.id AND e.mark >= 70
ORDER BY s.name, e.mark;
```

| name | mark |
|---|---|
| Asha | 75 |
| Asha | 82 |
| Babu | NULL |
| Chitra | NULL |
| Dipu | NULL |

Here the condition is in `ON`, so every student stays. Move `e.mark >= 70` to `WHERE` and only Asha is left, because NULL >= 70 isn't true.

## Rows that multiply

If one student has 2 enrolments and 3 payments, joining both tables to `students` gives 2 × 3 = 6 rows, and `SUM(amount)` counts each payment twice. When a total looks too big, check for this. Add up each table separately first, then join the totals:

```sql
WITH fees AS (
    SELECT e.student_id, SUM(c.fee) AS owed
    FROM enrolments AS e JOIN courses AS c ON c.id = e.course_id
    GROUP BY e.student_id
)
SELECT s.name, COALESCE(f.owed, 0) AS owed
FROM students AS s LEFT JOIN fees AS f ON f.student_id = s.id
ORDER BY s.name;
```

| name | owed |
|---|---|
| Asha | 900 |
| Babu | 500 |
| Chitra | 400 |
| Dipu | 0 |

`WITH` names a query so you can use it like a table. It is called a **common table expression (CTE)**, and it lets you build a long query in readable steps.

## Practice

1. List each course with its number of students, including courses with none.
2. Show the average mark for each course. What happens to Chitra's NULL?
3. List pairs of students from the same district. (Hint: join `students` to itself with `a.district = b.district AND a.id < b.id`.)

*Answers: (1) Python 2, SQL 2, Statistics 0. (2) Python 73, SQL 75: AVG skips the NULL. (3) Asha and Chitra.*

@module Module 3 · Databases in apps
@lesson INSERT, UPDATE and transactions | 25
# INSERT, UPDATE and transactions

## Changing data

```sql
CREATE TABLE accounts (
    id INTEGER PRIMARY KEY, owner TEXT NOT NULL,
    balance INTEGER NOT NULL CHECK (balance >= 0)
);
INSERT INTO accounts (id, owner, balance) VALUES (1, 'Asha', 1000), (2, 'Babu', 300);

UPDATE accounts SET balance = balance + 50 WHERE id = 2;
```

Now Babu has 350. To remove rows, use `DELETE FROM accounts WHERE id = 2`.

**Always write the WHERE.** `DELETE FROM accounts;` with no condition empties the whole table. A safe habit is to run a `SELECT` with the same `WHERE` first, look at the rows, and only then change it to `UPDATE` or `DELETE`.

## Transactions: all or nothing

Asha sends Babu 200 taka. That takes two updates. If the power fails between them, 200 taka disappears. A **transaction** groups them:

```sql
BEGIN;
UPDATE accounts SET balance = balance - 200 WHERE id = 1;
UPDATE accounts SET balance = balance + 200 WHERE id = 2;
COMMIT;

SELECT owner, balance FROM accounts ORDER BY id;
```

| owner | balance |
|---|---|
| Asha | 800 |
| Babu | 550 |

`COMMIT` makes both changes permanent together. `ROLLBACK` cancels everything since `BEGIN`.

## In Python

```python
import sqlite3

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE accounts (id INTEGER PRIMARY KEY, balance INTEGER NOT NULL CHECK (balance >= 0))")
con.executemany("INSERT INTO accounts VALUES (?, ?)", [(1, 800), (2, 550)])
con.commit()

def transfer(con, src, dst, amount):
    if amount <= 0:
        raise ValueError("amount must be positive")
    with con:                              # commits, or rolls back if anything fails
        con.execute("UPDATE accounts SET balance = balance + ? WHERE id = ?", (amount, dst))
        con.execute("UPDATE accounts SET balance = balance - ? WHERE id = ?", (amount, src))

try:
    transfer(con, 1, 2, 5000)              # Asha doesn't have 5,000
except sqlite3.IntegrityError as e:
    print(e)                               # CHECK constraint failed: balance >= 0

con.execute("SELECT balance FROM accounts ORDER BY id").fetchall()   # [(800,), (550,)]
```

The first update had already added 5,000 to Babu's account. When the second broke the `CHECK`, the whole transaction was rolled back and nobody gained money from nothing.

A real transfer should also check that both accounts exist: an `UPDATE` that matches no rows isn't an error. Look at `cursor.rowcount`.

## ACID

| Letter | Promise |
|---|---|
| **A**tomic | all of the changes happen, or none |
| **C**onsistent | the rules (`CHECK`, foreign keys) hold afterwards |
| **I**solated | transactions running at the same time don't see each other's half-finished work |
| **D**urable | once committed, a change survives a crash |

## Two people at once

Two customers buy the last ticket at the same moment. If the app **reads** the stock (1 left), then **writes** 0, both may succeed. Do the check and the change in one statement:

```sql
CREATE TABLE tickets (id INTEGER PRIMARY KEY, stock INTEGER NOT NULL);
INSERT INTO tickets VALUES (1, 1);
UPDATE tickets SET stock = stock - 1 WHERE id = 1 AND stock > 0;
```

Then check how many rows changed. If it is 0, the tickets have sold out.

## Practice

1. What does the table contain after `BEGIN; DELETE FROM accounts; ROLLBACK;`?
2. An online order must reduce the stock, create the order and record the payment. Which of these belong in one transaction?
3. Change `transfer` so that it raises an error when the destination account doesn't exist.

*Answer to 1: everything it had before.*

@lesson Indexes and speed | 25
# Indexes and speed

To find one name in a phone book, you don't read every page. The names are in order, so you jump. An **index** gives a table the same advantage.

## Without an index

```python
import sqlite3

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL, district TEXT NOT NULL)")
rows = ((i, f"user{i}@example.com", f"D{i % 64}") for i in range(200_000))
con.executemany("INSERT INTO users VALUES (?, ?, ?)", rows)

def plan(sql):
    return con.execute("EXPLAIN QUERY PLAN " + sql).fetchall()[0][3]

q = "SELECT * FROM users WHERE email = 'user150000@example.com'"
print(plan(q))                  # SCAN users
```

**SCAN** means that the database read all 200,000 rows.

## With an index

```python
con.execute("CREATE INDEX idx_users_email ON users (email)")
print(plan(q))                  # SEARCH users USING INDEX idx_users_email (email=?)
```

**SEARCH** means that it jumped to the right place. Most databases store an index as a **B-tree**, a sorted tree with many branches at each step. Finding one row among millions takes only a few steps.

In PostgreSQL, put `EXPLAIN ANALYZE` in front of a query to see its plan and its real time.

## What gets an index

- The **primary key** and every **UNIQUE** column get one automatically.
- **Foreign keys** don't in PostgreSQL or SQLite. Add an index yourself when you join or filter on them.
- Add one to columns that you often use in `WHERE`, `JOIN` or `ORDER BY`.

## Indexes on two columns

```sql
CREATE TABLE logins (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, at TEXT NOT NULL);
CREATE INDEX idx_logins_user_at ON logins (user_id, at);
```

It works like a phone book sorted by family name, then by first name. It helps to find a `user_id`, or a `user_id` with a range of dates. It doesn't help much when you search by `at` alone, just as a phone book doesn't help you find everyone whose first name is Rina.

## Why not index everything?

Each index takes up disk space, and every `INSERT`, `UPDATE` and `DELETE` must keep it up to date. An index also helps little when most rows match, such as `WHERE is_active = 1` when nearly everyone is active.

## Queries that can't use an index

| Slow | Why | Better |
|---|---|---|
| `WHERE lower(email) = 'a@b.com'` | the index holds `email`, not `lower(email)` | index the expression: `CREATE INDEX ... ON users (lower(email))` |
| `WHERE name LIKE '%rahim'` | the start is unknown | search from the start (`'rahim%'`), or use full-text search |

## The N+1 problem

The most common speed problem in apps isn't a missing index. It is asking too many questions:

```
SELECT * FROM posts LIMIT 50;                 1 query
SELECT * FROM users WHERE id = 17;            and then one more for each post: 50 queries
```

Fetch it all with one join, or with one `WHERE id IN (...)`. In a framework, look for "eager loading".

## Practice

1. Print the plan for `SELECT * FROM users WHERE district = 'D5'`, add an index, and print it again.
2. A table has an index on `(district, age)`. Which queries can use it well: by district, by age, by district and age?
3. Time the email query 1,000 times with and without the index.

*Answer to 2: the first and the third.*

@lesson SQL injection and how to prevent it | 25
# SQL injection and how to prevent it

**SQL injection** happens when text typed by a user becomes part of a SQL command. It has been one of the most common serious weaknesses in web apps for decades, and it is easy to prevent. We'll see it in a small database on our own computer. Never try it on a system that isn't yours: that is illegal, even "just to test".

## The mistake

```python
import sqlite3

con = sqlite3.connect(":memory:")
con.executescript("""
CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, is_admin INTEGER);
INSERT INTO users VALUES (1, 'asha@example.com', 0), (2, 'admin@example.com', 1);
""")

def find_user_unsafe(email):
    sql = f"SELECT id, email FROM users WHERE email = '{email}'"    # DON'T do this
    return con.execute(sql).fetchall()

find_user_unsafe("asha@example.com")     # [(1, 'asha@example.com')]
find_user_unsafe("' OR '1'='1")          # [(1, 'asha@example.com'), (2, 'admin@example.com')]
```

The second input closes the quote early, so the database receives:

```
SELECT id, email FROM users WHERE email = '' OR '1'='1'
```

`'1'='1'` is always true, so every user is returned. In a login form the same trick can let someone in without a password.

## The fix: parameters

```python
def find_user(email):
    return con.execute("SELECT id, email FROM users WHERE email = ?", (email,)).fetchall()

find_user("asha@example.com")            # [(1, 'asha@example.com')]
find_user("' OR '1'='1")                 # []
```

The SQL and the value travel **separately**. The database never reads the value as a command; it just looks for someone with that strange email address and finds nobody.

- SQLite uses `?`. The usual PostgreSQL drivers for Python use `%s`: `cur.execute("... WHERE email = %s", (email,))`. That is a **placeholder**, not Python's `%` formatting, so keep the comma between the query and the values.
- An ORM such as SQLAlchemy or Django uses parameters for you, unless you build raw SQL text yourself.

Don't try to remove quotes by hand. You will miss a case, and you'll break names like O'Brien.

## Names of columns can't be parameters

Placeholders work only for **values**. If users can choose how to sort, use a list of allowed names:

```python
SORTS = {"newest": "id DESC", "email": "email"}

def list_users(sort):
    order = SORTS.get(sort, "id DESC")   # anything unknown gets the default
    return con.execute(f"SELECT id FROM users ORDER BY {order}").fetchall()

list_users("email")                      # [(2,), (1,)]
list_users("id; DROP TABLE users")       # [(2,), (1,)]
```

This f-string is safe, because the text can only be one of **our own** values.

## More layers

1. **Least privilege**: the app's database user shouldn't be able to drop tables.
2. **Validate input**: an email field should contain an email address. This helps, but it doesn't replace parameters.
3. **Hide details**: show users "Something went wrong" and write the SQL error in your private log.
4. **Back up**, and practise restoring.
5. **Never store passwords as plain text**. Store a slow hash, such as Argon2 or bcrypt.

## Practice

1. Rewrite safely: `con.execute("DELETE FROM users WHERE id = " + user_id)`.
2. Search your own project for f-strings and `+` near `execute`. Is each one safe?
3. Someone says, "We check the input in JavaScript, so we're safe." What is wrong with that?

*Answers: (1) `con.execute("DELETE FROM users WHERE id = ?", (user_id,))`. (3) An attacker can send a request straight to the server without using your page.*

## What's next

Continue with **Data Engineering** to move data between systems, or with **Machine Learning: Regression & Classification** to learn from it.
