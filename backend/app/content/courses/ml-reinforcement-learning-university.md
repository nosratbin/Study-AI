@module Module 1 · Beyond the basics
@lesson Decision trees, random forests and boosting | 35
# Decision trees, random forests and boosting

For data in tables (marks, prices, medical records) groups of decision trees are often the strongest choice, ahead of neural networks. You need Python, NumPy and the ideas from **Machine Learning: Regression & Classification**: training and test sets, accuracy, precision and recall.

## A tree asks questions

A **decision tree** is a list of yes/no questions that leads to an answer. Is attendance below 60%? If yes, is the last mark below 40?

The computer finds the questions. For each feature and each limit, it checks how well the split separates the classes. A common measure is **Gini impurity**: 1 minus the sum of the squared shares of the classes.

```python
def gini(*counts):
    total = sum(counts)
    return 1 - sum((c / total) ** 2 for c in counts)

print(gini(5, 5), gini(10, 0), round(gini(4, 1), 2))    # 0.5 0.0 0.32
```

0 means that a group is pure. The tree picks the split with the lowest weighted average impurity, then repeats inside each group.

Ten students: five passed, five failed. "Attendance below 60%?" gives the groups (4 fail, 1 pass) and (1 fail, 4 pass):

```python
print(round(0.5 * gini(4, 1) + 0.5 * gini(1, 4), 2))    # 0.32
```

From 0.5 down to 0.32: a useful question.

## Trees memorise

```python
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

X, y = load_breast_cancer(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=0, stratify=y)

tree = DecisionTreeClassifier(random_state=0).fit(X_train, y_train)
print(tree.score(X_train, y_train), round(tree.score(X_test, y_test), 2))    # 1.0 0.91
```

Without limits, a tree continues until every group is pure. It gets 100% on the training data and learns the noise too. Limits such as `max_depth=4` or `min_samples_leaf=10` help. Changing a few training rows can also give a very different tree.

## Random forests: ask many trees

A **random forest** trains hundreds of trees and lets them vote. Each tree gets a random sample of the rows, and each split may look only at a random part of the features. So the trees make different mistakes, and the vote cancels many of them.

```python
from sklearn.ensemble import RandomForestClassifier

forest = RandomForestClassifier(n_estimators=300, random_state=0).fit(X_train, y_train)
print(forest.score(X_test, y_test) > tree.score(X_test, y_test))    # True
```

This is called **bagging**. More trees don't cause overfitting, they only cost time.

## Boosting: learn from mistakes

**Gradient boosting** builds small trees one after the other. Each new tree learns to correct what the earlier ones still get wrong.

```python
from sklearn.ensemble import HistGradientBoostingClassifier

boost = HistGradientBoostingClassifier(random_state=0).fit(X_train, y_train)
print(boost.score(X_test, y_test) > 0.93)    # True
```

Here too many trees **can** overfit, so use a small learning rate and stop early. XGBoost, LightGBM and CatBoost are popular libraries for this.

| | One tree | Random forest | Boosting |
|---|---|---|---|
| Easy to explain | Yes | Less | Less |
| Accuracy on tables | Fair | Good | Often the best |
| Needs tuning | A little | Hardly | Yes |
| Must scale the features | No | No | No |

## Which features matter?

`forest.feature_importances_` is quick, but it can favour features with many different values. **Permutation importance** is safer: shuffle one column of the test data and see how much worse the model gets.

Remember what this measures: what the *model* uses, not what *causes* the result. A model may find that students with a private tutor fail more often, because weak students are the ones who get tutors.

## Practice

1. Calculate the Gini impurity of a group with 3 passes and 1 fail.
2. Train trees with `max_depth` from 1 to 10. Draw the training and test accuracy.
3. The bank asks: "Why was this loan refused?" Which model would you choose?

*Answers: 1. 1 − (0.75² + 0.25²) = 0.375. 3. A small tree or another simple model is easier to explain. When a decision affects someone's life, a slightly lower accuracy can be a fair price for reasons that people can check.*

@lesson Clustering and dimensionality reduction | 35
# Clustering and dimensionality reduction

So far each example had a right answer. In **unsupervised learning** there are none. You look for structure in the data itself.

## k-means

**k-means** divides the data into *k* groups:

1. Choose *k* starting centres.
2. Put each point into the group of the closest centre.
3. Move each centre to the average of its group.
4. Repeat 2 and 3 until nothing changes.

```python
import numpy as np

points = np.array([1.0, 2, 3, 10, 11, 12])
centres = np.array([1.0, 2.0])
for _ in range(5):
    group = np.abs(points[:, None] - centres).argmin(axis=1)
    centres = np.array([points[group == k].mean() for k in range(2)])
print(group, centres)    # [0 0 0 1 1 1] [ 2. 11.]
```

Both centres started on the left, and still they found the two groups. That doesn't always work: a bad start can give a bad result. scikit-learn's `n_init=10` tries ten starts and keeps the best.

## Scale first

k-means uses distances. If one column is income in taka and another is age, income decides everything, because its numbers are larger. Bring the columns to the same scale:

```python
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score
from sklearn.preprocessing import StandardScaler

rng = np.random.default_rng(0)
income = rng.normal(30_000, 8_000, 200)                                  # the same for everyone
age = np.r_[rng.normal(20, 2, 100), rng.normal(50, 2, 100)]              # two real groups
truth = np.r_[np.zeros(100), np.ones(100)]
data = np.c_[income, age]

raw = KMeans(2, n_init=10, random_state=0).fit_predict(data)
scaled = KMeans(2, n_init=10, random_state=0).fit_predict(StandardScaler().fit_transform(data))
print(adjusted_rand_score(truth, raw) < 0.1, adjusted_rand_score(truth, scaled) > 0.9)    # True True
```

Without scaling, it doesn't find the two age groups at all.

## How many groups?

There is often no single right answer. The **silhouette score** goes from −1 to 1 and says how well points fit their own group compared with the next one. Compare several values of *k*, then ask someone who knows the subject whether the groups make sense and are useful.

k-means always returns *k* groups, even from random dust. It also prefers round groups of similar size. For groups with odd shapes, or points that belong nowhere, try **DBSCAN** or **HDBSCAN**.

## Too many columns

Pictures have thousands of numbers each. **Principal component analysis** (PCA) finds new directions, ordered by how much the data varies along them. Keep the first few and drop the rest.

```python
from sklearn.datasets import load_digits
from sklearn.decomposition import PCA

X = load_digits().data                       # 64 pixels for each picture
pca = PCA().fit(X)
share = pca.explained_variance_ratio_.cumsum()
print(share[1].round(2), int((share < 0.95).sum()) + 1)    # 0.29 29
```

Two directions keep 29% of the variation. With 29 of 64 numbers you keep 95%.

PCA is useful to compress data, to remove noise, to speed up other methods and to draw data with many columns in two dimensions. It sees only straight-line structure. Scale the columns first if their units differ.

**t-SNE** and **UMAP** make beautiful maps where similar points sit together. Use them to explore, and be careful: the distance between two groups on the map, and the size of a group, often mean nothing.

## People aren't clusters

Shops group customers, and schools may want to group students. Ask who gains and who loses. A label such as "weak group" can follow a student and change how teachers treat them, although a computer made it up from five numbers.

## Practice

1. Run k-means by hand on 1, 2, 9, 10 with the centres 1 and 10.
2. Cluster the digits with `KMeans(10)`. Compare the groups with the real labels using `adjusted_rand_score`.
3. Your PCA result changes completely when you change metres to centimetres in one column. Why?

*Answers: 1. The groups {1, 2} and {9, 10}, with the centres 1.5 and 9.5. 3. In centimetres the numbers are 100 times larger, so this column has far more variance. Standardise first.*

@lesson Cross-validation and leakage | 35
# Cross-validation and leakage

A model with 98% in your notebook and 60% in real life is worse than useless, because people trusted the 98%. This lesson is about honest numbers.

## Cross-validation

One split into training and test data depends on luck. In **k-fold cross-validation**, you cut the data into *k* parts. Each part is the test set once, while the others train the model.

```python
import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_breast_cancer(return_X_y=True)
model = make_pipeline(StandardScaler(), LogisticRegression())
scores = cross_val_score(model, X, y, cv=5)
print(scores.round(3), round(scores.mean(), 3))    # [0.982 0.982 0.974 0.974 0.991] 0.981
```

Report the average **and** the spread. If model A has 0.981 and B has 0.978, and the folds differ by 0.02, you can't say that A is better.

## Leakage

**Leakage** means that the training used information that you won't have when you really predict. The test score looks wonderful, and it is false.

Here is a demonstration. The data is pure noise, so nobody can predict it:

```python
from sklearn.feature_selection import SelectKBest, f_classif

rng = np.random.default_rng(0)
noise = rng.normal(size=(100, 5000))
coin = rng.integers(0, 2, 100)

chosen = SelectKBest(f_classif, k=20).fit_transform(noise, coin)       # wrong: looked at all rows
wrong = cross_val_score(LogisticRegression(), chosen, coin, cv=5).mean()

pipeline = make_pipeline(SelectKBest(f_classif, k=20), LogisticRegression())
right = cross_val_score(pipeline, noise, coin, cv=5).mean()            # chooses inside each fold
print(wrong > 0.8, 0.3 < right < 0.65)    # True True
```

The wrong way "predicts" coin flips with more than 80% accuracy. It chose the 20 columns that match the answers by accident, and it used the test rows to do so.

**The rule:** everything that learns from data (scaling, filling gaps, choosing features) belongs inside the pipeline, so that it learns from the training part only.

## Where leakage hides

| Kind | Example | Fix |
|---|---|---|
| A column from the future | Predicting who drops out, with the column "date of leaving" | Ask for each column: do I know this at the time of prediction? |
| The same person on both sides | Ten X-rays of one patient, split at random | `GroupKFold`: all rows of a person stay together |
| Time | Training on March and testing on January | `TimeSeriesSplit`: always train on the past |
| Copies | The same photo twice, in training and test | Remove duplicates before you split |

```python
from sklearn.model_selection import TimeSeriesSplit

for train, test in TimeSeriesSplit(n_splits=3).split(np.arange(8)):
    print(train, test)
```

```text
[0 1] [2 3]
[0 1 2 3] [4 5]
[0 1 2 3 4 5] [6 7]
```

If a result looks too good, look for a leak before you celebrate.

## Choosing settings fairly

If you try 200 settings and report the best cross-validation score, that score is too high: the winner was also lucky. Keep a separate test set and use it once, at the end:

```python
from sklearn.model_selection import GridSearchCV

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=0, stratify=y)
search = GridSearchCV(model, {"logisticregression__C": [0.01, 0.1, 1, 10]}, cv=5).fit(X_train, y_train)
print(search.score(X_test, y_test) > 0.9)    # True
```

## Always compare with something simple

A number means little on its own. Compare it with a guess (`DummyClassifier`), with the rule that people use today and with a simple model. "Better than what?" is the first question of a good reviewer.

## Practice

1. You fill missing ages with the average age of the whole dataset and then split. Is this leakage?
2. You predict tomorrow's rice price. Which split do you use?
3. A model finds pneumonia on X-rays with 99% accuracy. In another hospital it gets 65%. Give one possible reason.

*Answers: 1. Yes, usually a small one: the average includes the test rows. Do it in the pipeline. 2. A split by time. 3. It may have learned the hospital: a mark on the film, the type of machine, or that very ill patients are photographed in bed. This has happened in real research.*

@module Module 2 · Reinforcement learning
@lesson Agents, states, actions and rewards | 30
# Agents, states, actions and rewards

How do you learn to ride a bicycle? Nobody gives you a list of correct movements. You try, wobble, fall and improve. **Reinforcement learning** (RL) works like this: a program learns by acting and seeing what happens.

## The loop

1. The **agent** sees the **state** of its **environment**.
2. It chooses an **action**.
3. The environment gives a **reward** (a number) and the next state.
4. Repeat.

| Problem | State | Actions | Reward |
|---|---|---|---|
| Chess | The board | Legal moves | +1 for a win, −1 for a loss |
| Traffic light | Cars waiting on each road | Which road gets green | Minus the number of waiting cars |
| Robot arm | Angles, camera picture | Motor power | +1 when it holds the object |

A **policy** is the agent's rule for choosing an action in each state. The goal is the policy with the highest total reward over time, not the best next step.

## How it differs

In supervised learning, someone gives the right answer for each example. In RL there is only a reward, which may come much later: in chess, after 60 moves. Which move deserves the credit? This is the **credit assignment** problem. The agent's own actions also decide what data it sees.

## Explore or exploit?

You know one good tea stall. Do you go there every day, or try a new one that could be better or worse? Always choosing the known one means you may never find the best. Always trying new ones means a lot of bad tea.

The simplest model of this is the **multi-armed bandit**: three stalls, each good on a certain share of days, and you don't know the shares.

```python
import numpy as np

chances = [0.4, 0.5, 0.7]      # hidden from the agent

def play(epsilon, steps=2000, seed=0):
    rng = np.random.default_rng(seed)
    value, visits, total = np.zeros(3), np.zeros(3), 0
    for _ in range(steps):
        if rng.random() < epsilon:
            stall = rng.integers(3)              # explore
        else:
            stall = value.argmax()               # exploit
        reward = float(rng.random() < chances[stall])
        visits[stall] += 1
        value[stall] += (reward - value[stall]) / visits[stall]     # running average
        total += reward
    return total / steps

for epsilon in [0.0, 0.1, 1.0]:
    print(epsilon, round(np.mean([play(epsilon, seed=s) for s in range(50)]), 2))
```

```text
0.0 0.4
0.1 0.67
1.0 0.53
```

- Never exploring (ε = 0) gets stuck at the first stall.
- Always exploring (ε = 1) gets the average of all three.
- Exploring 10% of the time comes close to the best possible, 0.70.

This rule is called **epsilon-greedy**. Often you start with a large ε and lower it as the agent learns.

## Be careful what you reward

The agent does exactly what you reward, and not what you meant. In a well-known experiment by OpenAI, an agent in a boat race game found that it could collect more points by going in circles and hitting the same targets, on fire, than by finishing the race.

This is **reward hacking**. If an app is rewarded for minutes spent, it will learn to keep students on the screen, whether or not they learn. Choosing the reward is a decision about values.

## When to use it

RL fits when decisions follow each other, their effects come later, and you can practise cheaply, for example in a simulator. It needs a great many attempts. If you have examples of right answers, supervised learning is simpler. And don't let an agent learn by trial and error on real patients or real traffic.

## Practice

1. Describe a robot vacuum cleaner with states, actions and rewards.
2. You reward it for each bit of dust that it picks up. How could it cheat?
3. In the bandit, set `chances` to `[0.4, 0.5, 0.52]`. Why is this harder?

*Answers: 2. It could drop dust and pick it up again. Reward a clean floor instead. 3. The last two are nearly equal, so you need many visits to tell them apart.*

@lesson Markov decision processes | 40
# Markov decision processes

To calculate with these ideas we need a precise description. A **Markov decision process** (MDP) has:

- a set of states and a set of actions
- the probability of each next state, for each state and action
- a reward for each step
- a **discount factor** γ (gamma) between 0 and 1

The **Markov property** says: the next state depends only on the present state and action, and not on the way you got there. If your state leaves out something important, such as the speed of a ball, add it to the state.

## Discounting

A reward later counts less than one now. A reward after *k* steps is multiplied by γᵏ. The sum is called the **return**:

G = r₁ + γ·r₂ + γ²·r₃ + …

```python
def discounted(rewards, gamma):
    return sum(r * gamma ** k for k, r in enumerate(rewards))

print(round(discounted([0, 0, 10], 0.9), 2))    # 8.1
print(round(discounted([1] * 1000, 0.9), 2))    # 10.0
```

With γ = 0.9, a reward of 1 at every step forever is worth 10, because 1 / (1 − 0.9) = 10. A γ near 0 makes the agent short-sighted. A γ near 1 makes it patient.

## Values

- **V(s)**: the return that you expect from state *s* if you follow your policy.
- **Q(s, a)**: the same, if you take action *a* first.

If you know the best Q, the best policy is easy: in each state, choose the action with the largest Q.

## The Bellman equation

The value of a state is the reward now plus the discounted value of where you go next. For the best policy:

V(s) = max over actions a of the average of [ r + γ·V(next state) ]

So a hard question about the whole future becomes a simple link between neighbours.

## An example

A corridor has five squares, 0 to 4. You can go left or right. Square 4 is the exit: entering it gives +10 and ends the game. Every step costs 1. The floor is slippery: with probability 0.2 you don't move.

```python
gamma, slip = 0.9, 0.2

def step_value(V, s, move):
    new = min(max(s + move, 0), 4)
    reward = -1 + (10 if new == 4 else 0)
    stay = -1 + gamma * V[s]
    return (1 - slip) * (reward + gamma * V[new]) + slip * stay

V = [0.0] * 5                               # square 4 is the end, so its value stays 0
for sweep in range(200):
    V = [max(step_value(V, s, m) for m in (-1, 1)) for s in range(4)] + [0.0]
print([round(v, 2) for v in V])             # [2.55, 4.29, 6.28, 8.54, 0.0]

policy = ["left" if step_value(V, s, -1) > step_value(V, s, 1) else "right" for s in range(4)]
print(policy)    # ['right', 'right', 'right', 'right']
```

This is **value iteration**: start with zeros and apply the Bellman equation until the numbers stop changing. The closer to the exit, the higher the value.

Check square 3 by hand. Its value v must satisfy v = 0.8 × 9 + 0.2 × (−1 + 0.9v). So v = 7 + 0.18v, and v = 7 / 0.82 ≈ 8.54.

## Two ways to learn

Value iteration needs the full description: every probability and every reward. This is **planning**, or model-based. In most real problems nobody can give you that table. Then the agent must learn from experience, **model-free**. The next lesson does this.

The number of states is the other problem. A game with a 64-square board already has far more positions than you could store.

## Practice

1. Calculate the return of the rewards 5, 5, 5 with γ = 0.5.
2. What does the agent do with γ = 0?
3. In a card game the agent sees only the cards on the table now. Is the state Markov?

*Answers: 1. 5 + 2.5 + 1.25 = 8.75. 2. It looks only at the next reward. 3. No: cards that were already played matter for what can come. Add them to the state.*

@lesson Q-learning | 40
# Q-learning

**Q-learning** learns the values Q(s, a) from experience alone. It doesn't need the probabilities.

## The update

After each step you know the state *s*, the action *a*, the reward *r* and the next state *s'*. Then:

Q(s, a) ← Q(s, a) + α · [ r + γ · max Q(s', ·) − Q(s, a) ]

- **r + γ · max Q(s', ·)** is the target: what you got plus your best guess about the rest.
- The part in brackets is the **error**: how wrong your old value was.
- **α** (alpha) is the learning rate: how far you move towards the target.

If the game ends at *s'*, there is no future, so the target is only *r*.

A step by hand: Q(s, a) = 2, r = 1, the best next value is 5, γ = 0.9 and α = 0.1. The target is 1 + 4.5 = 5.5, the error is 3.5, and the new value is 2.35.

## A small world

```text
S . . .
. # . #
. . . #
# . . G
```

Start at S and reach G. `#` is a hole: you fall in and the game ends. Reaching G gives 1 and everything else gives 0.

```python
import numpy as np

GRID = ["S...", ".#.#", "...#", "#..G"]
MOVES = [(0, -1), (1, 0), (0, 1), (-1, 0)]        # left, down, right, up

def step(state, action):
    row, col = divmod(state, 4)
    row = min(max(row + MOVES[action][0], 0), 3)
    col = min(max(col + MOVES[action][1], 0), 3)
    square = GRID[row][col]
    return row * 4 + col, float(square == "G"), square in "#G"

def train(episodes=2000, alpha=0.5, gamma=0.9, seed=0):
    rng = np.random.default_rng(seed)
    Q = np.zeros((16, 4))
    for episode in range(episodes):
        epsilon = max(0.05, 1 - episode / 1000)              # explore less and less
        state, done = 0, False
        while not done:
            if rng.random() < epsilon:
                action = rng.integers(4)
            else:
                action = rng.choice(np.flatnonzero(Q[state] == Q[state].max()))
            new, reward, done = step(state, action)
            target = reward + (0 if done else gamma * Q[new].max())
            Q[state, action] += alpha * (target - Q[state, action])
            state = new
    return Q

Q = train()
```

Now follow the best action from the start:

```python
state, done, path = 0, False, [0]
while not done and len(path) < 20:
    state, reward, done = step(state, Q[state].argmax())
    path.append(state)
print(len(path) - 1, reward)         # 6 1.0
print(round(Q[0].max(), 3))          # 0.59
```

Six steps is the shortest way. The value at the start is 0.9⁵ ≈ 0.59, because the reward comes at the sixth step and is discounted five times. Nobody showed the agent the map.

## Details that matter

- **Ties.** At first all values are 0. `argmax` would always choose "left", so we choose at random among equals.
- **Off-policy.** The agent behaves partly at random, but learns the value of the *best* behaviour, because the target uses `max`. Its relative **SARSA** uses the action that was really taken, and so learns to be careful near holes while it still explores.
- **Too optimistic.** Taking the maximum of uncertain values tends to be too high. "Double" Q-learning reduces this.

With enough visits to every state and action, and a learning rate that slowly falls, Q-learning reaches the best values. In practice, a small constant α usually works.

## Its limit

The table has one row for each state. That is fine for 16 squares. For a camera picture there are more possible states than you could ever visit, and the table can't guess that two similar pictures need similar actions. The next module replaces the table with a neural network.

## Practice

1. Do one update by hand: Q = 0, r = 1, the game ends, α = 0.5. What is the result after one update, and after two?
2. Set ε to 0 for the whole training, with `argmax` for ties. What happens?
3. Give −1 for a hole and −0.01 for each step. What changes in the behaviour while it learns?

*Answers: 1. 0.5, then 0.75. 2. The agent pushes left against the wall forever. Such an episode never ends, so real environments also have a limit on the number of steps. 3. It avoids holes sooner and prefers short paths.*

@module Module 3 · Deep RL
@lesson Deep Q-networks | 45
# Deep Q-networks

A **deep Q-network** (DQN) replaces the table with a neural network: the state goes in, and one Q-value for each action comes out. In 2015 researchers at DeepMind showed that one such design could learn dozens of Atari games from the screen pixels.

## Why it is hard

Simply putting a network into Q-learning often fails, for two reasons:

1. **The data is connected.** Steps in a game follow each other and look alike. Training on them in order makes the network forget earlier lessons.
2. **The target moves.** The target is calculated with the same network that you are changing, like a dog chasing its own tail.

DQN has an answer for each.

- **Replay buffer**: store the last thousands of steps and train on random samples from them.
- **Target network**: calculate the targets with an older copy that is updated only now and then.

## CartPole

A pole stands on a cart. Push the cart left or right so that the pole doesn't fall. The state has four numbers: the cart's position and speed, and the pole's angle and speed. Each step gives +1, and an episode ends when the pole falls, when the cart leaves the track, or after 500 steps. A random agent manages about 20.

Install with `pip install gymnasium torch`.

```python
import random
from collections import deque

import gymnasium as gym
import numpy as np
import torch
from torch import nn

def make_net():
    return nn.Sequential(nn.Linear(4, 128), nn.ReLU(), nn.Linear(128, 128), nn.ReLU(), nn.Linear(128, 2))

def train(episodes=250, gamma=0.99, seed=0):
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    env = gym.make("CartPole-v1")
    net, target_net = make_net(), make_net()
    target_net.load_state_dict(net.state_dict())
    optimiser = torch.optim.Adam(net.parameters(), lr=5e-4)
    buffer, steps, history = deque(maxlen=20_000), 0, []

    for episode in range(episodes):
        state, _ = env.reset(seed=seed * 10_000 + episode)
        done, total = False, 0
        while not done:
            epsilon = max(0.05, 1 - steps / 5000)
            if random.random() < epsilon:
                action = random.randrange(2)
            else:
                with torch.no_grad():
                    action = net(torch.as_tensor(state)).argmax().item()
            new, reward, terminated, truncated, _ = env.step(action)
            buffer.append((state, action, reward, new, terminated))
            state, done = new, terminated or truncated
            steps, total = steps + 1, total + reward

            if len(buffer) >= 1000:
                batch = random.sample(buffer, 64)
                s, a, r, n, end = (torch.as_tensor(np.array(x)) for x in zip(*batch))
                with torch.no_grad():
                    future = target_net(n).max(dim=1).values
                    target = r.float() + gamma * future * (~end)
                value = net(s).gather(1, a.unsqueeze(1)).squeeze(1)
                loss = nn.functional.smooth_l1_loss(value, target)
                optimiser.zero_grad()
                loss.backward()
                optimiser.step()
            if steps % 500 == 0:
                target_net.load_state_dict(net.state_dict())
        history.append(total)
        if np.mean(history[-20:]) > 400:
            break
    return net, history

net, history = train()
print(np.mean(history[:20]) < 40)       # True
print(max(history) > 150)               # True
```

This takes one to three minutes on a laptop without a graphics card. Draw `history`: you will see a line that jumps up and down, sometimes falls badly, and improves over time.

## Read the key lines

- `gather` picks the Q-value of the action that was taken. We learn only about that one.
- `(~end)` removes the future after a real end.
- **Terminated or truncated?** `terminated` means that the pole fell: no future. `truncated` means only that the time was up: the pole could have stayed up, so the future still counts. Mixing them up is a common bug.

## Check it honestly

Test without exploring, on new starts, and several times:

```python
def evaluate(net, episodes=20):
    env, scores = gym.make("CartPole-v1"), []
    for i in range(episodes):
        state, _ = env.reset(seed=90_000 + i)
        done, total = False, 0
        while not done:
            with torch.no_grad():
                action = net(torch.as_tensor(state)).argmax().item()
            state, reward, terminated, truncated, _ = env.step(action)
            done, total = terminated or truncated, total + reward
        scores.append(total)
    return np.mean(scores)

print(evaluate(net) > 60)    # True
```

That is much better than the random agent's 20, but far from perfect. Three of our runs, which differ only in the seed:

| Seed | Best training episode | Average of 20 tests |
|---|---|---|
| 0 | 422 | 129 |
| 1 | 500 | 91 |
| 2 | 276 | 100 |

Your numbers will differ a little. Two lessons are hidden in this table:

- **The best episode isn't the result.** Seed 1 once reached the maximum of 500, but the network at the end is the weakest of the three. So test the network now and then during training, and save the best one. Then measure that saved network on new starts.
- **One run proves little.** Deep RL depends strongly on luck. Train with at least five seeds and report them all.

## Improvements

**Double DQN** chooses the action with one network and values it with the other, against too much optimism. **Prioritised replay** trains more often on surprising steps. **Dueling networks** separate "how good is this state" from "how much better is this action".

DQN needs a small set of separate actions. It can't answer "turn the wheel by 13.7 degrees". Policy gradients, in the next lesson, can.

## Practice

1. The best next value is 80, r = 1 and γ = 0.99. What is the target, if the game goes on and if the pole fell?
2. Remove the target network (use `net` for the future). Train three seeds. What do you see?
3. Why do we store steps in a buffer and not only use the newest?

*Answers: 1. 80.2 and 1. 2. Often less stable, but it differs from run to run. CartPole is easy enough that it sometimes works anyway. 3. Random samples are less alike, and each step can teach more than once.*

@lesson Policy gradients | 40
# Policy gradients

Q-learning learns values and then picks the best action. **Policy gradient** methods learn the policy directly: a network gives a probability for each action, and training makes good actions more likely.

## The idea

1. Play an episode with the current policy, choosing actions by their probabilities.
2. Look at the return after each action.
3. Raise the probability of actions that were followed by a high return, and lower it for a low return.

This algorithm is **REINFORCE**. The loss for each step is −log π(a | s) · G, where π(a | s) is the probability of the action and G is the return from there on.

## See it on the tea stalls

```python
import numpy as np

chances = np.array([0.4, 0.5, 0.7])
rng = np.random.default_rng(0)
scores, baseline = np.zeros(3), 0.0

for step in range(5000):
    p = np.exp(scores - scores.max())
    p /= p.sum()
    stall = rng.choice(3, p=p)
    reward = float(rng.random() < chances[stall])
    baseline += 0.01 * (reward - baseline)
    gradient = -p                       # the gradient of log p(stall) is (chosen − p)
    gradient[stall] += 1
    scores += 0.05 * (reward - baseline) * gradient

print(p.argmax(), p.max() > 0.8)    # 2 True
```

There are no values for the stalls here, only preferences that grow or shrink.

## The baseline

If every reward is positive, every action that you try is made more likely, good or bad. Learning still works on average, but it is slow and noisy. So subtract a **baseline**, such as the average return. Then the question becomes "was this better than usual?". That difference is called the **advantage**.

## REINFORCE on CartPole

```python
import gymnasium as gym
import torch
from torch import nn

def train(episodes=400, gamma=0.99, seed=0):
    torch.manual_seed(seed)
    env = gym.make("CartPole-v1")
    policy = nn.Sequential(nn.Linear(4, 64), nn.Tanh(), nn.Linear(64, 2))
    optimiser = torch.optim.Adam(policy.parameters(), lr=0.01)
    history = []
    for episode in range(episodes):
        state, _ = env.reset(seed=seed * 10_000 + episode)
        log_probs, rewards, done = [], [], False
        while not done:
            choice = torch.distributions.Categorical(logits=policy(torch.as_tensor(state)))
            action = choice.sample()
            state, reward, terminated, truncated, _ = env.step(action.item())
            log_probs.append(choice.log_prob(action))
            rewards.append(reward)
            done = terminated or truncated

        returns, g = [], 0.0
        for r in reversed(rewards):
            g = r + gamma * g
            returns.append(g)
        returns = torch.tensor(returns[::-1])
        returns = (returns - returns.mean()) / (returns.std() + 1e-8)     # a simple baseline

        loss = -(torch.stack(log_probs) * returns).sum()
        optimiser.zero_grad()
        loss.backward()
        optimiser.step()
        history.append(sum(rewards))
    return policy, history

policy, history = train()
print(np.mean(history[-50:]) > 3 * np.mean(history[:10]))    # True
```

Luck matters here too. With the seeds 0, 1 and 2, the average of our last 50 episodes was 245, 483 and 83. The third run had learned to balance for 500 steps and then became worse again.

It is shorter than DQN: no buffer and no second network. But it must throw its data away after each update, because the data came from the old policy. So it needs many more games.

## Actor and critic

REINFORCE must wait for the end of the episode, and one lucky game can mislead it. An **actor-critic** method trains two networks together:

- the **actor** chooses the actions
- the **critic** estimates V(s), and says whether the result was better than expected

**PPO** (proximal policy optimisation) is a popular actor-critic method. It limits how far the policy may change in one update, so that one bad batch can't destroy it. It is often the first method that people try. PPO and its relatives have also been used to train chatbots from human preferences (**RLHF**): people compare answers, a model learns to predict what they prefer, and that becomes the reward.

That reward is only a guess about what people like. A chatbot trained on approval can learn to flatter.

## Which method?

| | DQN | REINFORCE | PPO |
|---|---|---|---|
| Learns | Values | A policy | A policy and values |
| Actions | A few separate ones | Any | Any |
| Uses old data | Yes | No | Only very recent data |
| Stable | Medium | Low | Better |

## Practice

1. An action had probability 0.2 and an advantage of −3. What does the update do?
2. Remove the line with the baseline. Compare three seeds.
3. For "turn the wheel by x degrees", what could the policy network give out?

*Answers: 1. It makes this action less likely in that state. 3. The mean and the spread of a normal distribution, from which you draw x.*

@lesson Training an agent in Gymnasium | 45
# Training an agent in Gymnasium

**Gymnasium** gives all environments the same shape: `reset` and `step`. If you write your problem in this shape, every RL library can work on it. In this project you build your own.

## The problem

A junction has two roads. In each step, a car arrives on road A with probability 0.3 and on road B with probability 0.5. The road with green lets up to two cars pass. Changing the light costs one step in which nobody drives. The reward is minus the number of waiting cars.

```python
import gymnasium as gym
import numpy as np
from gymnasium import spaces

class Junction(gym.Env):
    LIMIT = 10                                     # count at most 10 cars per road

    def __init__(self):
        self.observation_space = spaces.MultiDiscrete([self.LIMIT + 1, self.LIMIT + 1, 2])
        self.action_space = spaces.Discrete(2)     # 0: keep the light, 1: change it

    def _state(self):
        return np.array([*self.cars, self.green])

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        self.cars, self.green, self.time = [0, 0], 0, 0
        return self._state(), {}

    def step(self, action):
        if action == 1:
            self.green = 1 - self.green
        else:
            self.cars[self.green] = max(0, self.cars[self.green] - 2)
        for road, chance in enumerate([0.3, 0.5]):
            if self.np_random.random() < chance:
                self.cars[road] = min(self.LIMIT, self.cars[road] + 1)
        self.time += 1
        return self._state(), -float(sum(self.cars)), False, self.time >= 100, {}
```

Details that matter:

- Use `self.np_random` for chance, so that a seed repeats the same run.
- Traffic has no natural end, so `terminated` is always `False`. After 100 steps we stop with `truncated`.
- Let Gymnasium look for mistakes:

```python
from gymnasium.utils.env_checker import check_env

check_env(Junction())        # raises an error if something is wrong
```

## Baselines first

What do simple rules achieve?

```python
def evaluate(policy, episodes=200):
    env, totals = Junction(), []
    for i in range(episodes):
        state, _ = env.reset(seed=50_000 + i)
        done, total, t = False, 0, 0
        while not done:
            state, reward, terminated, truncated, _ = env.step(policy(state, t))
            done, total, t = terminated or truncated, total + reward, t + 1
        totals.append(total)
    return round(float(np.mean(totals)))

print("never change  ", evaluate(lambda s, t: 0))
print("every 5 steps ", evaluate(lambda s, t: int(t % 5 == 4)))
print("longer queue  ", evaluate(lambda s, t: int(s[1 - s[2]] > s[s[2]] + 2)))
```

```text
never change   -925
every 5 steps  -270
longer queue   -255
```

An agent that can't beat the third rule isn't worth installing.

## Train

There are only 11 × 11 × 2 = 242 states, so a table is enough. Always start with the simplest method that can work.

```python
def train(episodes=3000, alpha=0.1, gamma=0.95, seed=0):
    env, rng = Junction(), np.random.default_rng(seed)
    Q = np.zeros((11, 11, 2, 2))
    for episode in range(episodes):
        epsilon = max(0.05, 1 - episode / 1500)
        state, _ = env.reset(seed=episode)
        done = False
        while not done:
            s = tuple(state)
            action = int(rng.integers(2)) if rng.random() < epsilon else int(Q[s].argmax())
            state, reward, terminated, truncated, _ = env.step(action)
            target = reward + (0 if terminated else gamma * Q[tuple(state)].max())
            Q[s][action] += alpha * (target - Q[s][action])
            done = terminated or truncated
    return Q

Q = train()
learned = evaluate(lambda s, t: int(Q[tuple(s)].argmax()))
print(learned > evaluate(lambda s, t: int(s[1 - s[2]] > s[s[2]] + 2)))    # True
```

## Look at what it learned

A number isn't enough. Print the policy and ask whether it makes sense:

```python
print("Road A is green. 1 = change to B")
print(Q[:4, :6, 0].argmax(axis=-1))      # rows: cars on A, columns: cars on B
```

Look for strange cells. States that the agent rarely visited have nearly random values, and could be dangerous in real life.

## Larger problems

For many states or continuous numbers, use a tested library such as **Stable-Baselines3** and not your own deep RL code:

```python
from stable_baselines3 import PPO        # pip install stable-baselines3

model = PPO("MlpPolicy", Junction(), seed=0)
model.learn(total_timesteps=100_000)
```

## From the simulator to the street

Our junction has no pedestrians, no rickshaws, no ambulances and no rain. The agent learned our simulator, and not a city. Before real use you would need:

- a simulator that is checked against real counts, and training with many variations of it
- hard safety rules outside the agent, such as a minimum green time for people who cross
- a test where the agent only recommends and people decide
- someone who is responsible, and a switch back to the old system
- fairness: does the agent keep the small road waiting forever?

## Report your result

State the reward, the environment, the number of steps and seeds, the baselines and the average with its spread. Show failures too.

## Practice

1. Train with five seeds. How much do the results differ?
2. Reward `-max(self.cars)` instead of the sum. How does the policy change?
3. Add a rule: the light must stay for at least 3 steps. What must you add to the state?

*Answer to 3: the time since the last change. Without it the state isn't Markov, because the agent can't know whether it may change.*

## What's next

Build one small environment from your own life, such as a canteen queue or a study plan, and beat a simple rule in it. Then continue with **Building AI Agents**, where the agent is a language model that uses tools.
