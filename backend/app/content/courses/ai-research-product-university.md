@module Module 1 · Research skills
@lesson Reading a paper in three passes | 30
# Reading a paper in three passes

New ideas in AI appear first in research papers. They look hard because they are written for experts, not because you are slow. Nobody reads them from the first line to the last. This course is about doing research yourself, and about turning a result into something people use.

## Where to find papers

- **arXiv**: free papers, often before other researchers have reviewed them. A **preprint** isn't yet checked.
- **Google Scholar** and **Semantic Scholar**: search, and see who cites a paper.
- **ACL Anthology**: free papers about language, including Bangla.
- **Conferences** such as NeurIPS, ICML and ACL review papers before they accept them. Reviewed papers can be wrong too.

Start with a **survey** of your topic. It explains the field and lists the important papers.

## The three passes

The method comes from S. Keshav's short article "How to Read a Paper".

**Pass 1: 5 to 10 minutes.** Read the title, the abstract, the introduction, the headings and the conclusion. Then answer the five Cs:

| Question | You ask |
|---|---|
| Category | What kind of paper is it: a new method, a dataset, a comparison? |
| Context | Which earlier work does it build on? |
| Correctness | Do the assumptions look reasonable? |
| Contributions | What is new? |
| Clarity | Is it well written? |

Most papers end here. That is fine.

**Pass 2: up to an hour.** Look carefully at the figures and tables. Skip the proofs. Mark what you don't understand and which references to read. Afterwards you can explain the main idea to a friend.

**Pass 3: several hours.** Only for the few papers that you want to build on. Rebuild the work in your head: how would *you* have done it? Where your way differs, you find the clever ideas and the hidden assumptions.

## Read the results with care

Ask these questions for each table:

1. **Compared with what?** Is the older method recent, and was it tuned with the same effort?
2. **How big is the difference?** 91.2 and 91.0 may be the same.
3. **How many runs?** Is there a spread, or only one number?
4. **On which data?** One English dataset says little about Bangla.
5. **What did they leave out?** Look for failures and limits near the end.

Percentages can confuse:

```python
old, new = 0.90, 0.92
print(round((new - old) * 100, 1))                 # 2.0
print(round((new - old) / (1 - old) * 100))        # 20
```

"Two points more accuracy" and "20% fewer errors" describe the same result. Look for which one the authors chose.

## Take notes that you can use

For each paper, write in your own words:

```text
Title, year, link:
Problem:
Idea in two sentences:
Evidence (data, size, main number):
Weak points:
What I can use:
```

If you can't write the idea in two sentences, go back to pass 2. After ten papers, put the notes into a table. The empty places in that table show you what nobody has tried.

## Can an AI read it for you?

A chatbot can explain a formula or a word, and that helps. But its summary can miss the weak point or invent a number, and it sometimes invents whole papers. Open every source and check every number yourself before you use it.

## Practice

1. Choose a paper about Bangla language technology in the ACL Anthology. Do pass 1 with a timer.
2. A paper reports "50% fewer errors". The old accuracy was 98%. What is the new one?
3. Two papers get 88% and 90% on different datasets. Which method is better?

*Answers: 2. The errors fall from 2% to 1%, so 99%. 3. You can't tell. You need both methods on the same data.*

@lesson Reproducing a result | 35
# Reproducing a result

The best way to understand a paper is to build it again. You also find out whether it is true. Many published results are hard to repeat, usually because of missing details and not because of cheating.

## Three words

These are the definitions of the ACM, a large society for computing:

| Word | Team | Code and data |
|---|---|---|
| Repeatable | The same | The same |
| Reproducible | Another | The same |
| Replicable | Another | Their own |

The last is the strongest sign that an idea is right.

## Choose well

For your first time, take a paper with public data, a small model and public code. Choose **one number** from one table as your goal. "Reproduce the whole paper" never ends.

## A plan

1. **Write down the claim**: "Method A gets 84.1 F1 on dataset D, 2.3 more than method B."
2. **List every detail**: data version, split, cleaning, model size, learning rate, epochs, seeds, metric. Mark what the paper doesn't say.
3. **Build the simplest baseline first**, and see that its number matches. If the baseline is wrong, your data or metric is wrong.
4. **Test your code on a tiny set.** A network should reach almost 100% on 20 training examples. If it can't, there is a bug.
5. **Run the real thing** with several seeds.
6. **Compare and write down** the differences.

## Close enough?

Results move with the seed. So compare your spread with their number:

```python
import statistics as st

mine = [83.1, 84.6, 82.9, 83.8, 84.2]          # F1 for five seeds, invented
mean, spread = st.mean(mine), st.stdev(mine)
print(round(mean, 1), round(spread, 1))         # 83.7 0.7

def distance(paper):
    return abs(paper - mean) / spread

print(round(distance(84.1), 1), round(distance(89.0), 1))    # 0.5 7.3
```

84.1 lies half a standard deviation from your average, so it fits. 89.0 lies more than seven away: something is different.

## When it doesn't match

Go through these in order. The first ones are the most frequent:

- another split, or a cleaned version of the data
- another way to calculate the metric (F1 has several: macro, micro, weighted)
- different preparation: small letters, normalised Bangla, cut texts
- missing training details, such as a changing learning rate
- your bug
- their mistake

```python
from sklearn.metrics import f1_score

truth = [0] * 8 + [1] * 2
guess = [0] * 8 + [1, 0]
for kind in ("micro", "macro", "weighted"):
    print(kind, round(f1_score(truth, guess, average=kind), 2))
```

```text
micro 0.9
macro 0.8
weighted 0.89
```

The same predictions give three different numbers. If a paper says only "F1", ask which.

## Asking the authors

Write a short, polite email: who you are, what you tried, your number and one exact question. "Which split did you use for table 3?" often gets an answer. "Your paper doesn't work" doesn't. Stay fair in public as well: "I couldn't reproduce it with these settings" is a fact, and "it is fake" is an accusation.

## Is it real research?

Yes. A careful report that a result holds, or that it holds only under some conditions, helps everyone. Then change one thing: "Does it also work for Bangla?" That is often how a first own paper begins.

## Practice

1. Choose one number from a paper with public code. List all the details that you need, and mark the missing ones.
2. Your model gets 100% on 20 training examples but 50% on the test data with two balanced classes. Is there a bug?
3. Your F1 is 71 and the paper says 84. Your baseline also is 12 points too low. Where do you look?

*Answers: 2. Not necessarily in the training code: it can learn. 50% is guessing, so look at the test data: another preparation, mixed labels, or simply too little training data. 3. In what both share: the data, the split or the metric.*

@lesson Designing fair experiments | 40
# Designing fair experiments

You have an idea: "Adding spelling mistakes to the training texts makes a Bangla classifier better on Facebook comments." How do you find out whether it is true, and not whether you *want* it to be true?

## A question that can fail

Write a **hypothesis** that could turn out to be wrong:

> Training with added spelling mistakes raises macro-F1 on the test set of 1,000 real comments by at least 2 points, compared with the same model without them.

It names the change, the measure, the data and the comparison. "Our model understands Bangla better" can't be tested.

Write this down **before** you run the experiment, with your plan for the analysis. It protects you from choosing, afterwards, the one measure that happens to look good.

## Change one thing

If you add spelling mistakes, use a larger model and train longer, and the result improves, you know nothing. Keep all the rest equal, including the effort: if you tuned your method with 50 trials and the other with none, you compared effort.

With several parts, do an **ablation**: take away one part at a time and see what is lost.

| Version | Macro-F1 (invented) |
|---|---|
| Everything | 78.4 |
| Without spelling mistakes | 75.9 |
| Without emoji cleaning | 78.3 |
| Without both | 75.8 |

The spelling mistakes bring the improvement. The emoji cleaning does nothing, so leave it out.

## Luck or effect?

On 200 test comments, model A gets 160 right (80%) and B gets 168 (84%). Is B better? Use the **bootstrap**: draw 200 comments from your test set with replacement, compare, and repeat thousands of times.

```python
import numpy as np

rng = np.random.default_rng(0)
# both right: 150, only A: 10, only B: 18, both wrong: 22
a = np.r_[np.ones(160), np.zeros(40)]
b = np.r_[np.ones(150), np.zeros(10), np.ones(18), np.zeros(22)]
print(a.mean(), b.mean())    # 0.8 0.84

rows = rng.integers(0, 200, size=(10_000, 200))
differences = b[rows].mean(axis=1) - a[rows].mean(axis=1)
low, high = np.percentile(differences, [2.5, 97.5])
print(low < 0 < high)    # True
```

The 95% interval includes 0. So these data fit with "no difference". It doesn't prove that the models are equal: the test set is too small to decide. Now the same shares with 2,000 comments:

```python
a10, b10 = np.tile(a, 10), np.tile(b, 10)
rows = rng.integers(0, 2000, size=(5_000, 2000))
differences = b10[rows].mean(axis=1) - a10[rows].mean(axis=1)
low, high = np.percentile(differences, [2.5, 97.5])
print(low > 0)    # True
```

(We copied the data only to show the effect of size. In real work you must collect new examples.)

Compare the models on the **same** examples, row by row, as we did here. That removes the luck of who got the easier questions.

## Many tries, one winner

Test 20 ideas that do nothing, each with a 5% chance of a false alarm:

```python
print(round(1 - 0.95 ** 20, 2))    # 0.64
```

You have a 64% chance that at least one "works". If you tried 20 things, say so, and test the winner again on new data.

## Two kinds of luck

- **The test examples.** The bootstrap measures this.
- **The training run.** Several seeds measure this.

Report both. "78.4 ± 0.6 (5 seeds)" says more than "78.4".

## People in your experiment

If people take part (a survey, an app test, labelling texts), then:

- Tell them what you do and let them say no, or stop, without a disadvantage. For minors, ask the parents too.
- Ask your university which approval you need **before** you start.
- Collect as little as possible and remove names.
- Pay labellers fairly, and warn them before they must read hateful texts.

A public Facebook comment was still written by a person who didn't expect to be in your dataset. Check the rules of the platform and don't publish names.

## Practice

1. Turn "my app helps students" into a hypothesis that can fail.
2. A model for school dropout was tested on data from the same school and year. What does the result not tell you?
3. You find no difference. Is the experiment a failure?

*Answers: 1. For example: "Students who use the app for four weeks gain at least 5 points more, from a pre-test to a post-test, than students chosen at random to get it later." 2. Whether it works in other schools or next year. 3. No. If it was large enough to find a useful difference, then "it doesn't help" is knowledge. Report it.*

@module Module 2 · Writing and sharing
@lesson Writing a short paper | 35
# Writing a short paper

Research that nobody can read might as well not exist. A short paper has four pages and **one** message. If you can't say it in one sentence, you aren't ready to write.

> Adding artificial spelling mistakes to training texts makes Bangla comment classifiers more robust, at no extra cost.

## The parts

| Part | Answers | Length |
|---|---|---|
| Title | What is it about? | 1 line |
| Abstract | The whole story | 150–200 words |
| Introduction | Why does it matter, and what is new? | ¾ page |
| Related work | What did others do, and how do you differ? | ½ page |
| Method | What exactly did you do? | 1 page |
| Results | What did you find? | 1 page |
| Limitations | Where might it be wrong? | ¼ page |
| Conclusion | So what? | A few lines |

## The order in which to write

Not from top to bottom. Try this:

1. The main table and figure
2. Results: what do they show?
3. Method
4. Introduction and related work
5. Limitations and conclusion
6. Abstract and title

If the main table doesn't convince you, writing won't repair it.

## An abstract in five sentences

1. **Situation**: Text classifiers for Bangla are usually trained on clean news text.
2. **Problem**: On social media, spelling varies widely, and their quality falls.
3. **What we did**: We add artificial spelling mistakes to the training texts.
4. **Result**: On 1,000 real comments, macro-F1 rises from 75.9 to 78.4 (5 seeds).
5. **Meaning**: The method is free, needs no new labels and works with any classifier.

(The numbers are the invented ones from the last lesson.) Notice that sentence 4 has numbers. "Our method performs significantly better" says nothing.

## Clear sentences

| Weak | Better |
|---|---|
| It can be seen that there was an improvement in performance. | F1 rose from 75.9 to 78.4. |
| We utilise a novel state-of-the-art approach. | We add spelling mistakes to the training data. |
| Obviously, this proves that… | This suggests that… |

- One idea in each paragraph, and the first sentence says it.
- Use one name for one thing. Don't switch between "model", "system" and "framework".
- Write "we found" for what you did, and be exact about what is only a guess.

## Claim only what you showed

You tested one dataset of comments. So don't write "improves Bangla NLP". Write "improves the classification of comments in our dataset". A reviewer finds a claim that is too large in a minute, and then doubts the rest.

The **limitations** aren't a confession. They show that you understand your work: only one platform, two labellers from Dhaka, no dialects.

## Honesty

- **Cite** each idea that isn't yours. Put copied words into quotation marks. Changing a few words is still plagiarism.
- **Never invent or "improve" data.** Report the runs that went badly too.
- **Authors** are the people who really contributed, and all of them agree to the final text.
- **AI tools**: check the rules of the conference or your university, and say how you used them. You are responsible for every sentence. Open each reference and check that it exists.

## Tools

Many conferences give you a LaTeX template, and **Overleaf** runs it in the browser. **Zotero** collects your sources for free and writes the reference list. Use the template from the first day.

## Before you submit

Give the paper to someone outside your project. Ask them to tell you the main message after ten minutes. If they say something else, change the paper and don't explain it to them.

Then expect a "no". Most papers are rejected at good conferences, and also many good ones. Read the reviews, wait a day, use what is right, and submit again. Workshops and student sessions are a friendly first step.

## Practice

1. Write the one-sentence message of your last project.
2. Improve: "Various experiments were conducted, which clearly prove that our system is the best."
3. Write a five-sentence abstract for it.

*Answer to 2: for example "On 500 held-out reviews, our classifier reached 86% accuracy, 4 points more than the TF-IDF baseline."*

@lesson Figures that explain | 30
# Figures that explain

Many readers look at the figures first and the text later. A good figure shows its message in a few seconds.

## Start with the message

Finish this sentence before you draw: "This figure shows that …". If you can't, use a table or nothing.

| You want to show | Use |
|---|---|
| A comparison of a few values | Bars or dots |
| A change over time | A line |
| A relation between two numbers | A scatter plot |
| A distribution | A histogram or a box plot |
| Exact numbers | A table |

Avoid 3D charts, which hide and twist values. Pie charts are hard to read with more than three parts.

## Before and after

A weak chart has the default colours, no units, the title "Results" and a legend far away. Here is a better one:

```python
import matplotlib.pyplot as plt

names = ["Clean training", "With spelling mistakes"]
means, spread = [75.9, 78.4], [0.7, 0.6]           # invented numbers

fig, ax = plt.subplots(figsize=(5, 1.8))
ax.barh(names, means, xerr=spread, color=["#B8B8B8", "#0072B2"], capsize=4)
for i, m in enumerate(means):
    ax.text(2, i, f"{m:.1f}", va="center", color="black" if i == 0 else "white", fontweight="bold")
ax.set_xlabel("Macro-F1 on 1,000 comments (mean and standard deviation, 5 seeds)")
ax.set_xlim(0, 100)
ax.invert_yaxis()
ax.spines[["top", "right"]].set_visible(False)
fig.savefig("result.pdf", bbox_inches="tight")
```

- The labels stand next to the bars, so nobody has to look for a legend.
- One strong colour marks what matters, and the rest is grey.
- The axis says what is measured, on what, and what the thin lines mean.
- PDF and SVG stay sharp when you zoom. Use PNG with 300 dpi if you need pixels.

## Don't mislead

**Bars start at zero.** The eye compares their lengths. If the axis starts at 75, then 78.4 looks almost four times as large as 75.9:

```python
print(round((78.4 - 75) / (75.9 - 75), 1), round(78.4 / 75.9, 2))    # 3.8 1.03
```

In truth it is 3% larger. If small differences matter, use dots, and then the axis may start elsewhere. Say so clearly.

Other traps: two different vertical axes that make lines "meet" where you like, a time axis that leaves out the bad years, and an average that hides two very different groups. Show the single points when you have few.

## For everyone

- About 1 in 12 men and 1 in 200 women see colours differently, most often red and green. Use a palette made for this, such as Okabe–Ito (the blue above is from it), and add different shapes or labels.
- Print the page in grey. Can you still read it?
- Text in the figure should be about as large as the text around it.
- On a web page, write an **alternative text** for people who can't see the picture: the message and the main numbers.

## The caption

A caption should work without the text: what is shown, on which data, what the error bars mean, and what to notice.

> **Figure 1.** Artificial spelling mistakes in the training data raise macro-F1 on 1,000 real comments from 75.9 to 78.4. Bars: mean of 5 seeds; lines: standard deviation.

"Figure 1. Results" wastes the best place on the page.

## Diagrams

For a method, draw boxes and arrows from left to right. Use one shape for data and another for actions. Seven boxes are plenty. The free tools diagrams.net and Excalidraw are good enough.

## Make it with code

Save the script that draws the figure, and let it read the numbers from the result file. If you repeat an experiment, the figure updates itself, and you never have an old number in the paper.

## Practice

1. Find a misleading chart in the news. What exactly misleads, and how would you draw it?
2. You have the accuracy of 3 models on 6 datasets. What do you use?
3. Write a caption for a chart from your last project that works on its own.

*Answer to 2: a table if readers need the numbers. If the message is a pattern, such as "A wins everywhere except on dialects", use dots: one row for each dataset and one colour and shape for each model.*

@lesson Open-sourcing your code | 30
# Open-sourcing your code

If you publish your code, others can check your result, build on it and find you. A clean project on GitHub is also one of the best answers to "what can you do?". You know the commands from **Git & GitHub: Basic to Advanced**. This lesson is about making it useful and safe.

## Before you publish: what must not go out

The whole Git history becomes public, and not only the last version.

- **Keys and passwords**, also in old commits. If one was ever committed, make a new key.
- **Personal data**: names, student lists, real comments with user names.
- **Things that aren't yours**: textbooks, company code, datasets that forbid copying.

```bash
git log --all --oneline -- .env        # was this file ever committed?
```

Tools such as Gitleaks search the whole history. If it is full of problems, start a new repository with only the clean files. And ask first, if your employer, university or partners also have rights to the work.

## A licence

Without a licence, others may look at your code on GitHub, but in general they aren't allowed to use it. Choose one and add the file `LICENSE`:

| Licence | In short | Good for |
|---|---|---|
| MIT | Do what you like, keep my name | Small projects |
| Apache 2.0 | Similar, with rules about patents | Larger projects, companies |
| GPL | If you distribute a changed version, it must stay open too | If you want it to stay open |
| CC BY 4.0 | Use it and name me | Texts, pictures, data. Not for code |

choosealicense.com explains them. This is a summary and no legal advice. Models and datasets have their own licences: check that yours allows what you do.

## The README

Someone decides in 30 seconds whether to stay. Answer in this order:

```text
# Bangla spelling noise

Adds realistic spelling mistakes to Bangla text, to make classifiers more robust.

    pip install bangla-noise
    >>> add_noise("আমি ভালো আছি", rate=0.2)

## Results        one table, one figure, a link to the paper
## Reproduce      the exact commands, and how long they take
## Limits         tested only on comments from one platform
## Cite, licence, contact
```

(The package name is an example.) Show a result early. Write the limits, or people will use it for the wrong things.

## Easy to repeat

- A lock file with exact versions.
- One command for the main result: `python reproduce.py --table 1`.
- A small example dataset, so that people can try it in a minute.
- The tests from CI with a green badge.
- A **release** with a version number that matches the paper. **Zenodo** gives it a DOI, a permanent address that others can cite.

## Data and models

A **dataset card** says where the data comes from, who labelled it, what is missing, what it must not be used for, and how people can ask for removal. A model gets a **model card**. Hugging Face hosts both for free within its limits.

Before you publish a model, ask how someone could misuse it. Sometimes the right decision is to publish the paper and the code but not the data.

## Living with it

- Write in the README whether you still maintain the project. "Finished, no support" is honest and fine.
- Label easy tasks "good first issue" and explain how to run the tests.
- Be kind in the issues. Short questions often come from people who write in their second or third language.
- You don't owe strangers your weekends.

The other direction is an even better start: improve the documentation or repair a small bug in a project that you use. You learn how real teams work, and your name is in the history.

## Practice

1. Search the history of one of your repositories for secrets.
2. Your dataset contains 5,000 public comments with user names. What do you do before you publish?
3. You use a library with the GPL in your project. Can you choose MIT for the whole?

*Answers: 2. Check the rules of the platform and of your university, remove the names, links and phone numbers, remember that a search engine can find the author from the exact text, and consider sharing only on request. 3. In general not for a combined program that you distribute: it has to follow the GPL. Your own files can stay under MIT. Ask someone qualified if it matters.*

@module Module 3 · Building a product
@lesson Finding a real problem | 35
# Finding a real problem

Many products fail because nobody needed them, and not because the technology was bad. "We have a great model, who wants it?" is the wrong order. Start with people.

## What makes a problem good?

| Question | Good sign | Bad sign |
|---|---|---|
| Does it hurt? | People already pay, or build their own workaround | "Nice idea!" |
| How often? | Every day or week | Once a year |
| For whom? | You can name ten people and reach them | "Everybody" |
| What do they do now? | Paper, a WhatsApp group, a cousin who helps | "Nothing", because it isn't important |

The workaround is the best sign. A teacher who types marks from paper into three different forms each month has a real problem.

## Talk to people

Talk with 5 to 10 people of the same kind before you build. Ask about the **past** and not about the future. People are polite, and everyone "would" use your app.

| Don't ask | Ask |
|---|---|
| Would you use an app for homework? | Tell me about the last time you were stuck with homework. |
| Do you like my idea? | What did you do then? What was annoying? |
| How much would you pay? | What have you already tried? What did it cost? |

The book *The Mom Test* by Rob Fitzpatrick explains this well: even your mother can't lie to you if you ask only about facts from her life.

Listen more than you talk. Write down exact words. Ask "why?" and then wait. Ask before you record.

For students under 18, talk to the school and the parents first.

## Find the pattern

After the conversations, write each observation on a card and group them. Something that seven of ten people tell you without being asked is a finding. Then write a **problem statement**:

> **Class 9 students in small towns** need a way to **get unstuck on maths in the evening**, because **the teacher isn't there and private lessons cost too much**.

It says who, what and why, and it doesn't mention an app or AI. If the solution is already in the sentence, you skipped a step.

## Is AI the right tool?

| AI fits | AI doesn't fit |
|---|---|
| Language, pictures, fuzzy patterns | Clear rules: use normal code |
| A mistake can be seen and repaired | One mistake is a disaster and nobody checks |
| There is data, or a ready model | No data and no way to get it |
| "Mostly right" already helps | It must always be right |

Try the simplest version first. A good list of answers, a phone number or a printed sheet beats a chatbot if it solves the problem.

## Test before you build

- **By hand**: for a week, *you* are the "AI". Students send questions on WhatsApp and you answer. Tell them that a person answers. You learn what they really ask, for nearly no money.
- **A clickable drawing**, for example in Figma: can people find their way?
- **A simple page** that explains the offer, with a button "Tell me when it's ready". Say honestly that it doesn't exist yet.

Decide the limit first: "If fewer than 8 of 20 students send a second question in the week, we stop or change the idea." Without a limit, every result looks like a success.

## How many people?

A rough estimate from the bottom up keeps you honest. The numbers are examples:

```python
schools, students_per_school, with_phone, would_try = 40, 60, 0.7, 0.2
print(round(schools * students_per_school * with_phone * would_try))    # 336
```

336 students in the first year is a believable plan. "1% of all students in Bangladesh" isn't, because it doesn't say how you reach them.

## Practice

1. Rewrite as questions about the past: "Would you pay for a study planner?" and "Is our app useful?"
2. Write a problem statement for someone in your family. Don't mention any technology.
3. Interview three people this week. What surprised you?

*Answer to 1: for example "How did you plan your last exam? What went wrong?" and "When did you last open the app? What did you do next?"*

@lesson Human-centred AI design | 35
# Human-centred AI design

A normal button does the same thing every time. An AI feature is sometimes wrong, and you don't know when. Good design plans for this from the start: it helps people to use the answer, to doubt it, and to correct it.

## Decide who decides

| Level | The AI… | Fits when |
|---|---|---|
| Informs | shows facts | Mistakes are serious |
| Suggests | proposes, the person chooses | Most cases |
| Acts, with undo | does it, and you can take it back | Mistakes are small and visible |
| Acts alone | decides | Mistakes are cheap, or a person couldn't react in time |

Start with more control for the person, and give the AI more freedom when the numbers justify it. Marks, medical advice, money and punishments should stay with a responsible person.

## Two kinds of mistakes

A spam filter can let spam through (a **false negative**) or hide a real message (a **false positive**). Which is worse depends on the people. With a model that finds students who may need help:

```python
def cost(missed, false_alarms, cost_missed, cost_alarm):
    return missed * cost_missed + false_alarms * cost_alarm

# per 1,000 students, invented: a missed student costs 50, an unneeded talk costs 2
print("careful limit", cost(missed=20, false_alarms=30, cost_missed=50, cost_alarm=2))     # careful limit 1060
print("open limit   ", cost(missed=5, false_alarms=150, cost_missed=50, cost_alarm=2))     # open limit    550
```

Here it is better to talk to more students. If a false alarm meant a letter to the parents, the answer could be the opposite. Discuss these "costs" with teachers and students, and don't choose them alone at your desk.

## Show how sure it is

- Say what the answer is based on: "From lesson 3 of your physics book", with a link.
- Use words that people understand: "I'm not sure, please check" is better than "confidence 0.63".
- If it doesn't know, it should say so and offer another way.
- Don't show a number that isn't reliable. A model that says 90% should be right in about 90% of these cases. If you haven't measured that, don't show it.

People trust machines too easily, especially when the answer is well written. This is **automation bias**. For important decisions, let the person form an opinion first and then show the suggestion.

## Easy to correct

Every AI answer needs a way out: edit it, undo it, report it, or reach a person. When someone corrects the AI, thank them, use the correction for this person now, and check it before you use it for training.

## For people who aren't like you

Test with real users: an old phone, a weak connection, bright sunlight, Bangla typed in English letters, a shared family phone. Check:

- readable contrast and text that can be enlarged
- use with a screen reader and without sound
- nothing that only colour explains
- simple words

And check the quality **for each group**: girls and boys, city and village, dialects. An average hides who is left behind.

## Teach, don't replace

In education there is a special danger: the tool does the thinking. A homework app that gives the answer makes the homework better and the student weaker. Give hints first, ask questions back, and let the student try. Then test whether they can do it **without** the tool.

## Respect

- Say clearly that it is an AI.
- Collect only what you need and explain why, in one sentence.
- Make "no" as easy as "yes", and leaving as easy as joining.
- Don't use tricks to keep people on the screen.
- Plan for a user in distress: which text appears, and who gets a message?

Laws about data and AI differ between countries and change. Ask someone qualified before you launch, above all for a product for children.

## Find the problems early

Before the launch, hold a **pre-mortem**. The whole team imagines: "It is one year later and the product has caused harm. What happened?" Everyone writes for five minutes, and then you plan against the most likely and the worst answers.

## Practice

1. An AI writes comments under student essays. Which level of control do you choose, and why?
2. Rewrite the message "Error: confidence below threshold".
3. Do a pre-mortem for the study-planner agent from **Building AI Agents**.

*Answers: 1. Suggest: the teacher reads, changes and sends it. The teacher knows the student and is responsible. 2. For example "I'm not sure about this one. Try another photo with more light, or ask your teacher."*

@lesson Pitching and measuring impact | 35
# Pitching and measuring impact

You have a problem, a prototype and some results. Now you need others: users, a teacher, a jury, a company that gives money. And you need to know whether you really help.

## A pitch in seven parts

| Part | Say | Time (3 min) |
|---|---|---|
| Problem | One person, one story, one number | 30 s |
| Solution | What changes for this person | 20 s |
| Demo | Show it, don't describe it | 50 s |
| Evidence | What did you measure? | 30 s |
| Difference | Why you and not the alternatives | 20 s |
| Money | Who pays, and what does it cost? | 15 s |
| Ask | What do you want from these people? | 15 s |

Start with the person and not with the technology: "Every evening at nine, Mina has a maths problem and nobody to ask." If Mina is an invented example, say so.

The most forgotten part is the last. "Thank you for listening" isn't a request. "We are looking for two schools for a test in March" is.

## The demo

- Prepare the data, and practise until you can do it while you talk.
- Record a video in case the internet fails.
- If a part is faked or done by hand, say so. If a judge finds out, everything else is worth nothing.

## Hard questions

Expect these and prepare short answers:

- What happens when the AI is wrong?
- Why can't a big company copy this in a month?
- What does one user cost you?
- What have you *not* solved?

"We don't know yet. We will find out by testing with 30 students in March" is a strong answer. A made-up number is a weak one.

## Numbers that matter

A **vanity metric** always goes up and feels good: total downloads, page views, registered users. Ask: "Would a different value change what we do?"

| Instead of | Measure |
|---|---|
| 5,000 downloads | How many still use it after four weeks? |
| 20,000 questions answered | How many were solved, in the student's view and in a test? |
| Minutes in the app | Did they learn more, in less time? |

**Retention** is one of the most honest numbers:

```python
joined = {"Asha", "Rafi", "Mina", "Tuli", "Joy", "Babu", "Nila", "Omi"}
active_in_week_4 = {"Asha", "Mina", "Nila", "Zara"}          # Zara joined later
print(len(joined & active_in_week_4) / len(joined))    # 0.375
```

Of the eight who joined, three came back: 37.5%. Zara doesn't belong to this group, so she mustn't be counted.

Choose one main number that stands for real help, and one or two **guardrails** that must not get worse, such as complaints, wrong answers, or hours of sleep.

## Did we cause it?

Users of your app improved by 8 points. Great? Perhaps everyone improved, because the exams were near. Compare with a group that is alike in everything but the app. The clean way is to choose at random who starts now and who starts later:

```python
app_group = {"before": 52, "after": 60}
later_group = {"before": 51, "after": 57}
gain = lambda g: g["after"] - g["before"]
print(gain(app_group) - gain(later_group))    # 2
```

The app itself brought about 2 points and not 8. Everyone who waits still gets it later, which is fairer than leaving them out. You need enough students, and the bootstrap from **Designing fair experiments** tells you how sure you can be.

If you can't choose at random, say so: "Users improved more, but they may also have been more motivated."

## Can it pay for itself?

Calculate for one user each month. The numbers are invented:

```python
price, payment_fee, ai_cost, support = 199, 4, 45, 30      # taka per paying user
left = price - payment_fee - ai_cost - support
fixed_costs = 60_000                                        # servers, salaries
print(left, fixed_costs / left)    # 120 500.0
```

Each paying user leaves ৳120, so you need 500 of them to cover the fixed costs. If 5% of the users pay, that means 10,000 active users. Remember that free users cost something as well.

An honest calculation can say "no", and it is cheaper to learn that on paper.

## Then go on

After the pitch: write down each question, thank people within a day, do what you promised. Every month, answer three questions on one page: What did we learn? What do we change? Should we continue?

## Practice

1. Write the first two sentences of a pitch for your project, about one person.
2. Your app has 10,000 registered users and 300 active ones. What do you say to a jury?
3. Which guardrail would you choose for an app that rewards daily study streaks?

*Answers: 2. Both numbers, and what you learned about why people leave. 3. For example, how late at night students study, or how many feel stressed. A streak can push people to study when they are ill.*

## What's next

Choose one problem from your own surroundings and spend four weeks on it: one week of conversations, one week by hand, one week to build, one week to measure. Then publish the code and one honest page about what worked and what didn't, and add it to your Skill Passport.
