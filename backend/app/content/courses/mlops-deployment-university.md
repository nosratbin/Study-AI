@module Module 1 · Reproducible ML
@lesson Projects, environments and versions | 30
# Projects, environments and versions

A model in a notebook helps nobody. **MLOps** is the work around the model: building it again, giving it to users, and keeping it right for years. You need Python, scikit-learn and Git, and it helps to know FastAPI from **Full-Stack Web Apps**.

## "It works on my computer"

In March you report 91%. In June your teacher asks you to repeat it, and you get 88%. Four things may have changed:

| What | Keep it in |
|---|---|
| Code | Git |
| Libraries | A lock file |
| Data | A version or a hash |
| Settings and random seeds | A config file |

If you save all four, you can **reproduce** the result.

## A project folder

```text
pass-predictor/
  README.md          what it does and how to run it
  pyproject.toml     the libraries
  uv.lock            their exact versions
  config.json        settings
  data/              not in Git
  models/            not in Git
  train.py           data → model
  app.py             model → predictions
  tests/
```

Notebooks are good for exploring. When something works, move it into a `.py` file. Cells that you run in any order hide mistakes.

## Environments and lock files

Each project gets its own environment, so that two projects can use different versions. The tool **uv** creates it and writes the exact version of every library into a lock file:

```bash
pip install uv
uv init pass-predictor
cd pass-predictor
uv add scikit-learn pandas
uv run python train.py
```

On another computer, `uv sync` installs the same versions. With plain pip, `pip freeze > requirements.txt` does a similar job.

This matters for models even more than for other programs. A model that was saved with one version of scikit-learn may fail, or behave differently, in another.

## Settings outside the code

```python
import json
from dataclasses import asdict, dataclass

@dataclass(frozen=True)
class Config:
    seed: int = 0
    test_size: float = 0.2
    max_depth: int = 4

text = '{"seed": 7, "max_depth": 6}'          # stands in for config.json
config = Config(**json.loads(text))
print(asdict(config))    # {'seed': 7, 'test_size': 0.2, 'max_depth': 6}
```

A spelling mistake in the file, such as `max_dept`, gives a `TypeError` at the start and not a wrong model at the end.

## Seeds

Splits, forests and networks use random numbers. Set the seed to get the same ones again:

```python
import numpy as np
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

X, y = make_classification(n_samples=300, flip_y=0.2, random_state=0)

def run(seed):
    a, b, c, d = train_test_split(X, y, test_size=0.2, random_state=seed)
    return DecisionTreeClassifier(max_depth=4, random_state=seed).fit(a, c).score(b, d)

print(run(1) == run(1))                            # True
scores = [run(s) for s in range(20)]
print(round(max(scores) - min(scores), 2) > 0.1)   # True
```

Look at the second result: only by changing the seed, the accuracy moves by more than 10 points. So never choose the seed with the best score. Report the average over several seeds and the spread.

On a graphics card, some operations give slightly different results even with a seed. Then aim for "nearly the same" and write that down.

## The one-command test

Ask a friend to clone your project and to follow the README on a clean computer. If more than one or two commands are needed, or if they have to ask you something, repair the project and not the friend.

## Practice

1. Your score changes at each run. Name three places where randomness can come in.
2. Why do we commit the lock file but not the `data` folder?
3. Take an old notebook of yours and turn it into `train.py` with a config file.

*Answers: 1. The split, the model's own random choices, the order of the batches. Also a library update or changed data. 2. The lock file is small text and needed to rebuild. Data is large, may be private, and stays in the Git history for ever.*

@lesson Experiment tracking with MLflow | 35
# Experiment tracking with MLflow

You try different depths, features and models. After forty runs: which one had 0.93, and with which settings? A spreadsheet works until you forget to fill it in. An **experiment tracker** does it for you.

**MLflow** is a free, open-source tool. Install it with `pip install mlflow scikit-learn`.

## The words

- **Run**: one training, with everything about it.
- **Experiment**: a group of runs for the same question.
- **Parameters**: what you chose, such as `max_depth=4`.
- **Metrics**: what you measured, such as accuracy.
- **Artifacts**: files, such as the model or a chart.

## Track your runs

```python
# track.py
import mlflow
from mlflow.models import infer_signature
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split

mlflow.set_tracking_uri("sqlite:///mlflow.db")       # one local file
mlflow.set_experiment("tumour-check")

X, y = load_breast_cancer(return_X_y=True, as_frame=True)
X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.3, random_state=0, stratify=y)

for depth in [1, 3, 8]:
    with mlflow.start_run(run_name=f"depth-{depth}"):
        model = RandomForestClassifier(max_depth=depth, random_state=0).fit(X_train, y_train)
        predictions = model.predict(X_val)
        mlflow.log_params({"max_depth": depth, "seed": 0})
        mlflow.log_metrics({"accuracy": model.score(X_val, y_val), "f1": f1_score(y_val, predictions)})
        mlflow.sklearn.log_model(model, name="model", signature=infer_signature(X_val, predictions),
                                 skops_trusted_types=["sklearn.tree._tree.Tree"])

runs = mlflow.search_runs(order_by=["metrics.f1 DESC"])
print(runs[["params.max_depth", "metrics.accuracy", "metrics.f1"]].round(3).to_string(index=False))
```

Then look at them in the browser:

```bash
mlflow ui --backend-store-uri sqlite:///mlflow.db
```

Open `http://127.0.0.1:5000`. You can sort runs, compare them side by side and draw charts.

The **signature** describes the input columns and the output. Later, MLflow can refuse data with a missing column before the model returns nonsense.

`skops_trusted_types` is about safety. A manipulated model file can attack the program that opens it, so MLflow saves scikit-learn models in a safer format and refuses types that it doesn't trust. The inside of a decision tree is one of them. We allow it because we trained this model ourselves. Don't do that for a file from a stranger.

## What to log

| Always | Useful |
|---|---|
| All settings and the seed | Training time and model size |
| The version of the data | Charts, such as the confusion matrix |
| The Git commit | A few wrong predictions, to read |
| Metrics on the validation data | Metrics for each group of people |

Note one sentence for each group of runs: what did you want to find out? "Does more depth help when we have few rows?" is worth more than forty unnamed runs.

Never log passwords, keys or private data. Trackers are often shared with the whole team.

## Compare fairly

All runs must use the **same** validation data and the same metric. If you change the split between two runs, you compare the splits and not the models. And after forty runs, the best one was also a little lucky, so check it once on a test set that you haven't touched.

## The model registry

A **registry** is a list of models with version numbers. It answers: which model is in use now, who decided that, and what was there before?

```python
# register.py
import mlflow
from mlflow import MlflowClient

mlflow.set_tracking_uri("sqlite:///mlflow.db")
best = mlflow.search_runs(experiment_names=["tumour-check"], order_by=["metrics.f1 DESC"]).iloc[0]

version = mlflow.register_model(f"runs:/{best.run_id}/model", "tumour-check")
MlflowClient().set_registered_model_alias("tumour-check", "champion", version.version)

model = mlflow.sklearn.load_model("models:/tumour-check@champion")
print(type(model).__name__, "version", version.version)
```

Your app always loads `@champion`. To change the model you move the name to another version. To go back, you move it back. No code changes.

## Do you need it?

For a school project with five runs, a tidy text file is enough. As soon as you have several people or more than a day of experiments, a tracker pays for itself. **Weights & Biases** and others do the same job.

## Practice

1. Add precision and recall to the metrics. Which depth is best for recall?
2. Run A has F1 0.951 with seed 0, run B has 0.948 with seed 1. Which is better?
3. Why should the app load `@champion` and not "version 7"?

*Answers: 2. You can't tell: the difference is smaller than what a seed can cause. Use the same split and several seeds. 3. To change the model you would have to change and release the app. With a name, you change one pointer.*

@lesson Data and model versioning | 30
# Data and model versioning

The code is the same, the settings are the same, and the result is different. Somebody corrected 200 rows in the data on Tuesday. If you can't name the exact data, you can't explain the model.

## A fingerprint

A **hash** turns a file into a short text. Change one character and the hash is completely different:

```python
import hashlib

def fingerprint(data):
    return hashlib.sha256(data).hexdigest()[:12]

old = b"name,mark\nAsha,80\n"
new = b"name,mark\nAsha,81\n"
print(fingerprint(old) == fingerprint(old), fingerprint(old) == fingerprint(new))    # True False
```

Log this fingerprint with each run. It doesn't bring the old data back, but it tells you whether it changed. That is already most of the detective work.

## Keep the versions

Git is made for text and not for a file of 5 GB. Three usual ways:

| Way | How | Good for |
|---|---|---|
| Dated folders | `raw/2026-03-01/`, never changed | Small teams, simple data |
| DVC | Git keeps a small file with the hash, and the data goes to storage | Files next to code |
| Table formats | Delta Lake or Apache Iceberg keep old versions of a table | Large tables |

The most important rule costs nothing: **never change raw data**. Corrections go into a new version, together with a note about who changed what and why.

With DVC it looks like this:

```bash
pip install dvc
dvc init
dvc add data/marks.csv            # creates data/marks.csv.dvc
git add data/marks.csv.dvc data/.gitignore
git commit -m "Marks of 1 March"
dvc push                          # needs a storage place that you set up
```

`git checkout` of an old commit followed by `dvc checkout` brings back the matching data.

## Check the data before training

A broken file should stop the pipeline, and not become a bad model. Write your expectations as code:

```python
import pandas as pd

def check(df):
    problems = []
    if missing := {"student_id", "attendance", "passed"} - set(df.columns):
        return [f"missing columns: {sorted(missing)}"]
    if df.student_id.duplicated().any():
        problems.append("duplicate students")
    if not df.attendance.between(0, 100).all():
        problems.append("attendance outside 0-100")
    if not 0.05 < df.passed.mean() < 0.95:
        problems.append("almost all rows have the same label")
    return problems

good = pd.DataFrame({"student_id": [1, 2, 3], "attendance": [90, 55, 70], "passed": [1, 0, 1]})
bad = pd.DataFrame({"student_id": [1, 1, 3], "attendance": [90, 550, 70], "passed": [1, 0, 1]})
print(check(good), check(bad))    # [] ['duplicate students', 'attendance outside 0-100']
```

`between` is also false for missing values, so empty cells are found too.

## What belongs to a model version

Keep these together, so that a stranger can understand the model in two years:

- the model file and its hash
- the Git commit, the lock file and the fingerprint of the data
- the metrics, and on which data they were measured
- the input columns with units
- a **model card**

A model card is one page: what the model is for, what it must *not* be used for, the data it learned from, its results for different groups, known weaknesses, and who to contact.

## Deleting

People can ask you to delete their data. Versioned data has many copies, so plan ahead: keep names and phone numbers in one separate table, and use a random id everywhere else. Then you can delete the link in one place. Check the rules that apply to you. Sometimes you must also train the model again.

## Practice

1. Two runs have the same commit and the same settings but different scores. What do you check?
2. Add a check: at least 100 rows, and not less than half as many as last time.
3. Write a model card for the digits model from **Intro to Deep Learning & NLP**.

*Answers: 1. The fingerprint of the data, the versions of the libraries, and the seed. 2. It finds a file that was cut off during the download, a common accident.*

@module Module 2 · Serving
@lesson A prediction API with FastAPI | 40
# A prediction API with FastAPI

Now your model gets users. The common way is an API: an app sends the inputs, and your server sends the prediction.

## Online or in batches?

| | Batch | Online |
|---|---|---|
| When | For all students, every night | For one, when asked |
| Speed | Hours are fine | Usually well under a second |
| Difficulty | Easy: a script and a table | Harder: a service that must always run |

If yesterday's answer is good enough, choose batch. Many projects build an API that they don't need.

## Train and save

This model predicts whether a student will pass a course, from attendance and the average of the quizzes. The data is invented, so don't use it for real students.

```python
# train.py
import json
import os

import joblib
import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

rng = np.random.default_rng(0)
attendance, quiz = rng.uniform(30, 100, 1000), rng.uniform(0, 100, 1000)
passed = 0.05 * attendance + 0.06 * quiz + rng.normal(0, 1, 1000) > 6
X = np.c_[attendance, quiz]
X_train, X_test, y_train, y_test = train_test_split(X, passed, test_size=0.2, random_state=0)

model = make_pipeline(StandardScaler(), LogisticRegression()).fit(X_train, y_train)
score = round(model.score(X_test, y_test), 3)
os.makedirs("models", exist_ok=True)
joblib.dump(model, "models/model.joblib")
with open("models/info.json", "w") as f:
    json.dump({"version": "1", "accuracy": score, "sklearn": sklearn.__version__}, f)
print("accuracy", score)
```

The scaler is inside the pipeline, so the API can't forget it. When the preparation in training and in use differs, you get **training–serving skew**: no error, only bad predictions.

`joblib` files can run code when you open them. Load only files that you made yourself.

## The API

```python
# app.py
import json
import logging
from contextlib import asynccontextmanager

import joblib
from fastapi import FastAPI, Request
from pydantic import BaseModel, Field

log = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app):
    app.state.model = joblib.load("models/model.joblib")      # once, at the start
    with open("models/info.json") as f:
        app.state.info = json.load(f)
    yield


app = FastAPI(title="Pass predictor", lifespan=lifespan)


class Student(BaseModel):
    attendance: float = Field(ge=0, le=100, description="percent")
    quiz_average: float = Field(ge=0, le=100)


class Prediction(BaseModel):
    pass_probability: float
    model_version: str


@app.get("/health")
def health(request: Request):
    return {"status": "ok", **request.app.state.info}


@app.post("/predict")
def predict(student: Student, request: Request) -> Prediction:
    state = request.app.state
    p = state.model.predict_proba([[student.attendance, student.quiz_average]])[0, 1]
    log.info("prediction version=%s p=%.2f", state.info["version"], p)
    return Prediction(pass_probability=round(float(p), 3), model_version=state.info["version"])
```

Start it with `fastapi dev app.py` and open `/docs`.

What makes this a good service?

- The model is loaded **once** and not for each request.
- Impossible input, such as an attendance of 250, gets a 422 before it reaches the model.
- Each answer names the model version. When someone complains, you know which model it was.
- `def` and not `async def`: the calculation keeps the processor busy, and FastAPI runs it in a separate thread.

## Test it

```python
# test_app.py
import pytest
from fastapi.testclient import TestClient

from app import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def ask(client, attendance, quiz):
    return client.post("/predict", json={"attendance": attendance, "quiz_average": quiz})


def test_better_students_get_a_higher_probability(client):
    weak, strong = ask(client, 40, 20).json(), ask(client, 95, 90).json()
    assert weak["pass_probability"] < 0.1
    assert strong["pass_probability"] > 0.9


@pytest.mark.parametrize("attendance, quiz", [(250, 50), (-1, 50), (50, None), ("many", 50)])
def test_bad_input_is_refused(client, attendance, quiz):
    assert ask(client, attendance, quiz).status_code == 422


def test_health_shows_the_version(client):
    assert client.get("/health").json()["version"] == "1"
```

Run `python train.py` and then `python -m pytest -q`. You should see `6 passed`.

The first test checks the **behaviour**: more attendance and better quizzes must not lower the chance. This kind of test finds swapped columns, a mistake that accuracy alone shows only much later.

## Before real use

Add a sign-in or an API key, a limit on requests and HTTPS. And think about what happens with the number. "23% chance to pass" can discourage a student. A better use is that a teacher sees who may need help, and talks to them.

## Practice

1. Swap the two inputs in `app.py`. Which test fails?
2. Add `POST /predict-many` for up to 1,000 students. Why is one call for 1,000 much faster than 1,000 calls?
3. The app gets the attendance as 0.85 and not 85. What does your API do, and how can you prevent this?

*Answers: 2. The network and the checks cost more time than the calculation, and scikit-learn handles many rows at once. 3. It accepts 0.85 as 0.85% and predicts "fail". Say the unit in the name, such as `attendance_percent`, and watch for many very small values.*

@lesson Containers with Docker | 35
# Containers with Docker

Your API works on your laptop. The server has another Python version, no scikit-learn and another operating system. A **container** packs the program with everything that it needs, so that it runs the same everywhere.

## The words

- **Image**: the packed recipe result, read-only. Like a lunch box that is ready to go.
- **Container**: a running copy of an image. You can start many from one image.
- **Dockerfile**: the recipe.
- **Registry**: a place to store images, such as Docker Hub.

A container isn't a full virtual computer. It shares the kernel of the host, so it starts quickly and needs less memory.

## The recipe

```dockerfile
# Dockerfile
FROM python:3.13-slim

WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY models/ models/

RUN useradd --create-home runner
USER runner

EXPOSE 8000
CMD ["fastapi", "run", "app.py", "--port", "8000"]
```

`requirements.txt` holds the exact versions that you trained with, for example from `pip freeze`. Use the Python version that you trained with, too.

Build and run it:

```bash
docker build -t pass-predictor:1 .
docker run --rm -p 8000:8000 pass-predictor:1
```

`-p 8000:8000` connects port 8000 of your computer to port 8000 of the container. Open `http://127.0.0.1:8000/docs`.

## Why this order?

Each line makes a **layer**, and Docker keeps the finished ones. If something changes, it repeats that line and all the lines after it.

| You change | With the order above | If `COPY . .` came first |
|---|---|---|
| One line in `app.py` | Copies again: seconds | Installs everything again: minutes |

So put what rarely changes at the top.

## Keep it small and safe

- Use a `slim` base image. Small images download faster and contain less that can have security holes.
- Create a `.dockerignore` file, or your private data ends up in the build:

```text
.venv
.git
.env
data
__pycache__
mlflow.db
```

- **Never put secrets into an image.** Everyone who gets the image can read them, even if a later line deletes the file. Pass them when you start: `docker run --env-file .env …`.
- Don't run as `root`. That is what the `USER` line is for.
- Rebuild regularly to get security updates.

## What a container forgets

When a container is removed, the files that it wrote are gone. Keep data in a database, in cloud storage or in a **volume**:

```bash
docker run --rm -p 8000:8000 -v predictions:/srv/log pass-predictor:1
```

## Several services together

**Docker Compose** starts a group of containers with one command, `docker compose up`:

```yaml
# compose.yaml
services:
  api:
    build: .
    ports: ["8000:8000"]
    environment:
      DATABASE_URL: postgresql://app:${DB_PASSWORD}@db/app
    depends_on: [db]
  db:
    image: postgres:17
    environment:
      POSTGRES_USER: app
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes: ["dbdata:/var/lib/postgresql/data"]
volumes:
  dbdata:
```

The API finds the database under the name `db`. `depends_on` waits only until the database container has started, and not until it is ready. So the app should try the connection again if it fails at first.

## When it doesn't work

| You see | Often the reason |
|---|---|
| The page doesn't open | You forgot `-p`, or the app listens only on 127.0.0.1 inside the container |
| `ModuleNotFoundError` | The library isn't in `requirements.txt` |
| `FileNotFoundError` for the model | A `COPY` is missing, or `.dockerignore` excludes it |
| Works on your laptop but not on the server | A different processor type, for example an Apple laptop (arm64) and an Intel server (amd64). Build with `--platform linux/amd64` |

`docker logs <name>` shows the output, and `docker exec -it <name> sh` opens a terminal inside.

## Practice

1. Which lines run again after you change `requirements.txt`?
2. A friend put `COPY .env .` and later `RUN rm .env` into the Dockerfile. Is the key safe?
3. Build the image for your API and write down its size. What takes the most space?

*Answers: 1. `COPY requirements.txt .` and everything below it. 2. No. The earlier layer still contains the file. Replace the key. 3. `docker images` shows the size and `docker history` shows it for each layer. It is mostly the libraries.*

@lesson Deploying to the cloud | 35
# Deploying to the cloud

"The cloud" is someone else's computer that you rent. The question is how much work you give to the provider.

| Kind | You manage | Good for |
|---|---|---|
| Virtual machine | Everything: updates, security, restarts | Full control, steady use |
| Container service | Only your image | Most APIs. **Start here** |
| Kubernetes | A whole system of containers | Large teams with many services |
| Hosted model service | Only the model | When you don't want your own API |

## An example

Container services work in a similar way everywhere: you give them an image, and you get a web address. With Google Cloud Run, for example:

```bash
gcloud run deploy pass-predictor \
  --source . \
  --region asia-south1 \
  --memory 1Gi \
  --max-instances 3
```

This builds the image, starts it and prints an address with HTTPS. It needs a Google Cloud account with billing. The service tells your program the port in the variable `PORT`, so change the last line of the Dockerfile:

```dockerfile
CMD ["sh", "-c", "exec fastapi run app.py --port ${PORT:-8000}"]
```

Prices, free limits and commands change, so read the current page of your provider.

**Set limits before you start**: a maximum number of copies, a budget and an alert. A mistake or an attack can otherwise create a large bill overnight.

## Where?

Distance costs time. Light in a glass fibre covers about 200 km per millisecond:

```python
def best_round_trip_ms(km):
    return 2 * km / 200

for place, km in [("Mumbai", 1900), ("Singapore", 2900), ("Virginia", 13000)]:
    print(place, best_round_trip_ms(km))
```

```text
Mumbai 19.0
Singapore 29.0
Virginia 130.0
```

These are rough distances from Dhaka and the best possible times. Real ones are longer, because cables don't run straight. Opening a secure connection needs several round trips, so the difference adds up. Also check whether the data may leave the country.

## Sleeping services

Many services stop your container when nobody uses it. That saves money, but the next visitor waits for a **cold start**: the container starts, the libraries load, the model loads. This can take many seconds. Make the model small, load only what you need, or pay for one copy that stays awake.

## Change models without fear

A new model with a better test score can still be worse in real life. Three careful ways:

- **Shadow**: the new model gets a copy of the real requests. You save its answers and don't show them.
- **Canary**: 5% of the users get the new model. If all is well, you go to 25%, and then to 100%.
- **A/B test**: two groups at random, to measure which one really helps.

For a canary, the same user should always get the same model:

```python
import hashlib

def uses_new_model(user_id, percent):
    number = int(hashlib.sha256(f"canary-1:{user_id}".encode()).hexdigest(), 16)
    return number % 100 < percent

users = range(10_000)
share = sum(uses_new_model(u, 5) for u in users) / len(users)
print(0.04 < share < 0.06)                                                    # True
print(all(uses_new_model(u, 25) for u in users if uses_new_model(u, 5)))      # True
```

When you go from 5% to 25%, everyone who had the new model keeps it.

## Going back

Before each release, answer: how do we return to the old version, and how long does it take? Keep the last image and the last model. With a tag for each version (`:1`, `:2`, and never only `:latest`) it is one command. Practise it once when nothing is wrong.

## Practice

1. Your API gets 200 requests a day, all in the morning. Which kind of service do you choose?
2. Why shouldn't you use `random.random() < 0.05` for a canary?
3. The new model answers in 900 ms, the old one in 80 ms, and it is 0.5 points more accurate. What do you do?

*Answers: 1. A container service that sleeps when unused, if a slow first request is acceptable. If not, a nightly batch job may be enough. 2. The same user would get different models at different times, and you couldn't compare results per user. 3. It depends on the use. For most apps the wait costs more than 0.5 points bring. First check whether that difference is real.*

@module Module 3 · Operating
@lesson Monitoring and drift | 35
# Monitoring and drift

Normal software breaks loudly: an error, a white page. A model breaks quietly. It keeps answering, with status 200, and the answers become worse, because the world changed and the model didn't.

## Kinds of change

| Name | What changes | Example |
|---|---|---|
| Data drift | The inputs | Many more students from a new district |
| Concept drift | The link between input and answer | A new exam format: the same quiz marks now mean something else |
| Broken data | A mistake in the pipeline | Attendance comes as 0–1 and not 0–100 |

Broken data is very common and the easiest to repair. Check for it first.

## What to watch

1. **The service**: errors, speed, number of requests.
2. **The inputs**: missing values, ranges, averages.
3. **The predictions**: how many "yes"? A sudden jump from 20% to 60% is a warning.
4. **The results**: the real accuracy, as soon as the truth is known.

The fourth is the one that counts, and it often comes months later. The other three are early signs.

So save each prediction with the time, the model version, the inputs and an id, and later add what really happened. Keep only what you need, and protect it like other personal data.

## Measure drift

The **population stability index** (PSI) compares two distributions. Cut the training values into ten equal groups and see how the new values fall into them:

PSI = sum over the groups of (new share − old share) × ln(new share / old share)

```python
import numpy as np

def psi(old, new, groups=10):
    edges = np.quantile(old, np.linspace(0, 1, groups + 1))[1:-1]
    def shares(values):
        counts = np.bincount(np.searchsorted(edges, values), minlength=groups)
        return np.clip(counts / len(values), 1e-4, None)     # avoid ln(0)
    a, b = shares(old), shares(new)
    return float(((b - a) * np.log(b / a)).sum())

rng = np.random.default_rng(0)
training = rng.normal(70, 10, 5000)
print(psi(training, rng.normal(70, 10, 2000)) < 0.02)        # True
print(round(psi(training, rng.normal(65, 10, 2000)), 1))     # 0.2
print(psi(training, rng.normal(0.70, 0.1, 2000)) > 5)        # True
```

A common rule of thumb: below 0.1 is calm, 0.1 to 0.25 is worth a look, above 0.25 is a clear change. So an average that fell from 70 to 65 is already worth a look. These limits come from habit and not from a law, so adjust them to your data. The last line is the "0–1 and not 0–100" mistake, and PSI shouts.

Statistical tests, such as Kolmogorov–Smirnov, are another way. With millions of rows they call every tiny difference "significant", so look at the size of the change too.

## Drift isn't always damage

An input can move a lot without hurting the model, if the model hardly uses it. And the model can get worse while all the inputs look the same (concept drift). Drift is a reason to look and not a reason to retrain automatically.

## Watch the groups

The total accuracy can stay at 90% while it falls from 88% to 60% for one small district. Measure the important groups separately:

```python
import pandas as pd

log = pd.DataFrame({
    "district": ["Dhaka"] * 90 + ["Bandarban"] * 10,
    "right": [1] * 84 + [0] * 6 + [1] * 6 + [0] * 4,
})
print(log.right.mean())                                          # 0.9
print(log.groupby("district").right.mean().round(2).to_dict())   # {'Bandarban': 0.6, 'Dhaka': 0.93}
```

Ten rows are too few for a firm conclusion, but enough reason to collect more.

## When to retrain

- **By schedule**, for example each term. Simple and predictable.
- **By signal**: when the real accuracy falls below a limit.

Retraining isn't a repair for broken data: it teaches the model the mistake. And a new model must pass the same checks as the first one before it replaces the old.

Beware of **feedback loops**. If the model decides who gets extra lessons, those lessons change the results that you train on next.

## An alarm that helps

Each alarm needs an owner and a page that says what to do: check the pipeline, compare with last week, switch to the last model, inform the users. Decide on a **fallback** now: what does the app do without the model? Often a simple rule is fine.

## Practice

1. The share of "will fail" goes from 15% to 70% on one day. What do you check first?
2. The truth arrives after six months. What do you watch until then?
3. A shop's model retrains every night on its own recommendations. What can go wrong?

*Answers: 1. The input data: units, missing columns, a changed file. The students didn't all change in one day. 2. The service, the inputs and the predictions. You can also check a small random sample by hand. 3. Products that are never shown get no clicks, so the model learns that nobody wants them. Show some random products and learn from those.*

@lesson CI/CD for models | 35
# CI/CD for models

**Continuous integration** (CI) tests every change automatically. **Continuous delivery** (CD) brings a tested version to the users in small, safe steps. With models, not only the code changes but also the data, so there are more things to test.

## Four gates

| Gate | Question | Example |
|---|---|---|
| Code | Does the program work? | Unit tests, API tests |
| Data | Is the data in order? | Ranges, duplicates, number of rows |
| Model | Is it good enough, and good for everyone? | Better than the simple rule, no group far behind |
| Service | Does the packed version answer? | Start the container, send one request |

## The model gate as code

```python
def gate(new, current, baseline, groups, latency_ms):
    problems = []
    if new < baseline + 0.02:
        problems.append("not clearly better than the simple rule")
    if new < current - 0.005:
        problems.append("worse than the model in use")
    if weak := [g for g, score in groups.items() if score < new - 0.10]:
        problems.append(f"much weaker for {weak}")
    if latency_ms > 200:
        problems.append("too slow")
    return problems

print(gate(0.91, 0.90, 0.80, {"urban": 0.92, "rural": 0.88}, 40))    # []
print(gate(0.93, 0.90, 0.80, {"urban": 0.95, "rural": 0.74}, 40))    # ["much weaker for ['rural']"]
```

The second model has the higher total, and the gate stops it. Without the group check it would have gone to the users.

Compare the new and the current model on the **same** recent data. The old score in a report came from old data.

## A pipeline

With GitHub Actions, in `.github/workflows/model.yml`:

```yaml
name: model
on:
  push:
    branches: [main]
  pull_request:

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"
          cache: pip
      - run: pip install -r requirements.txt pytest
      - run: python train.py
      - run: python -m pytest -q
      - run: docker build -t pass-predictor:${{ github.sha }} .
      - name: Does the container answer?
        run: |
          docker run -d -p 8000:8000 pass-predictor:${{ github.sha }}
          curl --fail --retry 10 --retry-delay 2 --retry-all-errors http://127.0.0.1:8000/health
```

If one step fails, the rest doesn't run and the pull request shows a red cross. The image gets the commit as its tag, so you can always find the code for a running container.

Our training takes a second, so it can run in CI. If yours takes hours, train in a separate job, put the model into the registry, and let CI test a tiny version with a few rows to check that the code runs.

## Deliver

After the gates, a second job uploads the image and releases it: first as a canary, then to everyone. Three decisions for that job:

- **Who presses the button?** For low risk it can be automatic. If the model affects people's chances, a person should approve it.
- **Secrets** go into the settings of the CI system and never into the file. Even better, use short-lived access (OIDC) and no stored keys.
- **Other people's actions** are programs with access to your code. For important projects, pin them to a full commit hash.

## Training as a pipeline

Retraining by hand from a notebook leads to mistakes. Make it a chain of steps that a machine can repeat:

```text
get data → check data → train → evaluate → gate → register → canary
```

A scheduler such as Airflow, which you know from **Data Engineering**, or a scheduled CI job can start it.

## How mature are you?

| Level | You have |
|---|---|
| 0 | Notebooks, and models copied by hand |
| 1 | A repeatable training script, tracking, tests |
| 2 | CI, a registry, automatic release, monitoring |
| 3 | Retraining starts by itself, with gates and a way back |

Level 1 is a big step up from 0 and enough for many projects. Don't build level 3 for a model that changes once a year.

## Practice

1. A pull request changes only the README. Do you want to train the model? How can you avoid it?
2. Write a gate for a model that finds spam. Which mistake is worse there?
3. The tests are green, but the container fails on the server because of missing memory. Which gate would have caught it?

*Answers: 1. No. Use `paths-ignore` or `paths` in the trigger. 2. Usually, putting a real message into spam is worse. So require a high precision for "spam". 3. The service gate, if you start the container with the same limit: `docker run --memory 512m …`.*

@lesson Cost, latency and scaling | 35
# Cost, latency and scaling

A model that is right but slow loses its users. One that costs more than it brings gets switched off. This lesson is about the numbers behind a service.

## Latency: look at the slow ones

**Latency** is the time for one answer. **Throughput** is the number of answers per second. The average hides the bad cases, so use **percentiles**: p95 is the time within which 95% of the requests finish.

```python
import numpy as np

ms = np.array([50] * 90 + [60] * 5 + [2000] * 5)
print(ms.mean(), np.percentile(ms, 50), np.percentile(ms, 99))    # 148.0 50.0 2000.0
```

"148 ms on average" sounds fine, but nobody waited 148 ms. Most waited 50, and one in twenty waited two seconds.

If one page needs 10 calls and each is slow in 1% of the cases, then about 10% of the pages are slow:

```python
print(round(1 - 0.99 ** 10, 3))    # 0.096
```

## How many copies?

A useful rule, **Little's law**: requests in progress = requests per second × seconds per request.

At 40 requests per second with 0.25 seconds each, 10 requests are in progress at the same time. If one copy handles 4 at a time, you need at least 3 copies. Plan more than the minimum, because near 100% load the waiting line grows very quickly:

```python
def average_time(service_ms, load):          # simple model: one worker, random arrivals
    return service_ms / (1 - load)

print([round(average_time(100, load)) for load in (0.5, 0.8, 0.9, 0.99)])    # [200, 500, 1000, 10000]
```

At half load an answer takes 200 ms, and at 99% it takes 10 seconds. A target of about 60–70% leaves room for a busy moment.

## Make it faster

Measure first, then try these from cheap to expensive:

1. **Cache** answers for repeated questions.
2. **Do less**: fewer features, and no database call that you don't need.
3. **Use a smaller model.** Perhaps it is only a little worse. Measure it.
4. **Quantise**: store the weights with 8 or 4 bits and not 32 or 16.
5. **Batch**: a graphics card handles 16 requests together nearly as fast as one.
6. **Better hardware**, or more copies.

Quantising saves memory in a way that you can calculate:

```python
parameters = 7_000_000_000
for bits in (16, 8, 4):
    print(bits, "bits:", parameters * bits / 8 / 1e9, "GB")
```

```text
16 bits: 14.0 GB
8 bits: 7.0 GB
4 bits: 3.5 GB
```

You need extra memory for the calculation itself. Fewer bits can also lower the quality, so test with your own examples.

## The cost

Three ways to pay, with invented prices:

| | Fixed server | Per use | Hosted language model |
|---|---|---|---|
| You pay for | Every hour, used or not | Each second of work | Each token |
| Example price | $60 a month | $0.0004 per request | $0.30 per million tokens in, $2.50 out |

```python
def per_use(requests):
    return requests * 0.0004

def tokens(requests, tokens_in, tokens_out):
    return requests * (tokens_in * 0.30 + tokens_out * 2.50) / 1_000_000

for n in (10_000, 150_000, 1_000_000):
    print(n, "requests: per use", round(per_use(n)), "| fixed 60 | tokens", round(tokens(n, 1500, 300)))
```

```text
10000 requests: per use 4 | fixed 60 | tokens 12
150000 requests: per use 60 | fixed 60 | tokens 180
1000000 requests: per use 400 | fixed 60 | tokens 1200
```

With few users, pay per use. From 150,000 requests a month the fixed server is cheaper, if it can handle them. Look at the current prices for your own calculation.

For language models: shorten the prompt, limit the length of the answer, use a small model for easy questions, and send work that can wait through a cheaper batch service.

## Protect the service

- **Limits for each user**, so that one script can't use up everything.
- **Timeouts.** Give up after a few seconds and use the fallback.
- **Retry with growing pauses** and a little randomness. If a thousand phones retry at the same moment, they knock the server over again.
- **A budget alarm**, and a hard limit where the provider offers it.

## The other bill

Computing uses electricity, and data centres often use water for cooling. The answer is the same as for money: the smallest model that does the job, no unneeded retraining, and machines that sleep when nobody uses them.

## Practice

1. 90 requests per second, 0.2 seconds each, 5 at a time per copy, a target load of 60%. How many copies?
2. The p50 is 80 ms and the p99 is 6 seconds. What could cause it?
3. Calculate the monthly token cost for 5,000 students with 4 questions a day, 30 days, 1,200 tokens in and 250 out, at the example prices.

*Answers: 1. 18 in progress. One copy handles 5 × 0.6 = 3, so 6 copies. 2. For example cold starts, a slow database query for some users, or waiting for a free worker. 3. 600,000 requests × (1,200 × 0.30 + 250 × 2.50) ÷ 1,000,000 = 600,000 × 0.000985 = $591.*

## What's next

Take one of your models through the whole way: tracked, tested, packed, deployed, watched. Write one page about what broke. Then continue with **AI Research & Product Building**.
