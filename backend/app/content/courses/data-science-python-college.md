@module Module 1 · NumPy
@lesson Arrays and shapes | 25
# Arrays and shapes

**NumPy** is the foundation of data science in Python. Its main object, the **array**, holds many numbers of the same type in one block of memory, which makes calculations fast and code short. pandas, scikit-learn and PyTorch all build on the same ideas.

Google Colab has everything in this course installed. On your own computer run `pip install numpy pandas matplotlib`.

## Creating arrays

```python
import numpy as np

marks = np.array([72, 85, 60, 91])
marks.shape                     # (4,)
marks.dtype.kind                # 'i'

np.zeros(3)                     # array([0., 0., 0.])
np.arange(0, 10, 2)             # array([0, 2, 4, 6, 8])
np.linspace(0, 1, 5)            # array([0.  , 0.25, 0.5 , 0.75, 1.  ])
```

`'i'` means integer and `'f'` means float. An array has **one** type: mix integers and floats and everything becomes float.

## Two dimensions

Rows are students, columns are subjects (Bangla, English, Maths):

```python
scores = np.array([[70, 65, 80],
                   [55, 60, 90],
                   [88, 79, 95],
                   [40, 52, 61]])

scores.shape                    # (4, 3)
scores.ndim                     # 2
scores.size                     # 12
```

Read the shape as "4 rows, 3 columns". Print it often: most NumPy errors are shape errors.

## Axes

Functions such as `mean` and `sum` can work along one **axis**. The axis you name is the one that **disappears**.

```python
scores.mean(axis=0)             # array([63.25, 64.  , 81.5 ])
scores.sum(axis=1)              # array([215, 205, 262, 153])
```

`axis=0` collapses the rows, leaving one mean per subject. `axis=1` collapses the columns, leaving one total per student.

When a notebook shows a **single** NumPy value, recent versions display its type too: `scores.max()` appears as `np.int64(95)`. It behaves like the ordinary number 95, and `print(scores.max())` shows just `95`. In this course the comments show the plain number.

## Changing shape

```python
a = np.arange(6)
a.reshape(2, 3)                 # array([[0, 1, 2], [3, 4, 5]])
a.reshape(3, -1).shape          # (3, 2)
scores.T.shape                  # (3, 4)
```

`-1` means "work this one out for me". The total number of elements must stay the same: six numbers can't become a 4 × 2 array.

## Practice

1. Make an array of the numbers 1 to 12 and reshape it to 3 rows and 4 columns. What is the sum of each column?
2. What shape do you get from `np.zeros((2, 5)).T`?
3. For `scores`, find each student's highest mark with `max` and the right axis.

*Answers: (1) 15, 18, 21, 24. (2) (5, 2). (3) `scores.max(axis=1)` gives 80, 90, 95, 61.*

@lesson Vectorised maths | 25
# Vectorised maths

With a list you write a loop. With an array you write the formula once and it applies to every element. This is called **vectorisation**.

```python
import numpy as np

prices = np.array([120, 450, 80, 1000])
prices * 1.15                   # array([ 138. ,  517.5,   92. , 1150. ])
prices + 10                     # array([ 130,  460,   90, 1010])
```

Compare with a list, where `*` means "repeat":

```python
[120, 450] * 2                  # [120, 450, 120, 450]
```

## Array with array

Arrays of the same shape combine element by element:

```python
qty = np.array([2, 1, 5, 3])
prices * qty                    # array([ 240,  450,  400, 3000])
(prices * qty).sum()            # 4090
prices @ qty                    # 4090
```

`@` is the dot product: multiply pairs, then add.

## Why it's faster

The loop runs in compiled code instead of Python. For a million numbers a vectorised sum of squares is usually tens of times faster than a Python loop. Measure it yourself:

```python
import time

x = np.random.default_rng(0).random(1_000_000)

t = time.perf_counter(); total = 0.0
for v in x: total += v * v
loop = time.perf_counter() - t

t = time.perf_counter(); fast = (x * x).sum()
vec = time.perf_counter() - t

abs(total - fast) < 1e-6        # True
```

Print `loop / vec` to see the speed-up on your machine.

## Broadcasting

NumPy can combine **different** shapes by stretching the smaller one. Compare shapes from the right: two sizes match if they are equal or one of them is 1.

```python
scores = np.array([[70, 65, 80],
                   [55, 60, 90]])          # shape (2, 3)
bonus = np.array([5, 0, 2])                # shape (3,)

scores + bonus                  # array([[75, 65, 82], [60, 60, 92]])
```

To subtract each **student's** own mean, the means need shape (2, 1), not (2,). `keepdims=True` does that:

```python
row_mean = scores.mean(axis=1, keepdims=True)
row_mean.shape                  # (2, 1)
(scores - row_mean).round(1)    # array([[ -1.7,  -6.7,   8.3], [-13.3,  -8.3,  21.7]])
```

Without `keepdims`, `scores - scores.mean(axis=1)` raises `ValueError`, because 3 and 2 don't match. With a square array it would give a **wrong answer with no error**, which is worse, so always check shapes.

## Useful functions

```python
np.sqrt(np.array([1, 4, 9]))              # array([1., 2., 3.])
np.where(scores >= 60, "pass", "fail")    # array([['pass', 'pass', 'pass'], ['fail', 'pass', 'pass']], dtype='<U4')
np.array([3, 1, 2]).argmax()              # 0
```

`argmax` returns the **position** of the largest value, not the value.

## Practice

1. Temperatures in °C are 20, 25, 30, 35. Convert them to °F with one expression (°F = °C × 9/5 + 32).
2. Standardise `x = np.array([2., 4., 6., 8.])`: subtract the mean and divide by the standard deviation. Check that the result has mean 0 and standard deviation 1.
3. Which pairs of shapes broadcast: (4, 3) with (3,), (4, 3) with (4,), (4, 3) with (4, 1)?

*Answers: (1) 68, 77, 86, 95. (3) The first and the third.*

@lesson Indexing and filtering | 25
# Indexing and filtering

## Picking elements and slices

```python
import numpy as np

scores = np.array([[70, 65, 80],
                   [55, 60, 90],
                   [88, 79, 95],
                   [40, 52, 61]])

scores[0, 2]                    # 80
scores[1]                       # array([55, 60, 90])
scores[:, 0]                    # array([70, 55, 88, 40])
scores[1:3, :2]                 # array([[55, 60], [88, 79]])
scores[-1, -1]                  # 61
```

The pattern is `array[rows, columns]`. A colon alone means "all". As with lists, the end of a slice isn't included.

## Boolean masks

A comparison gives an array of True and False. Use it as an index to keep only the True positions:

```python
maths = scores[:, 2]
maths > 75                      # array([ True,  True,  True, False])
maths[maths > 75]               # array([80, 90, 95])
(maths > 75).sum()              # 3
(maths > 75).mean()             # 0.75
```

True counts as 1, so `sum` counts the matches and `mean` gives the proportion.

Combine conditions with `&` (and), `|` (or) and `~` (not), with brackets around each part:

```python
bangla = scores[:, 0]
scores[(bangla >= 50) & (maths >= 85)]    # array([[55, 60, 90], [88, 79, 95]])
```

Python's `and` doesn't work here. It raises `ValueError: The truth value of an array ... is ambiguous`.

## Changing values with a mask

```python
raw = np.array([45, -1, 78, 130, 66])     # marks out of 100; two are impossible
clean = raw.astype(float)
clean[(raw < 0) | (raw > 100)] = np.nan
clean                           # array([45., nan, 78., nan, 66.])
np.nanmean(clean)               # 63.0
```

`nan` means "not a number" and marks a missing value. An ordinary `mean` that includes a `nan` returns `nan`; `nanmean` ignores them.

## Sorting by one column

`argsort` returns the order of the positions:

```python
order = np.argsort(-maths)      # minus sign: largest first
order                           # array([2, 1, 0, 3])
scores[order][:2]               # array([[88, 79, 95], [55, 60, 90]])
```

## Views and copies

A slice is a **view** of the same memory, so changing it changes the original:

```python
a = np.array([1, 2, 3, 4])
b = a[:2]
b[0] = 99
a                               # array([99,  2,  3,  4])
```

Use `a[:2].copy()` when you want an independent array. Boolean masks always return a copy.

## Practice

Use the `scores` array.

1. Select the English column (column 1) for the last two students.
2. How many students scored under 60 in Bangla?
3. Select the rows where the mean mark is at least 70.

*Answers: (1) `scores[2:, 1]` gives 79, 52. (2) 2. (3) `scores[scores.mean(axis=1) >= 70]` gives the rows for students 0 and 2.*

@module Module 2 · pandas
@lesson DataFrames and Series | 25
# DataFrames and Series

NumPy arrays hold one type and have no names. Real tables have text, numbers and dates side by side, with headings. **pandas** adds these.

- A **Series** is one column with an index.
- A **DataFrame** is a table: several Series sharing one index.

## Creating and loading

Usually you load a file with `pd.read_csv("sales.csv")`. So that everyone has the same data, we'll read the text of a small file directly:

```python
import io
import pandas as pd

csv = """date,shop,item,qty,price
2026-01-03,Mirpur,rice,10,70
2026-01-03,Mirpur,oil,4,180
2026-01-03,Uttara,rice,6,72
2026-01-04,Mirpur,rice,8,70
2026-01-04,Uttara,oil,5,185
2026-01-04,Uttara,lentils,3,130
"""
df = pd.read_csv(io.StringIO(csv), parse_dates=["date"])
df.shape                        # (6, 5)
```

`parse_dates` turns text into real dates, so you can later ask for the month or the day of the week.

## First look

```python
df.head(2)                      # the first two rows
df.info()                       # columns, types, how many values are not missing
df.describe()                   # count, mean, min, max and quartiles of numbers and dates
```

Run these three on **every** new dataset before anything else.

## Selecting columns and rows

```python
df["qty"].sum()                 # 36
df[["item", "qty"]].shape       # (6, 2)

df.loc[2, "shop"]               # 'Uttara'
df.iloc[0, 3]                   # 10
```

- One pair of brackets gives a Series; a list of names gives a DataFrame.
- `loc` uses **labels**, `iloc` uses **positions**. A slice with `loc` includes its end; with `iloc` it doesn't.

## Filtering

The same masks as in NumPy:

```python
big = df[(df["qty"] >= 5) & (df["item"] == "rice")]
len(big)                        # 3
df[df["item"].isin(["oil", "lentils"])].shape   # (3, 5)
df.query("shop == 'Uttara' and price > 100").shape   # (2, 5)
```

## New columns and sorting

```python
df["total"] = df["qty"] * df["price"]
df["total"].tolist()            # [700, 720, 432, 560, 925, 390]
df.sort_values("total", ascending=False)["item"].iloc[0]   # 'oil'
```

To change values in some rows, use one `loc` with both the condition and the column:

```python
df.loc[df["item"] == "oil", "price"] = 190
df.loc[df["item"] == "oil", "price"].tolist()   # [190, 190]
```

Don't chain two pairs of brackets, as in `df[df["item"] == "oil"]["price"] = 190`. That changes a temporary copy and leaves `df` as it was.

`total` was worked out before the price changed, and it doesn't update by itself. Calculate it again if you need it.

## Practice

1. Select the rows for the Mirpur shop with a quantity below 9.
2. Add a column `weekday` with `df["date"].dt.day_name()`. What day was 3 January 2026?
3. Which single line gives the average quantity of rice sold per row?

*Answers: (1) two rows: oil 4 and rice 8. (2) Saturday. (3) `df.loc[df["item"] == "rice", "qty"].mean()`, which is 8.0.*

@lesson Cleaning missing and messy data | 30
# Cleaning missing and messy data

Analysts often spend more time cleaning than analysing. Here is a small survey file with the usual problems:

```python
import io
import pandas as pd

csv = """name,district,age,income
Asha,Dhaka,34,42000
Babu, dhaka ,29,38000
Chitra,Khulna,,51000
Babu, dhaka ,29,38000
Dipu,KHULNA,41,"47,500"
Esha,Sylhet,230,39000
Farid,Sylhet,37,unknown
"""
df = pd.read_csv(io.StringIO(csv))
df.shape                        # (7, 4)
```

## 1. Find the problems

```python
df.isna().sum().tolist()        # [0, 0, 1, 0]
df.duplicated().sum()           # 1
df["district"].nunique()        # 5
df["income"].tolist()           # ['42000', '38000', '51000', '38000', '47,500', '39000', 'unknown']
```

One age is missing, one row is repeated, three districts look like five, and income was read as text because of "47,500" and "unknown".

## 2. Fix the text

```python
df["district"] = df["district"].str.strip().str.title()
df["district"].unique().tolist()   # ['Dhaka', 'Khulna', 'Sylhet']
```

## 3. Fix the types

```python
df["income"] = pd.to_numeric(df["income"].str.replace(",", ""), errors="coerce")
df["income"].isna().sum()       # 1
```

`errors="coerce"` turns anything that isn't a number into a missing value. Count the missing values afterwards, so you know how many you created.

## 4. Remove duplicates

```python
df = df.drop_duplicates()
len(df)                         # 6
```

Think before you drop. Two identical rows may be two real sales of the same item. Here the person's name shows that it is a repeat.

## 5. Handle impossible values

Nobody is 230 years old. It may have been 23 or 30, but we can't know, so we mark it as missing instead of guessing:

```python
df["age"] = df["age"].mask(~df["age"].between(0, 120))
df["age"].tolist()              # [34.0, 29.0, nan, 41.0, nan, 37.0]
```

## 6. Decide about missing values

| Choice | Code | When |
|---|---|---|
| Leave them | nothing | pandas skips them in `mean`, `sum` and so on |
| Drop the rows | `df.dropna(subset=["income"])` | few are missing, and at random |
| Fill them | `df["age"].fillna(df["age"].median())` | a model needs complete data |

```python
df["age_missing"] = df["age"].isna()
df["age"] = df["age"].fillna(df["age"].median())
df["age"].tolist()              # [34.0, 29.0, 35.5, 41.0, 35.5, 37.0]
df["income"].mean()             # 43500.0
```

Keeping a column such as `age_missing` records which values are filled in and not real.

**Ask why data is missing.** If people with high incomes refuse to answer, the average of the rest is too low, and no fill method will fix that.

## Keep a record

- Never edit the raw file. Load it, clean it in code, and save the result under a new name.
- Write down each decision: "1 age over 120 set to missing".
- Check at the end: `assert df["age"].between(0, 120).all()`.

## Practice

1. Why is filling missing ages with 0 a bad idea?
2. A date column contains "2026-02-30". What does `pd.to_datetime(..., errors="coerce")` do with it?
3. Put the steps above in a function `clean(df)` that returns a new DataFrame, and run it on the raw data.

*Answer to 2: there is no 30 February, so it becomes `NaT`, the missing value for dates.*

@lesson Group, merge and pivot | 30
# Group, merge and pivot

Most questions about data sound like "what is the total **for each** ...?" or "combine this table **with** that one".

```python
import pandas as pd

sales = pd.DataFrame({
    "shop_id": [1, 1, 2, 2, 3, 1],
    "month":   ["Jan", "Feb", "Jan", "Feb", "Jan", "Jan"],
    "amount":  [500, 700, 300, 450, 900, 200],
})
shops = pd.DataFrame({
    "shop_id": [1, 2, 4],
    "district": ["Dhaka", "Khulna", "Rajshahi"],
})
```

## groupby: split, apply, combine

pandas **splits** the rows into groups, **applies** a calculation to each and **combines** the results.

```python
sales.groupby("shop_id")["amount"].sum().to_dict()    # {1: 1400, 2: 750, 3: 900}
```

Several statistics at once, with names you choose:

```python
summary = sales.groupby("shop_id").agg(
    total=("amount", "sum"),
    average=("amount", "mean"),
    rows=("amount", "size"),
)
summary.loc[2].tolist()         # [750.0, 375.0, 2.0]
```

`size` counts rows; `count` counts values that aren't missing.

`transform` keeps the original rows, which is useful for shares:

```python
sales["share"] = sales["amount"] / sales.groupby("shop_id")["amount"].transform("sum")
sales["share"].round(2).tolist()   # [0.36, 0.5, 0.4, 0.6, 1.0, 0.14]
```

## merge: joining tables

```python
inner = sales.merge(shops, on="shop_id", how="inner")
left = sales.merge(shops, on="shop_id", how="left")
len(inner), len(left)           # (5, 6)
left["district"].isna().sum()   # 1
```

| `how` | Keeps |
|---|---|
| `inner` | only shops found in **both** tables |
| `left` | every row of the left table, with missing values where there is no match |
| `outer` | everything from both |

Shop 3 has sales but isn't in `shops`. An inner join silently loses its 900 taka. Use a left join and check for missing values.

If a key is repeated in the table you're joining to, rows multiply and totals grow. Protect yourself:

```python
ok = sales.merge(shops, on="shop_id", how="left", validate="many_to_one")
len(ok) == len(sales)           # True
```

pandas raises an error if `shop_id` isn't unique in `shops`.

## pivot_table: a two-way summary

```python
table = sales.pivot_table(index="shop_id", columns="month", values="amount", aggfunc="sum", fill_value=0)
table["Jan"].tolist()           # [700, 300, 900]
table["Feb"].tolist()           # [700, 450, 0]
```

Rows are shops, columns are months. The opposite is `melt`, which turns a wide table into a long one. Long tables, with one row per observation, are easier to group and plot.

## Practice

1. Find the total for each month.
2. Which shops are in `shops` but have no sales? (Hint: `how="outer", indicator=True` adds a `_merge` column.)
3. Someone reports total sales of 2,150 by district, but the true total is 3,050. What went wrong?

*Answers: (1) Jan 1,900 and Feb 1,150. (2) Shop 4. (3) An inner join dropped shop 3, which sold 900.*

@module Module 3 · Visualisation
@lesson Matplotlib basics | 25
# Matplotlib basics

**Matplotlib** is Python's main plotting library. A **figure** is the whole picture, and it contains one or more **axes**: the actual plots.

## A first line chart

```python
import matplotlib.pyplot as plt

months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
units = [210, 190, 240, 310, 380, 420]        # electricity used, in kWh (example data)

fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(months, units, marker="o")
ax.set_title("Electricity use doubled from January to June")
ax.set_ylabel("Units used (kWh)")
ax.set_ylim(0)
fig.tight_layout()
fig.savefig("electricity.png", dpi=150)
plt.show()
```

Always use this pattern: `fig, ax = plt.subplots()`, then call methods on `ax`. You'll also see `plt.plot(...)` and `plt.title(...)` in tutorials. They act on "the current plot", which gets confusing as soon as you have two.

Call `savefig` **before** `show`, or you may save an empty picture.

## Other charts

```python
fig, axes = plt.subplots(1, 3, figsize=(12, 3.5))

axes[0].bar(["Bus", "Rickshaw", "Walk"], [18, 12, 10])
axes[0].set_title("How students travel")

axes[1].hist([48, 52, 55, 58, 60, 61, 63, 64, 66, 70, 71, 75, 82], bins=[40, 50, 60, 70, 80, 90], edgecolor="white")
axes[1].set_title("Marks of 13 students")

axes[2].scatter([1, 2, 3, 4, 5], [45, 50, 62, 66, 78])
axes[2].set_title("Study hours and marks")
axes[2].set_xlabel("Hours per day")

fig.tight_layout()
```

`subplots(1, 3)` returns three axes in one row.

## Two lines and a legend

```python
fig, ax = plt.subplots()
ax.plot(months, units, label="2026")
ax.plot(months, [200, 195, 230, 290, 350, 400], label="2025", linestyle="--")
ax.legend()
```

A different line style as well as a different colour helps people who can't tell the colours apart, and it survives black-and-white printing.

## Plotting straight from pandas

```python
import pandas as pd

df = pd.DataFrame({"month": months, "units": units})
ax = df.plot.bar(x="month", y="units", legend=False, rot=0)
ax.set_ylabel("Units used (kWh)")
```

pandas uses Matplotlib underneath and returns an `ax` you can keep editing.

## Bangla text

Matplotlib's default font has no Bangla letters, so you may see empty boxes. Choose a font that has them, such as Noto Sans Bengali, once it is installed: `plt.rcParams["font.family"] = "Noto Sans Bengali"`. Check the result carefully, because joined letters may not be drawn correctly.

## Practice

1. Plot seven days of temperatures of your choice, with a title, a unit and a saved PNG.
2. Change the histogram to use `bins=3`. How does the shape change?
3. Make a figure with two axes, one above the other: `plt.subplots(2, 1)`.

@lesson Choosing the right chart | 20
# Choosing the right chart

Start from the question, not from the chart type.

| Question | Chart |
|---|---|
| How do groups compare? | Bar chart, sorted |
| How did it change over time? | Line chart |
| How are values spread out? | Histogram or box plot |
| Do two numbers move together? | Scatter plot |
| What share does each part have? | Bar chart, or a pie with a few parts |
| How do two categories interact? | Heatmap or grouped bars |

## Sort your bars

```python
import matplotlib.pyplot as plt
import pandas as pd

visits = pd.Series({"Library": 120, "Canteen": 310, "Lab": 95, "Field": 205})   # example data
s = visits.sort_values()
s.index.tolist()                # ['Lab', 'Library', 'Field', 'Canteen']

fig, ax = plt.subplots(figsize=(6, 3))
ax.barh(s.index, s.values, color="#2a6f97")
ax.set_xlabel("Visits per day")
ax.set_title("The canteen gets three times as many visits as the lab")
fig.tight_layout()
```

Horizontal bars leave room for long names. Keep alphabetical order only when people need to look up a name.

## Box plots compare spreads

```python
fig, ax = plt.subplots()
ax.boxplot([[50, 55, 58, 60, 62, 65, 70], [30, 45, 58, 60, 63, 80, 95]])
ax.set_xticklabels(["Section A", "Section B"])
ax.set_ylabel("Marks")
```

The line in the box is the median, the box covers the middle half, and the whiskers reach out to the furthest points that aren't treated as outliers. Both sections have a median of 60, but Section B is far more spread out. Two bars of the averages would hide that.

## When dots pile up

With thousands of points a scatter plot becomes a blob. Use small, transparent dots, `ax.scatter(x, y, s=5, alpha=0.2)`, or `ax.hexbin(x, y, gridsize=30)`, which colours areas by the number of points.

## Remove what doesn't help

- No 3D, shadows or background pictures.
- Use one strong colour for the thing that matters and grey for the rest.
- Write labels next to lines when you can, instead of a legend far away.
- Avoid red against green: some people can't tell them apart.
- Don't use two different y-axes on one plot. By stretching either one you can make any two lines appear to match.

## Check it

Show the chart to someone for five seconds, then ask what it says. If they describe the axes instead of the message, the chart needs a better title or fewer things in it.

## Practice

1. Choose a chart: (a) ages of 500 patients, (b) monthly rainfall over ten years, (c) price against size for 80 flats, (d) votes for five candidates.
2. Improve this title: "Bar chart of sales by region".
3. Redraw the `visits` chart with the canteen in a strong colour and the others in grey. (Pass a list of colours.)

*Answers to 1: (a) histogram, (b) line, (c) scatter, (d) sorted bars.*

@lesson A full exploratory analysis | 40
# A full exploratory analysis

**Exploratory data analysis (EDA)** means getting to know a dataset before you model it or draw conclusions. Here is a complete one. The data is **simulated**, so everyone gets the same numbers and we know the truth behind them.

## The question

A coaching centre has 300 students. Does attendance go together with marks, and is it the same in both shifts?

```python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

rng = np.random.default_rng(7)
n = 300
df = pd.DataFrame({
    "shift": rng.choice(["Morning", "Evening"], n),
    "attendance": rng.integers(40, 101, n),
})
df["marks"] = (20 + 0.6 * df["attendance"] + rng.normal(0, 8, n)).round().clip(0, 100)
df.loc[rng.choice(n, 12, replace=False), "marks"] = np.nan    # 12 students missed the exam
```

## Step 1: shape and quality

```python
df.shape                        # (300, 3)
df.isna().sum().to_dict()       # {'shift': 0, 'attendance': 0, 'marks': 12}
df.duplicated().sum()
df["attendance"].between(0, 100).all()   # True
```

Twelve students have no mark. Did they have low attendance? If so, dropping them hides exactly the students we care about, so check:

```python
df.groupby(df["marks"].isna())["attendance"].mean().round(1)
```

Repeated rows here are different students who happen to have the same values, so we keep them.

## Step 2: one variable at a time

```python
df["marks"].describe().round(1)
df["shift"].value_counts()

fig, ax = plt.subplots()
ax.hist(df["marks"].dropna(), bins=15, edgecolor="white")
ax.set_xlabel("Marks"); ax.set_ylabel("Students")
```

Look for the centre, the spread, gaps, several peaks and impossible values.

## Step 3: two variables together

```python
r = df["attendance"].corr(df["marks"])
r > 0.7                         # True

fig, ax = plt.subplots()
ax.scatter(df["attendance"], df["marks"], s=12, alpha=0.5)
ax.set_xlabel("Attendance (%)"); ax.set_ylabel("Marks")
```

**Correlation** runs from −1 to 1. Always look at the scatter plot too: very different patterns can have the same correlation.

## Step 4: compare groups

```python
df["band"] = pd.cut(df["attendance"], [0, 60, 80, 100], labels=["low", "middle", "high"])
by_band = df.groupby("band", observed=True)["marks"].agg(["mean", "std", "count"]).round(1)
by_band["mean"].is_monotonic_increasing   # True

df.groupby("shift")["marks"].mean().round(1)
```

Marks rise with each attendance band. The two shifts differ only a little, and we know that this is chance, because the simulation never used the shift. With real data you wouldn't know, so don't build a story on a small difference.

## Step 5: write it down

> Among 288 students with a mark, those with higher attendance scored higher: about 6 marks more for every 10 percentage points of attendance. We found no clear difference between shifts. Twelve students missed the exam and aren't included. This doesn't show that attendance *causes* higher marks: motivated students may both attend more and study more at home.

```python
known = df.dropna(subset=["marks"])
slope = np.polyfit(known["attendance"], known["marks"], 1)[0]
len(known), round(slope * 10)   # (288, 6)
```

Every number in the summary comes from code, so anyone can check it.

## Practice

1. Change the seed from 7 to 8 and run everything again. Which conclusions stay the same?
2. Add a column `study_hours` that also affects marks, and look at the correlations between all the numeric columns with `df.corr(numeric_only=True)`.
3. Do the same five steps on a real dataset from Kaggle or Our World in Data, and write a summary of no more than 100 words.

## What's next

Do the **Analyse exam scores with pandas** project in the Project Lab, then continue with **SQL & Databases** and **Machine Learning: Regression & Classification**.
