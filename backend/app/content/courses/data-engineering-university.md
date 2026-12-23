@module Module 1 · Storing data
@lesson Databases, warehouses and lakes | 25
# Databases, warehouses and lakes

A **data engineer** builds the systems that collect data, clean it and deliver it where analysts, models and apps can use it. When it works, nobody notices. When it fails, every dashboard and model that depends on it is wrong.

## Two very different jobs

A shop's app asks: "What is in *this* customer's basket?" The owner asks: "How did sales by district change over two years?"

| | OLTP (transactions) | OLAP (analysis) |
|---|---|---|
| Typical question | read or change a few rows | read millions of rows, a few columns |
| Users | the app, thousands at a time | analysts, a few at a time |
| Must be | correct at every moment | fast over history |
| Examples | PostgreSQL, MySQL | BigQuery, Snowflake, ClickHouse, DuckDB |

Running heavy reports on the app's own database slows it down for customers. So we copy the data to a second system built for analysis.

## Rows or columns on disk

An OLTP database stores a whole **row** together, which is good for "fetch order 512". An analytical one stores each **column** together. To add up `amount` over 100 million orders, it reads one column and skips the other thirty. Values in the same column are also similar, so they compress well.

## Warehouse, lake and lakehouse

- A **data warehouse** holds cleaned, structured tables, ready for SQL. You decide the schema **before** loading (*schema on write*).
- A **data lake** is cheap file storage, such as Amazon S3, that holds anything: CSV, JSON, images, logs. You decide the structure when you **read** it (*schema on read*). Without good order and documentation it becomes a "data swamp".
- A **lakehouse** adds tables with transactions and versions on top of lake files, using formats such as Delta Lake or Apache Iceberg.

## Layers

Many teams move data through three layers:

```
raw (exactly as received)  →  clean (typed, checked, no duplicates)  →  marts (ready for one team's questions)
```

**Never edit the raw layer.** When you find a bug in your cleaning code, you fix the code and rebuild everything from raw.

## Do you need all this?

Probably not at first. A copy of your PostgreSQL database, or DuckDB reading files on one laptop, handles many gigabytes. Start small and move up when you can name the problem you're solving.

## Practice

1. OLTP or OLAP: (a) booking a train ticket, (b) finding the busiest route of the year, (c) changing a password, (d) monthly income by product.
2. Why does storing columns together make `SELECT AVG(price)` fast but `SELECT * WHERE id = 7` slower?
3. A team cleans its raw files in place to save space. Describe one situation in which they will regret it.

*Answers to 1: OLTP, OLAP, OLTP, OLAP.*

@lesson CSV, JSON and Parquet | 25
# CSV, JSON and Parquet

The file format decides how big your data is, how fast it loads and how many bugs you get.

## CSV: simple and risky

Everything opens a CSV. But it is only text: it has no types, no standard for missing values and several versions of the rules.

```python
import io
import pandas as pd

csv = "id,phone,district\n1,01700000001,Dhaka\n2,01800000002,\"Cox's Bazar\"\n"

bad = pd.read_csv(io.StringIO(csv))
bad["phone"].tolist()           # [1700000001, 1800000002]

good = pd.read_csv(io.StringIO(csv), dtype={"phone": "string"})
good["phone"].tolist()          # ['01700000001', '01800000002']
```

The leading zeros disappeared without any error. Always state the types of columns that matter. State the encoding too: use UTF-8, or Bangla text may turn into nonsense.

## JSON: flexible and wordy

JSON keeps numbers, text, true/false, null, lists and nested objects. APIs use it.

```json
{"id": 1, "name": "Asha", "tags": ["new", "mobile"], "address": {"district": "Dhaka"}}
```

Every row repeats every field name, so files are large. For big data use **JSON Lines** (`.jsonl`), with one object per line, so you can read it bit by bit without loading the whole file:

```python
import json

lines = ['{"id": 1, "amount": 500}', '{"id": 2, "amount": 300}']
sum(json.loads(line)["amount"] for line in lines)    # 800
```

## Parquet: built for analysis

**Parquet** is a binary format that stores data by column. It keeps the types, compresses well, and records the minimum and maximum of each block, so a reader can skip blocks it doesn't need.

```python
import os
import numpy as np

n = 200_000
rng = np.random.default_rng(0)
df = pd.DataFrame({
    "order_id": np.arange(n),
    "district": rng.choice(["Dhaka", "Khulna", "Sylhet", "Rajshahi"], n),
    "amount": rng.integers(50, 5000, n),
})
df.to_csv("orders.csv", index=False)
df.to_parquet("orders.parquet")            # needs the pyarrow package

os.path.getsize("orders.parquet") < os.path.getsize("orders.csv") / 2    # True
pd.read_parquet("orders.parquet", columns=["amount"]).shape              # (200000, 1)
```

The second call reads only one column from the disk.

| | CSV | JSON | Parquet |
|---|---|---|---|
| Can people read it? | yes | yes | no |
| Keeps types | no | partly (no dates) | yes |
| Nested data | no | yes | yes |
| Size | large | largest | small |
| Best for | small exchanges, spreadsheets | APIs, events | analysis and storage |

## Partitioning

Split big data into folders by a column that people often filter on:

```
orders/date=2026-01-01/part-0.parquet
orders/date=2026-01-02/part-0.parquet
```

A query for one day opens one folder. Don't partition by something with a huge number of values, such as `customer_id`: millions of tiny files are slower than one large file. As a rough guide, aim for files between 100 MB and 1 GB.

## Practice

1. Name three things that can go wrong when a CSV moves between two computers.
2. Which format would you choose for (a) sending 50 rows to an accountant, (b) three years of clicks for analysis, (c) an API response?
3. Run the code above and compare the time needed to read the CSV and the Parquet file.

*Answers to 2: CSV, Parquet, JSON.*

@lesson Modelling data for analysis | 30
# Modelling data for analysis

App databases are normalised: each fact is stored once, in many small tables. For analysis that means long joins and confused users. A **dimensional model** arranges the same data around the questions people ask.

## Facts and dimensions

- A **fact table** records events, with one row for each thing that happened: a sale, a click, a delivery. It has numbers to add up and keys to the dimensions. It is long and narrow.
- A **dimension table** describes the who, what, where and when: customers, products, dates. It is short and wide.

With the fact table in the middle, the picture looks like a star, so it is called a **star schema**:

```
        dim_date
           |
dim_shop — fact_sales — dim_product
```

## Build one

```sql
CREATE TABLE dim_product (product_key INTEGER PRIMARY KEY, name TEXT, category TEXT);
CREATE TABLE dim_shop    (shop_key INTEGER PRIMARY KEY, shop TEXT, district TEXT);
CREATE TABLE dim_date    (date_key INTEGER PRIMARY KEY, day TEXT, month TEXT, is_holiday INTEGER);
CREATE TABLE fact_sales (
    date_key INTEGER NOT NULL REFERENCES dim_date, shop_key INTEGER NOT NULL REFERENCES dim_shop,
    product_key INTEGER NOT NULL REFERENCES dim_product, qty INTEGER NOT NULL, amount INTEGER NOT NULL
);

INSERT INTO dim_product VALUES (1, 'Rice 5 kg', 'Grocery'), (2, 'Soap', 'Care');
INSERT INTO dim_shop VALUES (1, 'Mirpur', 'Dhaka'), (2, 'Boyra', 'Khulna');
INSERT INTO dim_date VALUES (20260103, '2026-01-03', '2026-01', 0), (20260221, '2026-02-21', '2026-02', 1);
INSERT INTO fact_sales VALUES
    (20260103, 1, 1, 2, 700), (20260103, 1, 2, 5, 250), (20260103, 2, 1, 1, 350), (20260221, 1, 1, 4, 1400);
```

Now most questions have the same shape: join the dimensions, filter, group and add up.

```sql
SELECT d.month, s.district, SUM(f.amount) AS income
FROM fact_sales AS f
JOIN dim_date AS d ON d.date_key = f.date_key
JOIN dim_shop AS s ON s.shop_key = f.shop_key
GROUP BY d.month, s.district
ORDER BY d.month, s.district;
```

| month | district | income |
|---|---|---|
| 2026-01 | Dhaka | 950 |
| 2026-01 | Khulna | 350 |
| 2026-02 | Dhaka | 1400 |

## Choose the grain first

The **grain** says what one row of the fact table means: "one product on one receipt" or "one shop on one day". Write that sentence before anything else, and never mix two grains in one table, or your sums will count things twice.

Choose the finest grain you can afford. You can always add up details, but you can't split a daily total back into receipts.

## When dimensions change

A shop moves from Khulna to Dhaka. What happens to last year's sales?

- **Type 1**: overwrite the district. This is simple, but last year's sales now appear under Dhaka.
- **Type 2**: close the old row and add a new one with a new key and `valid_from` / `valid_to` dates. Old facts keep pointing to the old row, so history stays right.

Use Type 2 when people ask "as it was then", and Type 1 for corrections such as a spelling mistake.

## Practice

1. For a ride-sharing app, write the grain of a fact table and list four dimensions.
2. Why does `dim_date` have its own table, when we could store only the date?
3. A fact table has one row for each order **line**, plus a column `delivery_fee` for the whole order. What goes wrong with `SUM(delivery_fee)`?

*Answers: (2) It holds things that are hard to calculate, such as holidays, exam seasons and financial years. (3) An order with three lines counts the fee three times.*

@module Module 2 · Pipelines
@lesson Extract, transform, load | 30
# Extract, transform, load

A **pipeline** moves data in steps:

- **Extract**: read it from the source: an API, a database, a file.
- **Transform**: clean it, fix types, join, summarise.
- **Load**: write it to the destination.

In **ELT** the raw data is loaded first and transformed inside the warehouse with SQL, often with a tool such as dbt. It keeps the raw data and is popular because warehouses are powerful.

## A small, complete pipeline

```python
import sqlite3

raw = [
    {"id": "1", "district": " dhaka ", "amount": "500"},
    {"id": "2", "district": "Khulna",  "amount": "abc"},
    {"id": "3", "district": "SYLHET",  "amount": "750"},
]

def extract():
    return raw                             # a real pipeline calls an API here

def transform(rows):
    good, rejected = [], []
    for r in rows:
        try:
            good.append((int(r["id"]), r["district"].strip().title(), int(r["amount"])))
        except ValueError:
            rejected.append(r)             # keep it, so somebody can look at it
    return good, rejected

def load(con, rows):
    with con:                              # one transaction: all rows or none
        con.executemany(
            """INSERT INTO orders (id, district, amount) VALUES (?, ?, ?)
               ON CONFLICT (id) DO UPDATE SET district = excluded.district, amount = excluded.amount""",
            rows,
        )

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, district TEXT NOT NULL, amount INTEGER NOT NULL)")

good, rejected = transform(extract())
load(con, good)
load(con, good)                            # run it twice on purpose
con.execute("SELECT * FROM orders").fetchall()    # [(1, 'Dhaka', 500), (3, 'Sylhet', 750)]
len(rejected)                              # 1
```

## Idempotent: safe to run again

Pipelines fail halfway: the network drops, a server restarts. The usual fix is to run them again. So running twice must give the **same result** as running once. This is called being **idempotent**, and it is the most important property of a pipeline.

- **Upsert** (insert, or update if the key exists), as above.
- Or **replace a whole partition**: delete the data for 2026-01-03 and insert it again, in one transaction.
- Plain `INSERT` (append) isn't idempotent: each retry adds duplicates.

## Full or incremental

A **full** load copies everything each time. It is simple and corrects itself, and it is fine for small tables. An **incremental** load copies only what changed since the last run:

```sql
CREATE TABLE source_orders (id INTEGER PRIMARY KEY, updated_at TEXT);
INSERT INTO source_orders VALUES (1, '2026-01-01 09:00'), (2, '2026-01-02 10:00'), (3, '2026-01-02 18:00');
SELECT id FROM source_orders WHERE updated_at > '2026-01-02 00:00' ORDER BY id;
```

| id |
|---|
| 2 |
| 3 |

The saved time is called a **watermark**. Two traps: rows that were **deleted** at the source never show up, and rows that arrive **late** can be missed. Many teams read the last day or two again on every run, which is safe because the load is idempotent.

## Be gentle with sources

- Read an API page by page, and respect its limits.
- Retry temporary errors (timeouts, 429, 503) with growing waits: 1, 2, 4, 8 seconds. Don't retry a 401 or 404, because it won't fix itself.
- Read from a copy (a *read replica*) and not from the database your customers are using.

## Practice

1. Change `load` to a plain `INSERT` and run it twice. What happens here? What would happen without a primary key?
2. Write the rejected rows to a table `orders_rejected` with a reason.
3. Your pipeline adds up daily sales. At 11:58 p.m. a phone without a connection makes a sale that arrives the next morning. How do you make sure it is counted on the right day?

*Answer to 3: use the time of the sale and not the time of arrival, and calculate recent days again on each run.*

@lesson Scheduling with Airflow | 30
# Scheduling with Airflow

One script can run from **cron**, the scheduler built into Linux. The line `0 2 * * * python etl.py` runs it at 2:00 every night. With twenty scripts that depend on each other you need more: order, retries, alerts, history, and the ability to run last Tuesday again. That is an **orchestrator**. **Apache Airflow** is the best known; Dagster and Prefect are alternatives.

## DAGs

In Airflow a pipeline is a **DAG** (directed acyclic graph): tasks joined by arrows that never form a circle.

```
extract → transform → load → check_quality
                         ↘ update_dashboard
```

## A DAG in Python

This is written for **Airflow 3**:

```python
from datetime import timedelta

import pendulum
from airflow.sdk import dag, task

@dag(
    schedule="0 2 * * *",
    start_date=pendulum.datetime(2026, 1, 1, tz="Asia/Dhaka"),
    catchup=False,
    default_args={"retries": 3, "retry_delay": timedelta(minutes=5)},
)
def daily_sales():

    @task
    def extract(ds=None):                  # ds is the run's date, such as "2026-01-03"
        path = f"/data/raw/sales_{ds}.json"
        # ... download that day's sales to path ...
        return path

    @task
    def transform(path):
        clean = path.replace("raw", "clean")
        # ... read path, write clean ...
        return clean

    @task
    def load(path):
        ...                                # replace that day's rows in the warehouse

    load(transform(extract()))

daily_sales()
```

- `@task` turns a function into a task. Calling one with another's result draws the arrow.
- Tasks may run on different machines. The value they return travels through Airflow's own database (**XCom**), so return a small thing like a **path**, never the data itself.
- `catchup=False` means "don't run all the missed days since `start_date`".

In Airflow 2 the import was `from airflow.decorators import dag, task`. Check which version you have, because many tutorials are older.

## Use the run's date, not today's date

A task that calls `datetime.now()` gives a different answer when you run it again next week. A task that uses the run's date (`ds`) always processes the same day. Together with an idempotent load, this lets you **backfill**: run January again after fixing a bug.

## Good habits

1. **Small tasks.** If `load` fails, only `load` runs again.
2. **No heavy work at the top of the file.** Airflow reads DAG files again and again, so a database query outside a task runs each time.
3. **Alert on failure**, and alert when a run is late. A pipeline that never started sends no error.
4. **Secrets** belong in Airflow connections or a secret manager, never in code.
5. **Let Airflow schedule, not calculate.** Do heavy work in the database or in Spark, and let Airflow give the orders.

## When you don't need it

For one or two jobs, use cron or a scheduled GitHub Actions workflow. Airflow is a system with its own database and servers to look after.

## Practice

1. Draw a DAG: download weather, download sales, join them, train a model, send an email. Which tasks can run at the same time?
2. What does the cron line `30 6 * * 5` mean?
3. A task inserts rows with `INSERT` and has `retries=3`. What could go wrong?

*Answers: (1) The two downloads. (2) 6:30 every Friday. (3) If it fails after inserting some rows, the retry inserts them again.*

@lesson Batch versus streaming | 25
# Batch versus streaming

**Batch**: collect data, then process it in one go, every hour or every night. **Streaming**: process each event soon after it happens.

| | Batch | Streaming |
|---|---|---|
| Delay | minutes to a day | milliseconds to seconds |
| Difficulty | lower | much higher |
| Running it again | easy | needs planning |
| Good for | reports, training models, salaries | fraud alerts, live maps, monitoring |

Ask, "What will somebody **do** with data that is one second old?" If the answer is "look at it tomorrow morning", use batch. Running a small batch every five minutes covers many cases that people call "real time".

## An event log

Streaming systems are built around a **log**: a list where new events are added at the end. **Apache Kafka** is the best known.

```
producers → topic "payments" [ e0 | e1 | e2 | e3 | ... ] → consumers
                                               ↑ each consumer remembers its own position (offset)
```

- **Producers** write events to a **topic**. **Consumers** read them at their own speed.
- Events stay for days, so a new consumer can read from the start, and a broken one can go back.
- A topic is split into **partitions** so that many machines can share the work. Order is guaranteed only **within** a partition. If you use the account number as the key, all events for one account stay in order.

## Windows

You can't add up a stream that never ends, so you cut time into **windows**:

```python
from collections import defaultdict

events = [(1, 100), (4, 50), (7, 200), (12, 80), (14, 20), (9, 30)]   # (second, amount), in order of arrival

windows = defaultdict(int)
for second, amount in events:
    windows[second // 5 * 5] += amount
dict(windows)                   # {0: 150, 5: 230, 10: 100}
```

These are **tumbling** windows of 5 seconds: 0–4, 5–9, 10–14.

## Late events

Look at the last event. It **happened** at second 9 but **arrived** after second 14. Phones lose their connection, so this is normal.

- **Event time**: when it happened. This is nearly always the one you want.
- **Processing time**: when your system saw it.

A system can't wait forever, so it uses a **watermark**: "I assume that everything up to second 9 has now arrived". Events later than that are dropped or handled separately. A longer wait is more accurate and slower.

## Delivery promises

| Promise | Meaning |
|---|---|
| At most once | may lose events, never repeats them |
| At least once | never loses events, may repeat them |
| Exactly once | the *effect* happens once; needs support from every part of the system |

The practical choice is usually **at least once plus an idempotent consumer**: give each event an id and ignore ids you have already handled.

```python
seen, balance = set(), 0
for event_id, amount in [("a", 100), ("b", 50), ("a", 100)]:   # "a" was delivered twice
    if event_id in seen:
        continue
    seen.add(event_id)
    balance += amount
balance                         # 150
```

## Practice

1. Batch or streaming: (a) monthly electricity bills, (b) blocking a stolen card, (c) recommendations updated each night, (d) a live cricket score.
2. Change the window size to 10 seconds and calculate the totals by hand.
3. In the last example `seen` grows forever. How would you limit it?

*Answers: (1) Batch, streaming, batch, streaming. (2) 0–9: 380, 10–19: 100. (3) Keep ids only for as long as a repeat is likely, for example 24 hours, or store them in a table with a unique key.*

@module Module 3 · Quality and scale
@lesson Data quality tests | 25
# Data quality tests

Code usually fails loudly. Data fails quietly: the pipeline is green, the dashboard loads, and the numbers are wrong. Tests make data fail loudly too.

## What to test

| Check | Question | Example |
|---|---|---|
| **Completeness** | is anything missing? | `order_id` is never NULL |
| **Uniqueness** | are there repeats? | one row per `order_id` |
| **Validity** | are values allowed? | amount > 0, district is in the list |
| **Consistency** | do tables agree? | every `customer_id` exists in `customers` |
| **Freshness** | is it new enough? | the latest row is under 24 hours old |
| **Volume** | is the amount normal? | today's rows are 50–150% of the usual number |

## Write a check as a query that finds bad rows

Zero rows means that the check passes. When it fails, you can see the problem at once.

```python
import sqlite3

con = sqlite3.connect(":memory:")
con.executescript("""
CREATE TABLE orders (id INTEGER, customer_id INTEGER, amount INTEGER);
CREATE TABLE customers (id INTEGER PRIMARY KEY);
INSERT INTO customers VALUES (1), (2);
INSERT INTO orders VALUES (10, 1, 500), (11, 2, -40), (12, 9, 300), (12, 1, 250);
""")

CHECKS = {
    "id is present": "SELECT * FROM orders WHERE id IS NULL",
    "id is unique": "SELECT id FROM orders GROUP BY id HAVING COUNT(*) > 1",
    "amount is positive": "SELECT * FROM orders WHERE amount <= 0",
    "customer exists": """SELECT o.* FROM orders o LEFT JOIN customers c ON c.id = o.customer_id
                          WHERE c.id IS NULL""",
}

def run_checks(con):
    return {name: bad for name, sql in CHECKS.items() if (bad := con.execute(sql).fetchall())}

for name, bad in run_checks(con).items():
    print("FAILED", name, bad)
```

```text
FAILED id is unique [(12,)]
FAILED amount is positive [(11, 2, -40)]
FAILED customer exists [(12, 9, 300)]
```

Tools such as **dbt tests** and **Great Expectations** do the same with less code, and they keep a history of the results.

## Stop or warn?

- **Stop** the pipeline when publishing would do harm: repeated payments, an empty table.
- **Warn** when it looks strange but may be real: sales are 60% higher (perhaps it is the week before Eid).

Too many false alarms teach people to ignore them. Remove or adjust a check that is always wrong.

## Where to test

1. **On arrival**: is the shape right? If a supplier renames `amount` to `total`, you want to know now.
2. **After transforming**: keys, ranges, row counts before and after a join.
3. **Before publishing**: build the new table under another name, test it, then swap it in. Users never see a broken version. This pattern is called **write, audit, publish**.

## Data contracts

Most breakages come from a change upstream that nobody announced. A **data contract** is a written agreement with the team that produces the data: which columns, which types, how fresh, and how they will warn you about changes. Check it automatically.

## Practice

1. Add a check that no order is over 100,000 taka. Should it stop the pipeline or warn?
2. Before a join there were 10,000 rows; after it there are 10,240. What probably happened? Which check catches it?
3. Write a freshness check for a table with a `created_at` column.

*Answer to 2: the join key is repeated in the other table, so rows multiplied. Check that the key is unique there, or compare the row counts.*

@lesson Containers with Docker | 30
# Containers with Docker

"It works on my laptop" usually means different versions of Python, libraries or system tools. A **container** packs your program with everything it needs, so that it runs the same way on your laptop, a colleague's and a server.

## The words

- An **image** is a read-only package: files, libraries, and the command to start.
- A **container** is a running copy of an image.
- A **Dockerfile** is the recipe for an image.
- A **registry**, such as Docker Hub, stores images.

A container isn't a full virtual machine. Containers share the system's kernel, so they start quickly and use less memory.

## A Dockerfile for a pipeline

```dockerfile
FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN useradd --create-home runner
USER runner

CMD ["python", "etl.py"]
```

```bash
docker build -t sales-etl:1.0 .
docker run --rm sales-etl:1.0
```

## Layers and the cache

Each step creates a **layer**, and Docker reuses the layers that haven't changed. We copy `requirements.txt` and install **before** copying the code. When you change only the code, Docker skips the slow installation. With `COPY . .` first, every small edit would install everything again.

## Containers forget

When a container is removed, the files written inside it are gone. Keep data in a **volume** or a folder on the host, and pass settings through the environment:

```bash
docker run --rm -v "$(pwd)/data:/app/data" --env-file .env sales-etl:1.0
```

Never copy a `.env` file or a password into an image. Anyone who has the image can read it, even if a later step deletes the file. Add a `.dockerignore`:

```
.env
.git
.venv
__pycache__
data
```

## Several containers: Compose

```yaml
services:
  db:
    image: postgres:17
    environment:
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      retries: 10
  etl:
    build: .
    environment:
      DATABASE_URL: postgresql://postgres:${DB_PASSWORD}@db:5432/postgres
    depends_on:
      db:
        condition: service_healthy
volumes:
  pgdata:
```

`docker compose up` starts both. Inside this network, the database's address is simply the name of its service: `db`. The health check makes the pipeline wait until the database is ready, not just started.

## Good habits

1. Choose exact versions (`python:3.13-slim`, and versions in `requirements.txt`). The tag `latest` changes under your feet.
2. Run as a normal user, not as root.
3. One job for each container.
4. Rebuild regularly to get security updates.

## Practice

1. Put the pipeline from "Extract, transform, load" in a container.
2. In the Dockerfile, move `COPY . .` above the `pip install` line, change one line of code and build again. How long does it take now, and why?
3. Your container writes `report.csv`, but you can't find it on your laptop. What did you forget?

*Answer to 3: a volume. The file was written inside the container and disappeared with it.*

@lesson Cost and privacy | 25
# Cost and privacy

Two questions follow every data project: what does it cost, and should we have this data at all?

## Where the money goes

| Part | You pay for | How to save |
|---|---|---|
| Storage | GB per month | Parquet, compression, deleting old data |
| Queries | data scanned or machine time | partitions; select only the columns you need |
| Moving data | GB leaving a region or a cloud | keep compute close to the data |
| Machines | hours, even when idle | stop them when nobody is using them |

**Example with invented prices.** A warehouse charges $5 for each TB scanned. A dashboard scans a table of 200 GB and refreshes every 10 minutes, day and night:

```python
refreshes = 24 * 6 * 30                    # in a 30-day month
tb_per_refresh = 200 / 1000
round(refreshes * tb_per_refresh * 5)      # 4320
```

That is $4,320 a month. If the table is partitioned by day and the dashboard reads only today's 2 GB, it costs about $43. If it also refreshes hourly, it costs about $7. Nobody would notice the difference on the screen.

Set a **budget alert** on the first day of any cloud project. A forgotten machine or an endless loop can be expensive.

## Personal data

**Personal data** is anything that can identify somebody: a name, a phone number, an ID number, a location, sometimes only a combination of details. A birth date, a gender and a small area together are often enough to point to one person.

Principles that appear in most privacy laws:

1. **Purpose**: collect it for a clear reason and tell people what it is.
2. **Minimise**: take only what that reason needs.
3. **Limit time**: decide when you will delete it.
4. **Protect**: encrypt it, and give access only to those who need it.
5. **Respect rights**: people can ask to see, correct or delete their data.

Laws differ between countries and change. Check the current rules in Bangladesh, and those of the countries your users live in, with someone qualified.

## Techniques

**Masking** shows only a part: `01700****01`.

**Pseudonymising** replaces the real value with a code, so you can still count and join:

```python
import hashlib, hmac

KEY = b"keep-this-in-a-secret-manager"     # an example; never write a real key in code

def pseudonym(phone):
    return hmac.new(KEY, phone.encode(), hashlib.sha256).hexdigest()[:16]

pseudonym("01700000001") == pseudonym("01700000001")    # True
pseudonym("01700000001") == pseudonym("01700000002")    # False
```

Why not a plain hash? There are only about a billion possible 11-digit mobile numbers, so anyone could hash them all and look yours up. The secret key prevents that. Pseudonymised data still counts as personal data, because whoever has the key can link it back.

**Aggregating** publishes groups and not people. Avoid groups so small that you can guess who is in them: "1 student in this village failed" isn't anonymous.

## Deleting is harder than it looks

A customer asks you to delete their data. It is in the app database, the raw files, the clean tables, a data mart, a backup and an analyst's spreadsheet. If you know where personal data flows (**lineage**), this is possible. If not, it's guesswork. Keep personal details in as few places as you can and use a key everywhere else.

## Practice

1. The dashboard above now reads 2 GB and refreshes every hour. Calculate the monthly cost.
2. A school wants a public dataset of exam results. Which columns do you remove, and what else do you check?
3. Choose an app you use. List five things it knows about you, and for each one, whether it needs it.

*Answer to 1: 720 refreshes × 0.002 TB × $5 = $7.20.*

## What's next

Build a small pipeline of your own: download free data every day, check it and draw one chart. Then continue with **MLOps & Model Deployment**.
