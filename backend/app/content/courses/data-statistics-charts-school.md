@module Module 1 · Collecting data
@lesson What counts as data? | 15
# What counts as data?

**Data** is recorded information. "It was hot last week" is an opinion. "The temperature at noon was 34, 35, 33, 36 and 34 °C" is data: someone measured it and wrote it down, so anyone can check it.

## Two main kinds

| Kind | Meaning | Examples |
|---|---|---|
| **Categorical** | names or groups | blood group, district, favourite sport |
| **Numerical** | numbers you can calculate with | height, marks, number of siblings |

Numerical data comes in two types:

- **Discrete**: counted, in whole steps. Number of students in a class: 41 or 42, never 41.5.
- **Continuous**: measured, any value in a range. Height: 152.4 cm.

Be careful: some numbers are really labels. Your roll number is 17, but adding two roll numbers means nothing. A phone number is categorical too. Ask yourself: *does an average of these make sense?* If not, treat them as categories.

## Rows and columns

Data is usually stored in a table. Each **row** is one thing (one student). Each **column** is one fact about it, called a **variable**.

| Student | Class | Height (cm) | Travels by |
|---|---|---|---|
| A | 8 | 148 | rickshaw |
| B | 8 | 155 | walking |
| C | 9 | 160 | bus |

This table has 3 rows and 4 variables. *Travels by* is categorical, and *Height* is numerical and continuous.

## Where data comes from

- **Observation**: counting the vehicles that pass your school gate.
- **Measurement**: a thermometer, a scale, a stopwatch.
- **Asking people**: a survey.
- **Existing sources**: the Bangladesh Bureau of Statistics (BBS), the weather office, or Our World in Data.

Always write down **who** collected the data, **when**, and **in what units**. A height of "5" means nothing without a unit.

## Data about people

Names, phone numbers, health and marks are personal. Collect only what you need, ask permission, and don't share what could embarrass someone. In this course we use letters (A, B, C) instead of real names.

## Practice

1. Sort these into categorical, discrete or continuous: shoe brand, number of books in your bag, time to run 100 m, jersey number, rainfall in mm.
2. Choose a topic at home (for example, electricity use). Write a table heading with four variables and the unit of each.
3. Why is "most people like cricket" not data? What would you collect to check it?

@lesson Surveys and samples | 20
# Surveys and samples

You want to know how long students in your school sleep. Asking all 1,200 of them would take weeks. Instead, you ask some of them and use their answers to estimate the rest.

- The **population** is everyone you want to know about: all 1,200 students.
- The **sample** is the group you actually ask: perhaps 60 students.

## A good sample looks like the population

If you ask only your friends, you learn about your friends. If you ask only people in the library, you miss those on the football field. A sample that leans one way is called **biased**.

| Way of choosing | Problem |
|---|---|
| Ask people sitting near me | Same class, similar habits |
| Post a question on Facebook | Only people who use Facebook and care will answer |
| Ask at 7 a.m. at the gate | Misses students who arrive late, and they may sleep differently |
| **Pick names at random from the full list** | Everyone has an equal chance: the fairest choice |

## Random sampling by hand

Write every roll number on a slip of paper, mix them in a box and draw 60. That is a **simple random sample**.

If the school has different classes, you can draw some from each class, in proportion to its size. If Class 8 has 240 of the 1,200 students (20%), then 20% of a sample of 60 is 12 students from Class 8.

## How big should a sample be?

Bigger samples give steadier estimates, but **size doesn't fix bias**. Ten thousand answers from one group still tell you only about that group.

## Writing fair questions

- **Don't lead.** "Don't you agree that homework is too much?" pushes people to say yes. Better: "How many minutes did you spend on homework yesterday?"
- **Ask one thing at a time.** "Do you like maths and science?" can't be answered by someone who likes only one.
- **Be exact.** "Do you sleep a lot?" means different things to different people. "What time did you go to bed last night?" doesn't.
- **Give choices that don't overlap.** "0–2 hours, 2–4 hours" leaves someone with exactly 2 hours stuck. Use "less than 2 hours", "2 hours to less than 4 hours", "4 hours or more".

Test your questions on two or three people first. You will nearly always find one that confuses them.

## Practice

1. A shop asks its customers, "How much do you enjoy our excellent service?" Rewrite the question fairly.
2. Your school has 500 students: 300 in the morning shift and 200 in the day shift. You want a sample of 50. How many should come from each shift?
3. Write a four-question survey about how students travel to school. Try it on two people and improve one question.

*Answer to 2: 30 from the morning shift and 20 from the day shift.*

@lesson Tables and spreadsheets | 20
# Tables and spreadsheets

A **spreadsheet** is a table that can calculate. Google Sheets works free in a browser or on a phone; LibreOffice Calc and Excel work the same way.

## Cells have addresses

Columns have letters and rows have numbers, so the cell in column B, row 2 is **B2**. Type this in, starting at A1:

| | A | B | C |
|---|---|---|---|
| **1** | Day | Cups sold | Price (taka) |
| **2** | Sat | 40 | 10 |
| **3** | Sun | 55 | 10 |
| **4** | Mon | 35 | 10 |
| **5** | Tue | 50 | 10 |

## Formulas start with =

In D1 write `Income`. In D2 type:

```
=B2*C2
```

You get 400. Now copy D2 down to D5. The spreadsheet changes the row for you: D3 becomes `=B3*C3`, which is 550. Change B2 to 45 and D2 updates by itself.

## Useful functions

| Formula | Meaning | Result here |
|---|---|---|
| `=SUM(B2:B5)` | total | 180 |
| `=AVERAGE(B2:B5)` | mean | 45 |
| `=MAX(B2:B5)` | largest | 55 |
| `=MIN(B2:B5)` | smallest | 35 |
| `=COUNTIF(B2:B5,">=50")` | how many are 50 or more | 2 |

`B2:B5` is a **range**: every cell from B2 to B5.

## Tidy data rules

1. One row for each thing, one column for each variable.
2. One heading row, with units in the heading: `Weight (kg)`.
3. Only one value in a cell. Write 45, not "45 kg (after lunch)".
4. Spell categories the same way every time. To a computer, "Dhaka", "dhaka" and "Dhaka " are three different places.
5. Leave a cell empty when you don't know the value. **Don't type 0**: zero cups sold and "nobody counted" are different facts.

## Sorting and filtering

**Sort** puts rows in order, for example by cups sold. Select the *whole table* first: sorting only one column mixes up which value belongs to which day. **Filter** hides the rows you don't want to see without deleting them.

## Practice

1. Make the tea-stall table above and check that total income is 1,800 taka.
2. Add a row for Wednesday with 60 cups. Which formulas must you change to include it?
3. Find three mistakes in this row of a class survey: `Name: Rina, Age: 14 years, Height: 0, Travel: buss`.

*For question 3: the unit is typed inside the cell, 0 is used for an unknown height, and a category is misspelt.*

@module Module 2 · Summarising
@lesson Mean, median and mode | 20
# Mean, median and mode

A list of 50 marks is hard to think about. An **average** squeezes it into one typical value. There are three common averages, and they don't always agree.

## The three averages

Seven students scored: **6, 7, 7, 8, 5, 9, 7**.

- **Mean**: add everything and divide by how many there are. 6 + 7 + 7 + 8 + 5 + 9 + 7 = 49, and 49 ÷ 7 = **7**.
- **Median**: put the values in order and take the middle one. 5, 6, 7, **7**, 7, 8, 9 gives **7**.
- **Mode**: the value that appears most often. 7 appears three times, so the mode is **7**.

With an even number of values there are two in the middle. The median is halfway between them: for 4, 6, 9, 11 it is (6 + 9) ÷ 2 = **7.5**.

## When they disagree

Five people work in a small shop. Their monthly pay in taka:

> 12,000 · 13,000 · 14,000 · 15,000 · 96,000

- Mean = 150,000 ÷ 5 = **30,000**
- Median = **14,000**

Nobody earns close to 30,000. One very large value, the owner's, pulled the mean up. A value far away from the rest is called an **outlier**. The median hardly notices outliers, so it describes a typical worker better.

| Use | When |
|---|---|
| **Mean** | values are fairly even, with no extreme outliers |
| **Median** | there are outliers: income, house prices |
| **Mode** | categories, such as the most common shoe size to stock |

You can't take the mean of favourite colours, but you can find the mode.

## Mean from a frequency table

A class of 20 students counted their siblings:

| Siblings | Students | Siblings × students |
|---|---|---|
| 0 | 3 | 0 |
| 1 | 8 | 8 |
| 2 | 6 | 12 |
| 3 | 2 | 6 |
| 4 | 1 | 4 |
| **Total** | **20** | **30** |

Mean = 30 ÷ 20 = **1.5** siblings. No one has one and a half siblings; the mean describes the group, not a person.

A common mistake is to divide 30 by 5 because the table has 5 rows. Divide by the number of **students**.

## Practice

1. Find the mean, median and mode of 3, 8, 5, 3, 11.
2. A cricketer scores 20, 35, 0, 45 and 150 in five innings. Compare the mean and median. Which is fairer to report?
3. Four numbers have a mean of 10. Three of them are 8, 9 and 12. What is the fourth?

*Answers: (1) mean 6, median 5, mode 3. (2) Mean 50, median 35. (3) 11.*

@lesson Range and spread | 20
# Range and spread

Two bowlers both concede a mean of 6 runs an over. Are they equally reliable?

- Bowler A: 5, 6, 6, 7, 6
- Bowler B: 0, 14, 2, 12, 2

Both total 30 runs in 5 overs. But A is steady and B is unpredictable. An average alone hides that. We also need a measure of **spread**.

## Range

> range = largest − smallest

- A: 7 − 5 = **2**
- B: 14 − 0 = **14**

The range is easy, but it uses only two values, so a single outlier can change it completely.

## Quartiles and the interquartile range

**Quartiles** cut ordered data into four equal parts. The **interquartile range (IQR)** is the width of the middle half, so outliers don't affect it.

Daily minutes of reading for 11 students, in order:

> 5, 10, 10, 15, 20, **20**, 25, 30, 30, 40, 120

1. The median is the 6th value: **20**.
2. The lower half is 5, 10, 10, 15, 20. Its middle is **10**: the lower quartile, Q1.
3. The upper half is 25, 30, 30, 40, 120. Its middle is **30**: the upper quartile, Q3.
4. IQR = 30 − 10 = **20**.

The range is 120 − 5 = 115, mostly because of one keen reader. The IQR of 20 describes the others much better.

(Books and computer programs use slightly different rules for quartiles, so a spreadsheet may give a slightly different answer.)

## Mean distance from the mean

Another idea: how far is a value from the mean, on average? For Bowler B the mean is 6:

| Runs | Distance from 6 |
|---|---|
| 0 | 6 |
| 14 | 8 |
| 2 | 4 |
| 12 | 6 |
| 2 | 4 |

The total distance is 28, so the mean distance is 28 ÷ 5 = **5.6** runs. For Bowler A the distances are 1, 0, 0, 1, 0, and the mean distance is only **0.4**. Later you will meet the **standard deviation**, which is built on the same idea.

## Say both numbers

Whenever you report an average, add a measure of spread. "The bus takes 30 minutes" is much less useful than "The bus usually takes 30 minutes, but it ranges from 20 to 70".

## Practice

1. Find the range of 34, 36, 33, 38, 35 °C.
2. Two classes have a mean of 60 marks. Class X has a range of 10 and class Y a range of 70. What does that tell a teacher?
3. Find the median, Q1, Q3 and IQR of 2, 4, 4, 5, 7, 9, 10.

*Answers: (1) 5 °C. (3) Median 5, Q1 4, Q3 9, IQR 5.*

@lesson Probability basics | 20
# Probability basics

**Probability** measures how likely something is, from **0** (impossible) to **1** (certain). You can write it as a fraction, a decimal or a percentage: ½ = 0.5 = 50%.

## Equally likely outcomes

> P(event) = number of outcomes you want ÷ number of all possible outcomes

For a fair six-sided die:

- P(rolling a 4) = 1/6
- P(even number) = 3/6 = 1/2, because 2, 4 and 6 are even
- P(more than 4) = 2/6 = 1/3, because 5 and 6 count

This works only when all outcomes are **equally likely**. "It will rain or it won't, so the chance is 50%" is wrong, because those two outcomes aren't equally likely.

## The chance of something *not* happening

> P(not A) = 1 − P(A)

If the chance of rain is 0.3, the chance of no rain is 0.7.

## Two events together

Toss two coins. The possible results are HH, HT, TH and TT.

- P(two heads) = 1/4
- P(exactly one head) = 2/4 = 1/2
- P(at least one head) = 3/4

The coins don't affect each other: they are **independent**. For independent events you can multiply: P(two heads) = 1/2 × 1/2 = 1/4.

## Dice and coins have no memory

After five heads in a row, many people feel that tails is "due". It isn't. A fair coin is still 1/2 on the next toss.

## Experiments: relative frequency

Sometimes you can't work out a probability by thinking. What is the chance that a dropped bottle cap lands face up? Drop it many times:

| Drops | Face up | Relative frequency |
|---|---|---|
| 10 | 7 | 0.70 |
| 50 | 29 | 0.58 |
| 200 | 122 | 0.61 |

These are example results; yours will differ. With few drops the number jumps around. With many it settles down near the true probability. This is called the **law of large numbers**, and it is also why big samples are steadier than small ones.

## Practice

1. A bag has 5 red, 3 blue and 2 green marbles. Find P(red), P(green) and P(not blue).
2. Roll a die 30 times and record the results. How close is each number to 5 times?
3. A weather app says there is an 80% chance of rain, and it stays dry. Was the app wrong? Explain.

*Answers to 1: 5/10 = 0.5, 2/10 = 0.2 and 7/10 = 0.7.*

@module Module 3 · Charts
@lesson Bar, line and pie charts | 20
# Bar, line and pie charts

A chart lets people see a pattern in seconds. The skill is choosing the chart that fits your question.

## Bar chart: compare groups

Use a bar for each **category**. The height shows the value.

```
How Class 8 travels to school (40 students)

Walking    ████████████████  16
Rickshaw   ████████████      12
Bus        ████████           8
Bicycle    ████               4
```

- Start the value axis at **0**.
- Leave gaps between bars, because the categories are separate.
- Sort the bars from largest to smallest unless there is a natural order.

A **histogram** looks similar, but it shows how numerical data is spread, in ranges such as 140–149 cm and 150–159 cm. Its bars touch because the ranges follow on from each other.

## Line chart: change over time

Put time on the horizontal axis and join the points. Your eye follows the line and sees the trend: rising, falling, or going up and down with the seasons. Don't use a line to join categories: a line from "bus" to "bicycle" has no meaning.

## Pie chart: parts of one whole

A pie chart shows how a total is divided. The full circle is 360°, so:

> angle = part ÷ total × 360°

| Travel | Students | Angle |
|---|---|---|
| Walking | 16 | 144° |
| Rickshaw | 12 | 108° |
| Bus | 8 | 72° |
| Bicycle | 4 | 36° |
| **Total** | **40** | **360°** |

Use a pie only when the parts add up to 100% and there are few of them, five at most. People judge lengths better than angles, so a bar chart is often clearer.

## Scatter plot: two numbers for each thing

To see whether study time and marks go together, draw one dot per student: hours across, marks up. Dots rising to the right suggest that the two increase together. That still doesn't prove that one **causes** the other.

## Every chart needs

1. A title that says what is shown.
2. Labels on both axes, **with units**.
3. The source and date of the data.

## Practice

1. Which chart fits: (a) rainfall for each month of a year, (b) favourite fruit of 30 students, (c) height and shoe size of 25 students?
2. A family spends ৳20,000: ৳10,000 on food, ৳5,000 on rent and ৳5,000 on everything else. Find the angles for a pie chart.
3. Draw the travel data above as a bar chart in a spreadsheet.

*Answers: (1) line, bar, scatter. (2) 180°, 90° and 90°.*

@lesson Misleading charts | 20
# Misleading charts

A chart can use correct numbers and still give a wrong impression. Sometimes it is a mistake, sometimes a trick. Learn the signs so that you aren't fooled, and so that you don't fool others.

## Trick 1: the axis that doesn't start at zero

A company sold 98 phones last month and 102 this month. If the bars start at 96, the bars are 2 and 6 units tall, so this month looks **three times** as big. The real increase is about 4%.

```
Axis starts at 96             Axis starts at 0
Last month  ██                Last month  ████████████████████
This month  ██████            This month  █████████████████████
```

For **bar charts**, always start at 0, because we compare the lengths. A **line chart** may start elsewhere when small changes matter (body temperature, for example), but the axis must be clearly labelled.

## Trick 2: choosing the dates

"Prices have fallen for three months!" may be true, but over five years they may have doubled. Ask to see a longer period.

## Trick 3: pictures that grow in two directions

To show that one school has twice as many students, someone draws a student twice as tall **and** twice as wide. The picture covers four times the area, so the difference looks far too big.

## Trick 4: missing totals

"Accidents on Road A: 20. Road B: 10. Road A is more dangerous!" But if 10,000 cars use Road A daily and only 1,000 use Road B, then per 1,000 cars Road A has 2 accidents and Road B has 10. Road B is five times riskier. Compare **rates**, not just counts.

## Trick 5: percentages without numbers

"Sales grew by 100%!" might mean from 1 to 2. Ask, "100% of what?"

Also watch the difference between per cent and **percentage points**. If the pass rate rises from 40% to 50%, that is 10 percentage points, but an increase of 25% (because 10 is a quarter of 40).

## Trick 6: 3D pies

Tilting a pie makes the front slices look larger than the back ones. Avoid 3D charts.

## Five questions to ask any chart

1. Where does each axis start, and are the steps equal?
2. What period or group is shown, and what is left out?
3. Is it a count or a rate?
4. Who made it, and what do they want me to believe?
5. Where did the data come from?

## Practice

1. Find a chart in a newspaper or online and answer the five questions.
2. Draw the phone sales (98 and 102) twice: once starting at 96 and once at 0. Show them to a friend and ask what each says.
3. A test pass rate goes from 20% to 30%. Describe the change in percentage points and as a percentage increase.

*Answer to 3: 10 percentage points, a 50% increase.*

@lesson Telling a story with data | 25
# Telling a story with data

Numbers don't speak for themselves. Your job is to take people from a question to an answer, honestly, in a way they remember.

## The five steps

1. **Ask** a clear question.
2. **Collect** the data fairly.
3. **Summarise** it with an average and a spread.
4. **Show** it with the right chart.
5. **Explain** what it means and what you *don't* know.

## A worked example

**Question:** do students who eat breakfast feel less tired in the first class?

**Data:** 30 students, drawn at random from Class 9, rated their tiredness from 1 (fresh) to 10 (exhausted). These numbers are made up for this lesson.

| Group | Students | Mean tiredness | Range |
|---|---|---|---|
| Ate breakfast | 20 | 4.1 | 1 to 8 |
| No breakfast | 10 | 6.3 | 3 to 9 |

**Chart:** two bars, starting at 0, with the title *"Students who skipped breakfast felt more tired"*. A title that states the finding helps more than "Tiredness chart".

**Explanation:** "In our sample, students who skipped breakfast rated themselves about 2 points more tired. The groups overlap: some students who ate breakfast were very tired too."

## Be honest about limits

- **Cause.** Perhaps students who wake up late skip breakfast *and* are tired because they slept badly. Breakfast may not be the reason. When something else affects both, it is called a **confounding variable**.
- **Sample.** Ten students is a small group, from one class in one school.
- **Measurement.** Tiredness was a personal rating, not a measurement.

Saying this doesn't make your work weaker. It makes people trust it.

## Say it simply

| Instead of | Write |
|---|---|
| "The mean value of the variable increased" | "Students slept 40 minutes longer" |
| Ten numbers in one sentence | The one number that matters, with the rest in a table |
| "This proves that…" | "This suggests that…" |

## Mini project

Investigate something at your school or at home. Some ideas: how many hours people sleep, how much water a tap wastes in a minute, or how long the traffic light near your school stays red.

Make one page with:

1. your question,
2. how you collected the data, and how much,
3. a table with a mean or median and the range,
4. one good chart,
5. two sentences on what you found and one on what you can't be sure about.

## Practice

1. Write a better title for a line chart called "Rainfall" that shows most rain falling from June to September.
2. Ice cream sales and drowning accidents both rise in the same months. Does ice cream cause drowning? What is the confounding variable?
3. Finish the mini project and ask someone to tell you its main message after 10 seconds. If they can't, make it simpler.

## What's next

Continue with **Data Science with NumPy, Pandas & Matplotlib** to do all of this with Python, or start with **Coding with Scratch & Python** if you haven't programmed before.
