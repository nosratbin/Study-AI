"""Final exam DRAFTS for academies and verified certificates (phase 5), seeded by `python -m app.seed`.

Written from the lessons in app/content/courses/*.md. They are created UNPUBLISHED: an admin checks every question
and answer key at /admin/exams and publishes the exam. A paid exam with a wrong key does more harm than no exam.
Code-output answers were checked by running the code (tests/test_revenue_phase5.py runs them again).

Each question: (prompt, options, correct_index, explanation, topic_tag). Options are rotated by seed_assessments.rotate.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Academy, Assessment, AssessmentQuestion, Course
from app.models.enums import AssessmentKind
from app.seed_assessments import rotate

PASS_PERCENT = 70
MAX_ATTEMPTS = 3

PY_COMMON = [
    ("What does this print?\n\n```python\nfor i in range(3):\n    print(i, end=\" \")\n```",
     ["0 1 2 ", "1 2 3 ", "0 1 2 3 ", "3 3 3 "], 0, "range(3) gives 0, 1 and 2.", "loops"),
    ("What is the value of `total` after this runs?\n\n```python\ntotal = 0\nfor n in [4, 7, 1]:\n    total += n\n```",
     ["12", "3", "471", "0"], 0, "The loop adds each item: 4 + 7 + 1 = 12.", "loops"),
    ("Which line asks the user for their name and keeps it in a variable?",
     ["name = input(\"Your name? \")", "input = name(\"Your name? \")", "print(name)", "name == input()"],
     0, "input() returns what the user typed; `=` stores it in a variable.", "variables"),
    ("What is the type of the value returned by `input()`?", ["str", "int", "float", "bool"],
     0, "input() always returns a string. Use int() or float() to convert it.", "types"),
    ("What does this print?\n\n```python\nscore = 72\nif score >= 80:\n    print(\"A\")\nelif score >= 60:\n    print(\"B\")\nelse:\n    print(\"C\")\n```",
     ["B", "A", "C", "A and B"], 0, "72 is not >= 80, but it is >= 60, so the elif branch runs. Only one branch runs.", "decisions"),
]

EXAMS: list[dict] = [
    # ---------- verified-certificate exams (one per course) ----------
    {
        "course": "scratch-python-school", "title": "Verified exam: Scratch to Python", "topic": "programming", "minutes": 20,
        "questions": [
            ("In Scratch, which kind of block starts a script, such as \"when green flag clicked\"?",
             ["An event block", "A looks block", "An operator block", "A variable block"],
             0, "Event blocks (hat blocks) start scripts when something happens.", "scratch"),
            ("Which Scratch block repeats the blocks inside it a set number of times?",
             ["repeat 10", "if … then", "wait 1 seconds", "say Hello!"], 0, "`repeat` is Scratch's counted loop.", "scratch"),
            *PY_COMMON,
            ("What does this function return for `area(3, 4)`?\n\n```python\ndef area(w, h):\n    return w * h\n```",
             ["12", "7", "34", "None"], 0, "The function multiplies its two arguments: 3 × 4 = 12.", "functions"),
        ],
    },
    {
        "course": "python-oop-college", "title": "Verified exam: Python Programming & OOP", "topic": "programming", "minutes": 25,
        "questions": [
            ("What does `[x * x for x in range(4)]` produce?", ["[0, 1, 4, 9]", "[1, 4, 9, 16]", "[0, 2, 4, 6]", "[0, 1, 2, 3]"],
             0, "The comprehension squares 0, 1, 2 and 3.", "lists"),
            ("Which type stores key–value pairs, like a name mapped to a mark?", ["dict", "list", "tuple", "set"],
             0, "A dictionary maps keys to values.", "data_structures"),
            ("What does this print?\n\n```python\na = [1, 2]\nb = a\nb.append(3)\nprint(a)\n```",
             ["[1, 2, 3]", "[1, 2]", "[3]", "An error"], 0,
             "`b = a` doesn't copy the list: both names point to the same list. Use a.copy() for a real copy.", "data_structures"),
            ("Why does `0.1 + 0.2 == 0.3` give False in Python?",
             ["Floats are stored approximately in binary", "Python can't add decimals", "== only works for strings",
              "0.3 is not a number"], 0, "Floats are approximate; compare with math.isclose() instead.", "types"),
            ("Which code runs a block only when an error happens, and keeps the program going?",
             ["try / except", "if / else", "for / while", "def / return"], 0, "`except` catches the error raised in `try`.", "errors"),
            ("In `def show(*args, **kwargs):`, what is `kwargs` inside the function?",
             ["A dict of keyword arguments", "A tuple of positional arguments", "A list of every argument", "A string"],
             0, "*args collects extra positional arguments (a tuple); **kwargs collects keyword arguments (a dict).", "functions"),
            ("A `Dog` class inherits from `Animal`. Which relationship is that?",
             ["\"is a\": a Dog is an Animal", "\"has a\": a Dog has an Animal", "No relationship", "A Dog is a module"],
             0, "Inheritance models \"is a\"; composition models \"has a\".", "oop"),
            ("What is `__init__` used for in a class?",
             ["Setting up a new object's attributes", "Deleting the object", "Printing the object", "Importing the class"],
             0, "__init__ runs when an object is created and sets its starting state.", "oop"),
        ],
    },
    {
        "course": "ai-ml-basics-school", "title": "Verified exam: AI & Machine Learning Basics", "topic": "ai_fundamentals", "minutes": 20,
        "questions": [
            ("Which three things does supervised machine learning need?",
             ["Data, labels and a learning algorithm", "A robot, a camera and Wi-Fi", "Rules, a printer and a keyboard",
              "A teacher, a book and a pen"], 0, "Examples, the right answers for them, and a method that learns from both.", "ml"),
            ("Grouping customers who buy similar things, without any labels, is:",
             ["Unsupervised learning", "Supervised learning", "Reinforcement learning", "Not machine learning"],
             0, "Unsupervised learning finds groups without labels.", "ml"),
            ("A program learns to play a game by trial, reward and penalty. This is:",
             ["Reinforcement learning", "Supervised learning", "Unsupervised learning", "A spreadsheet"], 0,
             "Reinforcement learning improves from rewards and penalties.", "ml"),
            ("Why do we test a model on examples it did not see during training?",
             ["To check it works on new data, not just remembers", "To make training faster", "To delete bad data",
              "Because the training data is secret"], 0, "Testing on unseen data shows whether the model generalises.", "ml"),
            ("A model says it is 95% sure a photo shows a cat, but the photo is a dog. What does this show?",
             ["Confidence is not correctness", "The model is always right", "95% means certain", "Photos can't be classified"],
             0, "A model can be confidently wrong, so check important answers.", "ml"),
            ("A face-recognition system was trained mostly on light-skinned faces and fails more often on darker skin. What is the problem?",
             ["Bias from unrepresentative training data", "The camera is broken", "Too many labels", "The model is too small"],
             0, "Data that doesn't represent everyone leads to unfair results.", "ethics"),
            ("Which is the honest way to use AI for homework?",
             ["Use it to understand, then write the answer yourself and say how you used it",
              "Copy the AI's answer and hand it in as your own", "Ask AI to write the whole essay", "Never check what it says"],
             0, "Use AI as a helper, not a replacement, and be open about it.", "ethics"),
            ("In a neural network, what does \"learning\" change?", ["The weights", "The input photos", "The labels", "The screen size"],
             0, "Training nudges the weights so the network makes fewer mistakes.", "ml"),
        ],
    },
    {
        "course": "ml-regression-classification-college", "title": "Verified exam: Machine Learning: Regression & Classification",
        "topic": "machine_learning", "minutes": 25,
        "questions": [
            ("Why should you split off the test set before exploring or cleaning the data?",
             ["So nothing about the test set leaks into your choices", "Because pandas requires it", "To make the data bigger",
              "It doesn't matter when you split"], 0, "Decisions made after seeing test data make the final score too optimistic.", "workflow"),
            ("What is a baseline model for?", ["A simple score that any real model must beat", "The final model you ship",
                                               "A way to clean data", "A chart type"], 0,
             "E.g. always predicting the mean or the most common class.", "workflow"),
            ("Predicting a house price is which kind of task?", ["Regression", "Classification", "Clustering", "Reinforcement learning"],
             0, "The target is a number, so it's regression.", "regression"),
            ("What do Ridge and Lasso add to linear regression?", ["A penalty on large weights to reduce overfitting",
                                                                    "More training data", "Extra features", "A decision tree"],
             0, "L2 (Ridge) and L1 (Lasso) regularisation.", "regression"),
            ("Why put preprocessing (scaling, encoding) inside a scikit-learn Pipeline?",
             ["So it is fitted on training data only, preventing leakage", "Because it runs faster on a GPU",
              "So the model needs no data", "To print nicer output"], 0, "The pipeline refits preprocessing inside each fold.", "workflow"),
            ("A disease test finds 90 of 100 sick people. What is its recall?", ["0.9", "0.1", "0.45", "1.0"],
             0, "Recall = true positives / all actual positives = 90 / 100.", "classification"),
            ("Only 1% of transactions are fraud. A model that always says \"not fraud\" has 99% accuracy. What should you look at instead?",
             ["Precision and recall for the fraud class", "Accuracy only", "The number of features", "Training time"],
             0, "On imbalanced data, accuracy hides a useless model.", "classification"),
            ("Which of these is a hyperparameter rather than a learned parameter?",
             ["max_depth of a decision tree", "A linear model's weights", "A tree's split thresholds", "The model's predictions"],
             0, "Hyperparameters are chosen before training and tuned with cross-validation.", "workflow"),
        ],
    },
    # ---------- academy exams ----------
    {
        "academy": "python", "title": "Python Programming Academy: final exam", "topic": "programming", "minutes": 30,
        "questions": [
            *PY_COMMON,
            ("What does this print?\n\n```python\nnums = {3, 1, 3, 2}\nprint(len(nums))\n```", ["3", "4", "2", "An error"],
             0, "A set keeps only unique items: {1, 2, 3}.", "data_structures"),
            ("Which statement leaves a loop immediately?", ["break", "continue", "pass", "else"],
             0, "`break` exits the loop; `continue` skips to the next round.", "loops"),
            ("What does this print?\n\n```python\ndef greet(name, greeting=\"Hello\"):\n    return f\"{greeting}, {name}!\"\n\nprint(greet(\"Rina\"))\n```",
             ["Hello, Rina!", "Rina, Hello!", "greeting, name!", "An error: missing argument"], 0,
             "`greeting` has a default value, so it can be left out.", "functions"),
            ("A `Library` object keeps a list of `Book` objects. Which design is this?",
             ["Composition (\"has a\")", "Inheritance (\"is a\")", "Recursion", "A global variable"], 0,
             "The library has books; it isn't a kind of book.", "oop"),
            ("Which `with open(...)` mode adds to the end of a file without erasing it?", ["\"a\"", "\"w\"", "\"r\"", "\"x\""],
             0, "\"w\" overwrites, \"r\" reads, \"a\" appends.", "files"),
        ],
    },
    {
        "academy": "ai-ml", "title": "AI & Machine Learning Academy: final exam", "topic": "machine_learning", "minutes": 30,
        "questions": [
            ("Learning from labelled examples, such as emails marked spam or not spam, is:",
             ["Supervised learning", "Unsupervised learning", "Reinforcement learning", "Data cleaning"], 0,
             "The examples come with the right answer.", "ml"),
            ("A model scores 99% on training data and 60% on new data. What is happening?",
             ["Overfitting: it memorised the training data", "Underfitting", "Perfect generalisation", "The test set is too big"],
             0, "A large gap between training and test scores signals overfitting.", "ml"),
            ("Which metric matters most when missing a sick patient is much worse than a false alarm?",
             ["Recall", "Accuracy", "Training time", "Number of features"], 0, "Recall measures how many real positives you catch.", "ml"),
            ("Without non-linear activation functions, a stack of linear layers behaves like:",
             ["A single linear layer", "A decision tree", "A convolutional network", "A random model"], 0,
             "Composing linear maps gives another linear map.", "deep_learning"),
            ("What is the right order of one training step in PyTorch?",
             ["Forward pass → loss → backward → optimiser step", "Backward → forward → loss → step",
              "Optimiser step → forward → backward → loss", "Loss → step → forward → backward"], 0,
             "Predict, measure the error, compute gradients, update the weights.", "deep_learning"),
            ("Transfer learning is most useful when:",
             ["You have a small dataset and a model pre-trained on a large related one", "You have no data at all",
              "Your model has no layers", "You want to train from random weights only"], 0,
             "Pre-trained features let small datasets reach good accuracy.", "deep_learning"),
            ("What does attention let a transformer do?",
             ["Weigh how much each token should look at every other token", "Store the whole internet",
              "Skip training", "Read images only"], 0, "Attention mixes information across positions by learned relevance.", "deep_learning"),
            ("In retrieval-augmented generation (RAG), what happens before the language model answers?",
             ["Relevant passages are retrieved and added to the prompt", "The model is retrained", "The question is deleted",
              "The answer is chosen at random"], 0, "Retrieval grounds the answer in your own documents.", "llm"),
            ("Two texts have embeddings with a high cosine similarity. What does that suggest?",
             ["Their meanings are close", "They have the same length", "They are in different languages", "One is empty"],
             0, "Embeddings place similar meanings close together.", "llm"),
            ("Which is a responsible way to handle personal data in an AI app?",
             ["Collect only what you need and protect it", "Send everything to every model", "Store passwords in prompts",
              "Share user chats publicly"], 0, "Data minimisation and protection come first.", "ethics"),
        ],
    },
    {
        "academy": "career", "title": "Career Preparation Academy: final exam", "topic": "career", "minutes": 30,
        "questions": [
            ("What is the difference between Git and GitHub?",
             ["Git is the version control tool; GitHub hosts Git repositories online", "They are the same thing",
              "GitHub runs on your computer only; Git is a website", "Git is for images, GitHub for code"], 0,
             "Git works locally; GitHub is a hosting and collaboration service.", "git"),
            ("What is the basic Git cycle for saving work?", ["Edit → stage (git add) → commit", "Commit → edit → push",
                                                              "Push → pull → delete", "Clone → fork → merge"],
             0, "Stage the changes you want, then record them in a commit.", "git"),
            ("You pushed a bad commit to a shared branch. What is the safe way to undo it?",
             ["git revert the commit", "git reset --hard and force-push", "Delete the repository", "Edit history on everyone's computer"],
             0, "Revert adds a new commit that undoes it, without rewriting shared history.", "git"),
            ("What is the golden rule of rebasing?", ["Don't rebase commits that others already have", "Always rebase main",
                                                      "Rebase instead of committing", "Never use branches"],
             0, "Rewriting shared history breaks other people's copies.", "git"),
            ("Which file tells Git which files never to track, such as secrets or build output?",
             [".gitignore", "README.md", "LICENSE", ".gitconfig"], 0, "Patterns in .gitignore are skipped by git add.", "git"),
            ("What is the usual way to propose a change to a project on GitHub?",
             ["Open a pull request from a branch for review", "Email the files to the owner", "Push straight to main",
              "Open an issue with the whole code"], 0, "A pull request lets others review and discuss before merging.", "git"),
            ("A business has fixed costs of ৳10,000 and earns ৳50 contribution per unit. How many units must it sell to break even?",
             ["200", "500", "50", "10,000"], 0, "Break-even = fixed costs / contribution per unit = 10,000 / 50.", "business"),
            ("Which tool looks at Strengths, Weaknesses, Opportunities and Threats?", ["SWOT analysis", "PESTLE analysis",
                                                                                      "The 4Ps", "A balance sheet"],
             0, "SWOT covers internal strengths and weaknesses and external opportunities and threats.", "business"),
            ("What is a minimum viable product (MVP) for?",
             ["Testing an idea with real customers at the lowest cost", "Selling the final product at full price",
              "Avoiding talking to customers", "Writing a long business plan"], 0, "Build → Measure → Learn.", "business"),
            ("In a customer interview, which question is best?",
             ["\"Tell me about the last time you had this problem.\"", "\"Would you buy my great app?\"",
              "\"Don't you agree this is a problem?\"", "\"How much would you pay in the future?\""], 0,
             "Ask about real past behaviour, not opinions about your idea.", "business"),
        ],
    },
    {
        "academy": "data-science", "title": "Data Science Academy: final exam", "topic": "data", "minutes": 30,
        "questions": [
            ("Four workers in a shop earn ৳12,000 to ৳15,000 a month and the owner earns ৳95,000. Which number describes a typical income best?",
             ["The median", "The mean", "The range", "The highest value"], 0,
             "One very large value pulls the mean up. The median, the middle value, hardly moves.", "statistics"),
            ("What does this print?\n\n```python\nfrom statistics import mean, median\n\nmarks = [40, 50, 60, 70, 180]\nprint(mean(marks), median(marks))\n```",
             ["80 60", "60 80", "80 70", "100 60"], 0, "The sum is 400, so the mean is 400 / 5 = 80. The middle value is 60.", "statistics"),
            ("A bar chart's axis starts at 90 instead of 0. What is the problem?",
             ["Small differences look much larger than they are", "The bars can't be labelled", "The data becomes wrong",
              "Nothing: bars may start anywhere"], 0, "Readers compare the lengths of bars, so bars must start at zero.", "visualisation"),
            ("What does `df.isna().sum()` tell you about a pandas DataFrame?",
             ["How many values are missing in each column", "The total of each column", "How many rows are duplicates",
              "Which columns contain text"], 0, "isna() marks missing values as True, and sum() counts them for each column.", "pandas"),
            ("What does `df.groupby(\"district\")[\"sales\"].sum()` give?",
             ["The total sales for each district", "The number of districts", "The rows sorted by district", "The largest sale of all"], 0,
             "The rows are split by district, and the sales of each group are added.", "pandas"),
            ("Which SQL clause filters groups after `GROUP BY`, for example \"only products with at least 5 sold\"?",
             ["HAVING", "WHERE", "ORDER BY", "LIMIT"], 0, "WHERE filters rows before grouping. HAVING filters the groups.", "sql"),
            ("You want a list of all students with their marks, including students who have no marks yet. Which join do you use, starting from `students`?",
             ["LEFT JOIN marks", "INNER JOIN marks", "CROSS JOIN marks", "No join can do this"], 0,
             "A LEFT JOIN keeps every row of the left table and fills the missing side with NULL.", "sql"),
            ("What is the dot product of [1, 2, 3] and [4, 0, 2]?", ["10", "12", "[4, 0, 6]", "6"], 0,
             "Multiply the pairs and add: 1 × 4 + 2 × 0 + 3 × 2 = 10.", "maths"),
            ("In gradient descent, in which direction do you change a weight to lower the loss?",
             ["Against the gradient", "Along the gradient", "Always towards zero", "In a random direction"], 0,
             "The gradient points to where the loss grows fastest, so you step the opposite way.", "maths"),
            ("A data pipeline failed halfway and you run it again. What does it mean if the pipeline is idempotent?",
             ["Running it twice gives the same result as running it once", "It never fails", "It runs faster the second time",
              "It adds every row again"], 0, "An idempotent pipeline can be repeated safely, without duplicates.", "pipelines"),
        ],
    },
    {
        "academy": "web-development", "title": "Web Development Academy: final exam", "topic": "web_development", "minutes": 30,
        "questions": [
            ("Which element should hold the main links of a website?", ["<nav>", "<div class=\"links\">", "<footer>", "<title>"],
             0, "<nav> tells browsers and screen readers that these are the main links.", "html"),
            ("What is the `alt` text of an image for?",
             ["It describes the image for people who can't see it, or if it doesn't load", "It is the file name of the image",
              "It sets the size of the image", "It adds a border"], 0, "Screen readers read it aloud. A purely decorative image gets alt=\"\".", "html"),
            ("A box has `width: 300px`, `padding: 20px` and `border: 2px solid` on all sides, and the default `box-sizing`. How wide is it on the screen?",
             ["344px", "300px", "322px", "340px"], 0, "By default, padding and border are added: 300 + 2 × 20 + 2 × 2 = 344.", "css"),
            ("When do the rules inside `@media (min-width: 48rem) { … }` apply?",
             ["When the window is 48rem wide or wider", "When the window is narrower than 48rem", "Only when the page is printed",
              "Only on phones"], 0, "min-width means \"at least this wide\", which fits a design that starts with the phone.", "css"),
            ("What does `console.log(\"5\" + 3)` show in JavaScript?", ["53", "8", "\"5\"3", "An error"], 0,
             "With a string on one side, + joins text. Use Number(\"5\") + 3 to get 8.", "javascript"),
            ("You want to show a visitor's comment on the page. Which way is safe?",
             ["element.textContent = comment", "element.innerHTML = comment", "document.write(comment)", "eval(comment)"], 0,
             "textContent shows the text as text. innerHTML could run a script that someone hid in the comment.", "security"),
            ("The server answers a `fetch` request with 404. What does `fetch` do?",
             ["It gives you a response with `ok` set to false, so you must check it", "It throws an error by itself",
              "It tries again until it works", "It returns null"], 0, "fetch fails only if no answer arrives. Check response.ok for status codes.", "javascript"),
            ("Which status code fits best when a POST request has created a new notice?", ["201", "404", "301", "500"], 0,
             "201 Created. Codes starting with 2 mean that the request worked.", "http"),
            ("How do you put a value typed by a user into an SQL query?",
             ["With a placeholder, so that the value stays separate from the SQL", "By joining the strings with +",
              "By removing all quotes from it first", "By hiding the query in the front end"], 0,
             "Placeholders stop SQL injection, because the database never reads the value as SQL.", "security"),
            ("What does `HttpOnly` do for a session cookie?",
             ["JavaScript in the page can't read the cookie", "The cookie is sent only over HTTPS", "The cookie never expires",
              "The cookie is encrypted"], 0, "An injected script then can't steal the session. `Secure` is the setting for HTTPS only.", "security"),
        ],
    },
]


def seed_exams(db: Session) -> int:
    """Create missing exam drafts (unpublished). Existing exams are left alone: an admin may have edited them."""
    created = 0
    for i, e in enumerate(EXAMS):
        if db.scalar(select(Assessment).where(Assessment.title == e["title"])):
            continue
        course = db.scalar(select(Course).where(Course.slug == e["course"])) if "course" in e else None
        academy = db.scalar(select(Academy).where(Academy.slug == e["academy"])) if "academy" in e else None
        if not (course or academy):
            continue  # its course or academy isn't seeded yet
        exam = Assessment(title=e["title"], topic=e["topic"], time_limit_min=e["minutes"], kind=AssessmentKind.final_exam,
                          course_id=course.id if course else None, academy_id=academy.id if academy else None,
                          pass_percent=PASS_PERCENT, max_attempts=MAX_ATTEMPTS, is_published=False, is_demo=False)
        for j, (prompt, options, correct, explanation, tag) in enumerate(e["questions"]):
            if not (len(options) == 4 and 0 <= correct < 4 and len(set(options)) == 4):
                raise ValueError(f"bad question: {prompt[:50]}")
            opts, key = rotate(options, correct, i * 3 + j * 5)
            exam.questions.append(AssessmentQuestion(prompt=prompt, options=opts, correct_option=key, explanation=explanation,
                                                     topic_tag=tag, difficulty=2, order_index=j))
        db.add(exam)
        created += 1
    db.commit()
    return created
