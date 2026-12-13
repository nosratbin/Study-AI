"""Advanced practice tests (Student Plus and Pro). Scored from the stored answer keys like every assessment.

Each question: (prompt, options, correct index, explanation, topic tag). Every "What does this print?" answer is
checked by running its code in tests/test_student_plus.py.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Assessment, AssessmentQuestion
from app.models.enums import AssessmentTier, EducationLevel
from app.seed_assessments import rotate

L = EducationLevel

ADVANCED = [
    {
        "title": "Advanced Python", "topic": "programming", "level": L.college, "minutes": 15,
        "questions": [
            ("What does this print?\n\n```python\ndef add(item, bucket=[]):\n    bucket.append(item)\n    return bucket\n\n"
             "add(1)\nprint(add(2))\n```",
             ["[2]", "[1, 2]", "[1]", "Error"],
             1, "A default list is created once, when the function is defined, so both calls share it. Use `bucket=None`.", "python"),
            ("What does this print?\n\n```python\nnums = [1, 2, 3, 4, 5]\nprint(nums[-2:])\n```",
             ["[4, 5]", "[5]", "[3, 4]", "[1, 2]"],
             0, "A negative start counts from the end: `[-2:]` takes the last two items.", "python"),
            ("What does this print?\n\n```python\na = [1, 2]\nb = a\nb.append(3)\nprint(len(a))\n```",
             ["2", "3", "1", "Error"],
             1, "`b = a` copies the reference, not the list. Both names point at the same list.", "python"),
            ("What does this print?\n\n```python\nsquares = {n: n * n for n in range(4) if n % 2}\nprint(squares)\n```",
             ["{1: 1, 3: 9}", "{0: 0, 2: 4}", "{1: 1, 2: 4, 3: 9}", "{3: 9}"],
             0, "`n % 2` is truthy only for odd numbers, so only 1 and 3 are kept.", "python"),
            ("For a million items, which container makes `x in items` fastest on average?",
             ["list", "tuple", "set", "str"],
             2, "A set is a hash table, so membership takes about constant time. Lists and tuples scan every item.", "python"),
            ("What does this print?\n\n```python\ndef gen():\n    for i in range(3):\n        yield i * 2\n\nprint(sum(gen()))\n```",
             ["6", "3", "12", "[0, 2, 4]"],
             0, "The generator yields 0, 2 and 4, and sum adds them: 6.", "python"),
            ("What does this print?\n\n```python\ntry:\n    x = int(\"12a\")\nexcept ValueError:\n    x = -1\nfinally:\n"
             "    x += 1\nprint(x)\n```",
             ["0", "-1", "13", "Error"],
             0, "`int(\"12a\")` raises ValueError, so x becomes -1, and `finally` always runs: -1 + 1 = 0.", "python"),
            ("What does this print?\n\n```python\nwords = [\"pear\", \"fig\", \"banana\"]\nprint(sorted(words, key=len)[0])\n```",
             ["fig", "pear", "banana", "apple"],
             0, "Sorting by length puts the shortest word, \"fig\", first.", "python"),
        ],
    },
    {
        "title": "Advanced Machine Learning", "topic": "machine_learning", "level": L.university, "minutes": 15,
        "questions": [
            ("A model scores 99% on its training data and 62% on new test data. What is the most likely problem?",
             ["Underfitting", "Overfitting", "The test set is too large", "Too little training time"],
             1, "A large gap between training and test performance means the model memorised the training data.", "machine_learning"),
            ("95% of emails in a dataset are not spam. What accuracy does a model that always predicts \"not spam\" get?",
             ["5%", "50%", "95%", "100%"],
             2, "It is right on every non-spam email, so 95%. That is why accuracy misleads on imbalanced data.", "evaluation"),
            ("Which formula is precision?",
             ["TP / (TP + FP)", "TP / (TP + FN)", "(TP + TN) / total", "TN / (TN + FP)"],
             0, "Precision: of everything predicted positive, how much really was positive. TP / (TP + FN) is recall.", "evaluation"),
            ("With a small dataset, which gives the most reliable estimate of how a model will perform on new data?",
             ["One 50/50 train/test split", "k-fold cross-validation", "Scoring it on the training set", "Doubling the learning rate"],
             1, "k-fold cross-validation tests on every part of the data in turn and averages the results.", "evaluation"),
            ("You scale features with the mean and standard deviation of the whole dataset, then split it into train and test. "
             "What is wrong?",
             ["Nothing, this is standard practice", "Information from the test set leaks into training",
              "Linear models never need scaling", "It makes the model underfit"],
             1, "Fit the scaler on the training split only, then apply it to the test split.", "machine_learning"),
            ("What does L2 regularisation (ridge) add to the loss?",
             ["The sum of absolute weights", "The sum of squared weights", "The number of features", "The test-set error"],
             1, "L2 adds the sum of squared weights, which pushes weights towards small values. L1 uses absolute values.",
             "machine_learning"),
            ("During gradient descent the loss jumps up and down and never settles. What should you try first?",
             ["Increase the learning rate", "Decrease the learning rate", "Add more layers", "Remove the bias term"],
             1, "Steps that are too large overshoot the minimum. A smaller learning rate lets the loss settle.", "machine_learning"),
            ("Which metric suits predicting house prices?",
             ["Accuracy", "F1 score", "Mean absolute error", "Recall"],
             2, "Price is a number, so this is regression. Accuracy, F1 and recall are classification metrics.", "evaluation"),
        ],
    },
    {
        "title": "Advanced Data Analysis", "topic": "data_science", "level": L.college, "minutes": 15,
        "questions": [
            ("What does this print?\n\n```python\ndata = [3, 7, 7, 2, 9]\nprint(sorted(data)[len(data) // 2])\n```",
             ["7", "3", "9", "5.6"],
             0, "Sorted, the list is [2, 3, 7, 7, 9]. Index 2 is the middle value, the median: 7.", "statistics"),
            ("The mean income in a district is far higher than the median income. What does this suggest?",
             ["A few very high incomes pull the mean up (right skew)", "The incomes are perfectly symmetric",
              "Most people earn more than the mean", "Some values are missing"],
             0, "The median ignores extreme values; the mean does not. A much higher mean points to a long right tail.", "statistics"),
            ("Ice-cream sales and drownings rise and fall together. What is the best conclusion?",
             ["Ice cream causes drowning", "Drowning causes ice-cream sales",
              "A third factor, such as hot weather, may drive both", "The data must be wrong"],
             2, "Correlation is not causation. Hot weather increases both swimming and ice-cream sales.", "statistics"),
            ("What does this print?\n\n```python\nscores = {\"Rafi\": 72, \"Mim\": 88, \"Tanvir\": 65}\n"
             "best = max(scores, key=scores.get)\nprint(best)\n```",
             ["Mim", "88", "Rafi", "Tanvir"],
             0, "`max` goes through the keys and compares them by `scores.get`, so it returns the key with the top score.", "data"),
            ("What does this print?\n\n```python\nvalues = [10, 20, None, 30]\nclean = [v for v in values if v is not None]\n"
             "print(sum(clean) / len(clean))\n```",
             ["20.0", "15.0", "None", "Error"],
             0, "The missing value is dropped first, so the mean is (10 + 20 + 30) / 3 = 20.0.", "data"),
            ("Which chart best shows how a single numeric variable, such as exam scores, is distributed?",
             ["Pie chart", "Histogram", "Line chart over time", "A table of names"],
             1, "A histogram groups values into ranges and shows how many fall in each.", "data"),
            ("An online survey only reaches students who own smartphones. What problem does this cause?",
             ["Sampling bias", "Overfitting", "Rounding error", "Too many features"],
             0, "The sample leaves out students without smartphones, so it doesn't represent all students.", "statistics"),
            ("What does this print?\n\n```python\ntemps = [30, 32, 31, 35]\ndiffs = [b - a for a, b in zip(temps, temps[1:])]\n"
             "print(diffs)\n```",
             ["[2, -1, 4]", "[2, 1, 4]", "[-2, 1, -4]", "[30, 32, 31]"],
             0, "Zipping the list with itself shifted by one pairs each day with the next: 32-30, 31-32, 35-31.", "data"),
        ],
    },
]


def seed_advanced(db: Session) -> int:
    """Create missing advanced tests. Existing ones are left alone, because an admin may have edited them."""
    created = 0
    for i, a in enumerate(ADVANCED):
        if db.scalar(select(Assessment).where(Assessment.title == a["title"])):
            continue
        test = Assessment(title=a["title"], topic=a["topic"], level=a["level"], time_limit_min=a["minutes"],
                          tier=AssessmentTier.advanced, is_published=True, is_demo=False)
        for j, (prompt, options, correct, explanation, tag) in enumerate(a["questions"]):
            if not (len(options) == 4 and 0 <= correct < 4 and len(set(options)) == 4):
                raise ValueError(f"bad question: {prompt[:50]}")
            opts, key = rotate(options, correct, i * 3 + j * 5 + 1)
            test.questions.append(AssessmentQuestion(prompt=prompt, options=opts, correct_option=key, explanation=explanation,
                                                     topic_tag=tag, difficulty=3, order_index=j))
        db.add(test)
        created += 1
    db.commit()
    return created
