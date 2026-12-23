@module Module 1 · Linear algebra
@lesson Vectors and the dot product | 25
# Vectors and the dot product

To a machine learning model, everything is numbers: a house is (size, rooms, distance to the bus stop), a word is a list of 300 numbers, a small photo is thousands. A list of numbers in a fixed order is a **vector**.

> **a** = (3, 4)

You can picture a vector with two numbers as an arrow from the origin to the point (3, 4). With 300 numbers you can't draw it, but all the rules below stay the same.

## Adding and scaling

- Add matching parts: (3, 4) + (1, 2) = (4, 6). Put the second arrow at the tip of the first.
- Multiply every part by a number: 2 × (3, 4) = (6, 8). The arrow keeps its direction and doubles its length.

```python
import numpy as np

a = np.array([3, 4])
b = np.array([1, 2])
a + b                           # array([4, 6])
2 * a                           # array([6, 8])
```

## Length

By Pythagoras, the length (or **norm**) of **a** is

> ‖a‖ = √(3² + 4²) = √25 = 5

```python
np.linalg.norm(a)               # 5.0
np.linalg.norm(a - b)           # 2.8284271247461903
```

The norm of a difference is the **distance** between two points. That is how a model such as k-nearest neighbours finds "similar" examples.

## The dot product

Multiply matching parts and add:

> a · b = 3×1 + 4×2 = 11

```python
a @ b                           # 11
```

**It is a weighted sum.** Suppose rent depends on size, rooms and distance:

```python
flat = np.array([900, 3, 2])           # square feet, rooms, km to the bus stop
weights = np.array([12, 1500, -800])   # taka per unit of each (invented numbers)
flat @ weights                  # 13700
```

10,800 + 4,500 − 1,600 = 13,700 taka. A linear regression model *is* this dot product plus a constant. Training means finding good weights.

**It also measures direction.** For an angle θ between two vectors:

> a · b = ‖a‖ ‖b‖ cos θ

| a · b | Meaning |
|---|---|
| positive | they point roughly the same way |
| zero | they are perpendicular |
| negative | they point roughly in opposite directions |

## Cosine similarity

Divide by the lengths and only the angle is left:

```python
def cosine(a, b):
    return a @ b / (np.linalg.norm(a) * np.linalg.norm(b))

round(cosine(a, b), 3)          # 0.984
cosine(np.array([1, 0]), np.array([0, 5]))   # 0.0
round(cosine(a, 10 * a), 3)     # 1.0
```

The last line shows why this is popular for text: a long and a short document about the same topic point the same way, even though their lengths differ.

## Practice

1. For **u** = (2, −1, 3) and **v** = (4, 0, −2), find **u** + **v**, **u** · **v** and ‖**u**‖ by hand, then check with NumPy.
2. Find a non-zero vector perpendicular to (3, 4).
3. Two students rate three subjects from −1 to 1: (1, 0.5, −1) and (0.8, 0.6, −0.9). Are their tastes similar? Calculate the cosine.

*Answers: (1) (6, −1, 1), 2 and √14 ≈ 3.74. (2) (4, −3), for example. (3) Yes, about 0.99.*

@lesson Matrices and transformations | 25
# Matrices and transformations

A **matrix** is a table of numbers with rows and columns. A dataset of 100 students with 3 marks each is a 100 × 3 matrix. We write "rows × columns", always in that order.

## Matrix times vector

Take the dot product of each **row** with the vector:

> [ 1 2 ; 3 4 ] times (5, 6) = (1×5 + 2×6, 3×5 + 4×6) = (17, 39)

```python
import numpy as np

A = np.array([[1, 2],
              [3, 4]])
x = np.array([5, 6])
A @ x                           # array([17, 39])
```

With a data matrix **X** and a vector of weights **w**, `X @ w` gives the prediction for **every** row at once.

## Matrix times matrix

Each entry of **AB** is (a row of A) · (a column of B). The inner sizes must match, and the outer sizes give the result:

> (2 × **3**) times (**3** × 4) → 2 × 4

```python
B = np.array([[0, 1],
              [1, 0]])
A @ B                           # array([[2, 1], [4, 3]])
B @ A                           # array([[3, 4], [1, 2]])
```

The two results differ: **order matters**. AB ≠ BA in general.

Be careful with `A * B` in NumPy. It multiplies matching entries, which is a different operation.

## A matrix is a machine that moves space

Multiplying by a 2 × 2 matrix moves every point of the plane:

| Matrix | What it does |
|---|---|
| [ 2 0 ; 0 2 ] | doubles every length |
| [ 1 0 ; 0 −1 ] | reflects in the x-axis |
| [ 0 −1 ; 1 0 ] | rotates by 90° anticlockwise |
| [ 1 0 ; 0 1 ] | nothing: the **identity** matrix, I |

The columns tell you where the arrows (1, 0) and (0, 1) land. Check it with the rotation:

```python
R = np.array([[0, -1],
              [1,  0]])
R @ np.array([1, 0])            # array([0, 1])
R @ np.array([0, 1])            # array([-1,  0])
R @ R @ R @ R                   # array([[1, 0], [0, 1]])
```

Four quarter turns bring you back to the start. Multiplying matrices means doing one transformation after another, and the one on the **right** happens first.

## Where this appears in a neural network

One layer takes an input vector **x**, multiplies it by a weight matrix **W**, adds a **bias** vector **b** and applies a simple non-linear function:

> output = f(Wx + b)

A layer with 784 inputs and 128 outputs has a 128 × 784 matrix: 100,352 weights, plus 128 biases. "Training" means adjusting those numbers.

## Transpose

**Aᵀ** swaps rows and columns: a 2 × 3 matrix becomes 3 × 2. For a data matrix with centred columns, XᵀX measures how the features vary together. You will meet it in the next lesson.

```python
M = np.array([[1, 2, 3],
              [4, 5, 6]])
M.T                             # array([[1, 4], [2, 5], [3, 6]])
(M @ M.T).shape, (M.T @ M).shape   # ((2, 2), (3, 3))
```

## Practice

1. Can you multiply a 3 × 2 matrix by a 3 × 2 matrix? What if you transpose the first one? What is the shape?
2. Which matrix reflects points in the y-axis? Test it on (3, 1).
3. A layer has 10 inputs and 4 outputs, with biases. How many numbers does it learn?

*Answers: (1) No. Yes: 2 × 2. (2) [ −1 0 ; 0 1 ], giving (−3, 1). (3) 44.*

@lesson Solving systems with matrices | 25
# Solving systems with matrices

Two pens and one notebook cost 70 taka. One pen and three notebooks cost 110 taka. How much is each?

> 2p + n = 70
> p + 3n = 110

In matrix form this is **Ax = b**, with A = [ 2 1 ; 1 3 ], x = (p, n) and b = (70, 110).

## Solve it by hand

From the first equation, n = 70 − 2p. Put it into the second:

> p + 3(70 − 2p) = 110 → 210 − 5p = 110 → p = 20, n = 30

## Solve it with NumPy

```python
import numpy as np

A = np.array([[2, 1],
              [1, 3]])
b = np.array([70, 110])
x = np.linalg.solve(A, b)
x                               # array([20., 30.])
np.allclose(A @ x, b)           # True
```

Always check by putting the answer back.

## The inverse

If some matrix A⁻¹ undoes A, so that A⁻¹A = I, then x = A⁻¹b. For a 2 × 2 matrix:

> the inverse of [ a b ; c d ] is 1/(ad − bc) × [ d −b ; −c a ]

The number **ad − bc** is the **determinant**. For our A it is 2×3 − 1×1 = 5.

```python
round(np.linalg.det(A), 6)      # 5.0
np.linalg.inv(A)                # array([[ 0.6, -0.2], [-0.2,  0.4]])
```

(`np.linalg` often returns values like `4.999999999999999` because computers round decimals. That is why we round.)

In code, prefer `solve` to `inv`: it is faster and more accurate.

## When there is no single answer

If the determinant is 0, the matrix has no inverse. Then the equations either say the same thing twice (endless solutions) or contradict each other (none):

> p + n = 50 and 2p + 2n = 100: the second adds nothing new

```python
S = np.array([[1, 1], [2, 2]])
np.linalg.matrix_rank(S)        # 1
```

The **rank** counts the rows that say something independent. In machine learning this happens when one feature repeats another, such as height in cm and height in inches. The model can't tell which one deserves the weight.

## Too many equations: least squares

Real data has more equations than unknowns. Five students studied 1 to 5 hours and scored 52, 58, 61, 69 and 75. No straight line passes through all five points, so we look for the line *y = wx + c* with the smallest sum of **squared errors**.

Put the hours in one column and 1s in another, for the constant:

```python
hours = np.array([1, 2, 3, 4, 5])
marks = np.array([52, 58, 61, 69, 75])
X = np.column_stack([hours, np.ones(5)])

w, c = np.linalg.lstsq(X, marks, rcond=None)[0]
round(w, 2), round(c, 2)        # (5.7, 45.9)
```

The best line is marks = 5.7 × hours + 45.9. The answer comes from solving the **normal equations**, XᵀX w = Xᵀy, which is a square system again:

```python
np.linalg.solve(X.T @ X, X.T @ marks).round(2)    # array([ 5.7, 45.9])
```

You have just done linear regression without a machine learning library.

## Practice

1. Solve 3x + 2y = 16 and x − y = 2 by hand and with `solve`.
2. For which value of k does [ 1 2 ; 3 k ] have no inverse?
3. Use the line above to predict the mark after 6 hours. Why would you not trust it for 20 hours?

*Answers: (1) x = 4, y = 2. (2) k = 6. (3) 80.1. After 20 hours it predicts 159.9, which is impossible: the line only describes the range we measured.*

@module Module 2 · Calculus
@lesson Functions and slopes | 20
# Functions and slopes

A **function** is a rule that turns an input into exactly one output: f(x) = x² turns 3 into 9. A trained model is a function too. It has more inputs and a longer rule.

## The loss is also a function

To train a model we measure how wrong it is. Suppose a model predicts *y = w·x*, and we have a single example: x = 2, y = 10. The squared error depends on **w**:

> L(w) = (2w − 10)²

| w | Prediction | L(w) |
|---|---|---|
| 0 | 0 | 100 |
| 3 | 6 | 16 |
| 5 | 10 | **0** |
| 6 | 12 | 4 |

Training means walking along this curve to its lowest point. To know which way is down, we need the **slope**.

## Slope of a line

> slope = change in y ÷ change in x

A line through (1, 3) and (4, 9) has slope (9 − 3) ÷ (4 − 1) = 2. For each step to the right it goes up by 2. A negative slope goes down, and a slope of zero is flat.

## Slope of a curve

A curve has a different slope at every point. Take f(x) = x² at x = 3 and measure the slope over a small step h:

> ( f(3 + h) − f(3) ) ÷ h

```python
def f(x):
    return x ** 2

for h in [1, 0.1, 0.01, 0.001]:
    print(h, round((f(3 + h) - f(3)) / h, 4))
```

```text
1 7.0
0.1 6.1
0.01 6.01
0.001 6.001
```

As h shrinks, the slope gets closer and closer to **6**. This value is the **derivative** of f at 3, written f′(3) or df/dx.

You can see why with algebra: ((3 + h)² − 9) ÷ h = (6h + h²) ÷ h = 6 + h, and when h goes to 0, only 6 is left.

## What the derivative tells you

| Derivative | The function is | To go down, move |
|---|---|---|
| positive | rising | left (decrease x) |
| negative | falling | right (increase x) |
| zero | flat: perhaps a minimum, a maximum, or a level stretch | |

For the loss above, the slope at w = 3 is negative (−16), so we should **increase** w. At w = 6 it is positive (8), so we should decrease it. In both cases we move **against** the derivative. That sentence is the whole idea of gradient descent.

## A better numerical slope

Stepping both ways gives a more accurate result:

```python
def slope(f, x, h=1e-5):
    return (f(x + h) - f(x - h)) / (2 * h)

L = lambda w: (2 * w - 10) ** 2
round(slope(L, 3), 4), round(slope(L, 6), 4), round(slope(L, 5), 4)   # (-16.0, 8.0, 0.0)
```

Programmers use this to check derivatives they worked out by hand.

## Practice

1. Find the slope of the line through (2, 7) and (6, −1).
2. Use `slope` to estimate the derivative of x³ at x = 2.
3. The loss has a derivative of −0.5 at the current weight. Should you increase or decrease the weight?

*Answers: (1) −2. (2) 12. (3) Increase it.*

@lesson Derivatives and the chain rule | 25
# Derivatives and the chain rule

You don't need to shrink h every time. A few rules give you the derivative of almost any formula.

## The rules

| Function | Derivative | Example |
|---|---|---|
| constant c | 0 | 7 → 0 |
| xⁿ | n·xⁿ⁻¹ | x³ → 3x² |
| c·f(x) | c·f′(x) | 5x² → 10x |
| f(x) + g(x) | f′(x) + g′(x) | x² + 3x → 2x + 3 |
| f(x)·g(x) | f′g + fg′ | |
| eˣ | eˣ | |
| ln x | 1/x | for x > 0 |

**Example:** f(x) = 4x³ − 5x + 2 gives f′(x) = 12x² − 5. At x = 1 the slope is 7.

## Finding a minimum

At the bottom of a smooth valley the slope is zero. For f(x) = x² − 6x + 11:

> f′(x) = 2x − 6 = 0 → x = 3, and f(3) = 2

To the left of 3 the slope is negative and to the right it is positive, so 3 is a minimum and not a maximum.

## The chain rule

Most useful functions are functions inside functions. Take y = (2w − 10)². Give the inside a name:

> u = 2w − 10 and y = u²

The **chain rule** multiplies the two rates of change:

> dy/dw = dy/du × du/dw = 2u × 2 = 4(2w − 10)

At w = 3 that is 4 × (−4) = −16, as we measured in the last lesson.

It makes sense: if u changes twice as fast as w, and y changes 2u times as fast as u, then y changes 2 × 2u times as fast as w.

## The sigmoid

The **sigmoid** squeezes any number into the range between 0 and 1, so it can act as a probability:

> σ(z) = 1 / (1 + e⁻ᶻ) and σ′(z) = σ(z)(1 − σ(z))

```python
import numpy as np

def sigmoid(z):
    return 1 / (1 + np.exp(-z))

def d_sigmoid(z):
    s = sigmoid(z)
    return s * (1 - s)

sigmoid(0), d_sigmoid(0)        # (0.5, 0.25)
round(d_sigmoid(6), 4)          # 0.0025
```

The slope is never more than 0.25, and far from zero it almost disappears. In a deep network the chain rule multiplies many such small numbers together, so the early layers hardly learn. This is the **vanishing gradient** problem, and one reason why modern networks prefer ReLU.

## Backpropagation is the chain rule

A tiny network with one neuron: z = wx + b, p = σ(z), and the loss L = (p − y)².

> dL/dw = dL/dp × dp/dz × dz/dw = 2(p − y) × p(1 − p) × x

```python
x, y = 1.5, 1.0
w, b = 0.2, 0.1

p = sigmoid(w * x + b)                         # forward pass
grad_w = 2 * (p - y) * p * (1 - p) * x         # backward pass

h = 1e-6                                       # check with a numerical slope
loss = lambda w: (sigmoid(w * x + b) - y) ** 2
numeric = (loss(w + h) - loss(w - h)) / (2 * h)
round(grad_w, 5), round(numeric, 5)            # (-0.28926, -0.28926)
```

Libraries such as PyTorch do exactly this for millions of weights. They store each step of the forward pass, then multiply the derivatives from the end back to the start.

## Practice

1. Differentiate 3x⁴ − 2x² + 9.
2. Use the chain rule on (5x + 1)³.
3. Find the minimum of x² + 4x + 7.

*Answers: (1) 12x³ − 4x. (2) 15(5x + 1)². (3) At x = −2, where the value is 3.*

@lesson Gradients in many dimensions | 25
# Gradients in many dimensions

Real models have many weights, so the loss is a function of many variables. We ask the same question for each of them: *if I change only this one, how does the loss change?*

## Partial derivatives

For f(x, y) = x² + 3y², change x and hold y still (treat it as a constant):

> ∂f/∂x = 2x and ∂f/∂y = 6y

The curly ∂ means "partial": the other variables don't move.

## The gradient

Collect the partial derivatives in a vector:

> ∇f(x, y) = (2x, 6y), so at the point (2, 1): ∇f = (4, 6)

The gradient points in the direction where f **rises fastest**, and its length says how steep that is. The opposite direction, −∇f, goes down fastest.

Imagine standing on a hill in thick fog. You can't see the valley, but you can feel the slope under your feet. Take a small step downhill, feel again, and repeat. That is **gradient descent**:

> new point = old point − η × gradient

η (eta) is the **learning rate**: the size of the step.

```python
import numpy as np

def grad(p):
    x, y = p
    return np.array([2 * x, 6 * y])

p = np.array([2.0, 1.0])
for step in range(30):
    p = p - 0.1 * grad(p)
p.round(3)                      # array([0.002, 0.   ])
```

The minimum of f is at (0, 0), and we nearly reached it.

## The learning rate matters

```python
def run(eta, steps=30):
    p = np.array([2.0, 1.0])
    for _ in range(steps):
        p = p - eta * grad(p)
    return np.abs(p).max()

round(run(0.001), 2)            # 1.88
run(0.1) < 0.01                 # True
run(0.4) > 1000                 # True
```

With 0.001 we have hardly moved. With 0.4 each step jumps across the valley and lands higher on the other side, so the values explode. If your training loss becomes `nan`, try a smaller learning rate first.

## Training a line with gradient descent

For predictions ŷ = wx + c and the mean squared error, the partial derivatives are:

> ∂L/∂w = mean of 2(ŷ − y)x and ∂L/∂c = mean of 2(ŷ − y)

We use the study data from Module 1:

```python
x = np.array([1, 2, 3, 4, 5])
y = np.array([52, 58, 61, 69, 75])
w = c = 0.0

for step in range(5000):
    error = w * x + c - y
    w -= 0.02 * 2 * (error * x).mean()
    c -= 0.02 * 2 * error.mean()

round(w, 2), round(c, 2)        # (5.7, 45.9)
```

It gives the same line as least squares. For this small problem the exact method is quicker. For a network with millions of weights there is no exact formula, but gradient descent still works.

## The landscape isn't always a bowl

- **Local minimum**: lower than everything nearby, but not the lowest of all.
- **Saddle point**: downhill in one direction, uphill in another, with a gradient of zero.
- **Narrow valleys**: steps bounce from side to side. Scaling your features to similar ranges makes the valley rounder and training faster.

Neural networks have all of these. In practice, methods such as momentum and Adam still find good solutions, though not always the best possible one.

## Practice

1. Find the gradient of f(x, y) = x²y + 5y at (1, 2).
2. From (4, 0), take one gradient descent step on f(x, y) = x² + 3y² with η = 0.25. Where are you?
3. Multiply `x` in the training code by 100 and run it again. What happens, and why?

*Answers: (1) (2xy, x² + 5) = (4, 6). (2) (2, 0). (3) The values explode: the gradient for w is now far larger, so the same learning rate is too big.*

@module Module 3 · Probability and statistics
@lesson Random events and distributions | 25
# Random events and distributions

A weather app says "70% chance of rain". A classifier says "92% spam". Models speak the language of probability because the world is uncertain and data is noisy.

## The basic rules

- 0 ≤ P(A) ≤ 1, and the probabilities of all possible outcomes add up to 1.
- P(not A) = 1 − P(A).
- P(A or B) = P(A) + P(B) − P(A and B). We subtract the overlap because it was counted twice.
- If A and B are **independent**: P(A and B) = P(A) × P(B).

**Example.** The chance that a phone order arrives late is 0.1. For three independent orders, the chance that at least one is late:

> 1 − P(none late) = 1 − 0.9³ = 1 − 0.729 = 0.271

"At least one" is almost always easier through its opposite.

## Random variables

A **random variable** is a number that depends on chance, such as the total of two dice. Its **distribution** says how likely each value is.

```python
from collections import Counter
from itertools import product

totals = Counter(a + b for a, b in product(range(1, 7), repeat=2))
totals[7], totals[2], sum(totals.values())    # (6, 1, 36)
```

So P(7) = 6/36 = 1/6 and P(2) = 1/36.

## Expected value

The **expected value** is the average over a very long run: multiply each value by its probability and add. For one die:

> E = 1×1/6 + 2×1/6 + … + 6×1/6 = 3.5

You can never roll 3.5. It is the long-run average.

A lottery ticket costs ৳20 and wins ৳1,000 with probability 0.01. The expected win is 1,000 × 0.01 = ৳10, so on average you **lose ৳10** on each ticket.

## The binomial distribution

Repeat an independent yes/no trial n times, with a chance p of success each time. The probability of exactly k successes is:

> P(k) = C(n, k) · pᵏ · (1 − p)ⁿ⁻ᵏ

**Example.** A multiple-choice test has 10 questions with 4 options each. If you guess every answer, what is the chance of getting 5 or more right?

```python
from math import comb

p = sum(comb(10, k) * 0.25**k * 0.75**(10 - k) for k in range(5, 11))
round(p, 3)                     # 0.078
```

About 8%.

## Simulation

When a formula is hard to find, simulate:

```python
import numpy as np

rng = np.random.default_rng(0)
right = rng.binomial(n=10, p=0.25, size=100_000)
abs((right >= 5).mean() - p) < 0.005    # True
```

A fixed **seed** (the 0) makes the random numbers repeatable, so other people can check your result.

## Continuous values

A height can be 160.0 cm, 160.01 cm or anything between, so the chance of any *exact* value is 0. We ask about ranges instead: P(155 < height < 165) is the **area** under a curve called the density.

## Practice

1. Two dice are rolled. What is the probability that the total is 10 or more?
2. A sensor fails on any day with probability 0.02. What is the chance of at least one failure in 30 days?
3. Simulate 10,000 rolls of two dice and compare the share of 7s with 1/6.

*Answers: (1) 6/36 = 1/6. (2) 1 − 0.98³⁰ ≈ 0.455.*

@lesson Mean, variance and the normal curve | 25
# Mean, variance and the normal curve

## Variance and standard deviation

The mean gives the centre. The **variance** says how far values lie from it: the average **squared** distance from the mean. Its square root is the **standard deviation (SD)**, in the same unit as the data.

For 4, 6, 8, 10, 12 the mean is 8:

> squared distances: 16, 4, 0, 4, 16. Their mean is 40 ÷ 5 = 8. SD = √8 ≈ 2.83

```python
import numpy as np

x = np.array([4, 6, 8, 10, 12])
x.mean(), x.var()               # (8.0, 8.0)
round(x.std(), 2)               # 2.83
round(x.std(ddof=1), 2)         # 3.16
```

**Why two answers?** If the data is a **sample** and you want to estimate the spread of the whole population, divide by n − 1 instead of n. NumPy divides by n unless you say `ddof=1`. pandas uses n − 1 by default. With thousands of values the difference hardly matters.

## The normal distribution

Many measurements pile up around the middle and thin out evenly on both sides, in a bell shape: the **normal distribution**. Two numbers describe it: the mean μ and the standard deviation σ.

| Within | Share of values |
|---|---|
| μ ± 1σ | about 68% |
| μ ± 2σ | about 95% |
| μ ± 3σ | about 99.7% |

**Example.** Marks are roughly normal with a mean of 60 and an SD of 10. About 95% of students score between 40 and 80, and about 2.5% score above 80.

```python
rng = np.random.default_rng(1)
marks = rng.normal(60, 10, 100_000)
round(((marks > 50) & (marks < 70)).mean(), 2)    # 0.68
round(((marks > 40) & (marks < 80)).mean(), 3)    # 0.955
```

Not everything is normal. Incomes and house prices have a long tail to the right. Draw a histogram before you assume a bell curve.

## z-scores

A **z-score** says how many standard deviations a value is from the mean:

> z = (x − μ) ÷ σ

You scored 72 in Physics (mean 60, SD 8) and 80 in English (mean 75, SD 10). Which is better compared with the class?

- Physics: (72 − 60) ÷ 8 = **1.5**
- English: (80 − 75) ÷ 10 = **0.5**

Physics. In machine learning the same step is called **standardisation**. It puts features such as age and income on the same scale, so that none dominates only because its numbers are bigger.

## Why averages are trustworthy

Take many samples and look at their **means**. They form a bell shape around the true mean, even when the data itself isn't bell-shaped. This is the **central limit theorem**. The spread of those means is the **standard error**:

> SE = σ ÷ √n

```python
data = rng.exponential(scale=10, size=1_000_000)      # strongly skewed; mean 10, SD 10
means = rng.choice(data, size=(5_000, 100)).mean(axis=1)
abs(means.mean() - 10) < 0.1    # True
abs(means.std() - 1.0) < 0.05   # True
```

With n = 100 the standard error is 10 ÷ √100 = 1. To halve the error, you need **four** times as much data.

## Practice

1. Find the mean, variance (dividing by n) and SD of 2, 4, 4, 4, 5, 5, 7, 9.
2. Bags of rice have a mean weight of 50 kg and an SD of 0.4 kg, and are roughly normal. Between which weights do about 95% of them lie?
3. A survey of 400 people has a standard error of 2. How many people do you need for a standard error of 1?

*Answers: (1) 5, 4 and 2. (2) 49.2 to 50.8 kg. (3) 1,600.*

@lesson Bayes' rule | 25
# Bayes' rule

You test positive for a rare disease. The test is 99% accurate. Should you panic? Almost everyone's first guess is wrong, and Bayes' rule shows why.

## Conditional probability

P(A | B) means "the probability of A, **given that** B is true":

> P(A | B) = P(A and B) ÷ P(B)

The order matters. P(cloudy | raining) is close to 1. P(raining | cloudy) is much lower. Mixing the two up is one of the most common mistakes in statistics.

## The disease example

- 1 person in 1,000 has the disease: P(D) = 0.001.
- If you have it, the test is positive 99% of the time.
- If you don't, it is still positive 1% of the time (a false alarm).

Imagine **100,000** people:

| | Positive | Negative | Total |
|---|---|---|---|
| Have the disease | 99 | 1 | 100 |
| Don't have it | 999 | 98,901 | 99,900 |
| **Total** | **1,098** | 98,902 | 100,000 |

Of the 1,098 people with a positive result, only 99 are ill:

> P(D | positive) = 99 ÷ 1,098 ≈ **9%**

The healthy group is so large that even 1% of it produces far more positives than the small ill group does. (Real test results need a doctor. This example is only about the arithmetic.)

## The rule

> P(H | E) = P(E | H) × P(H) ÷ P(E)

- **Prior** P(H): what you believed before.
- **Likelihood** P(E | H): how well the hypothesis explains the evidence.
- **Posterior** P(H | E): what you should believe now.

```python
def posterior(prior, true_pos, false_pos):
    evidence = true_pos * prior + false_pos * (1 - prior)
    return true_pos * prior / evidence

round(posterior(0.001, 0.99, 0.01), 3)    # 0.09
```

## Learning from more evidence

After one positive result, your new prior is 9%. A second, independent test is also positive:

```python
p = posterior(0.001, 0.99, 0.01)
p = posterior(p, 0.99, 0.01)
round(p, 3)                     # 0.908
```

Yesterday's posterior becomes today's prior. Evidence adds up step by step.

## A spam filter

**Naive Bayes** classifies text with this rule. Suppose 40% of messages are spam. The word "prize" appears in 20% of spam and in 1% of normal messages:

```python
round(posterior(0.4, 0.20, 0.01), 2)    # 0.93
```

One word moves the probability from 40% to 93%. The full algorithm multiplies the evidence of all the words, pretending that they are independent. That is what "naive" means. It isn't true, but it often works surprisingly well.

## Why it matters for your models

If only 1 transaction in 1,000 is fraud, a detector with "99% accuracy" can still be wrong for most of its alarms. When classes are rare, look at **precision** (how many alarms are real) and **recall** (how many real cases you catch), not only accuracy.

## Practice

1. In the disease example, change the prior to 10%, as for people with clear symptoms. What is P(D | positive)?
2. Factory A makes 70% of all bulbs and 1% of them fail. Factory B makes 30% and 4% fail. A bulb fails. What is the chance that it came from B?
3. "Most accidents happen within 5 km of home, so driving near home is dangerous." What is missing from this argument?

*Answers: (1) About 0.917. (2) 0.012 ÷ 0.019 ≈ 0.63. (3) Most driving also happens near home. You need the accident rate per km driven.*

@lesson Correlation is not causation | 25
# Correlation is not causation

## Measuring correlation

The **correlation coefficient** r measures how closely two variables follow a **straight line**, from −1 to 1.

| r | Meaning |
|---|---|
| close to 1 | they rise together |
| close to 0 | no **linear** relationship |
| close to −1 | one rises as the other falls |

```python
import numpy as np

hours = np.array([1, 2, 3, 4, 5])
marks = np.array([52, 58, 61, 69, 75])
round(np.corrcoef(hours, marks)[0, 1], 3)    # 0.992
```

## Zero doesn't mean unrelated

```python
x = np.arange(-5, 6)
y = x ** 2
abs(np.corrcoef(x, y)[0, 1]) < 1e-9     # True
```

Here y depends completely on x, but the relationship is a curve and not a line, so r = 0. Always draw a scatter plot.

## Why two things move together

Suppose A and B are correlated. There are several possible reasons:

1. **A causes B.**
2. **B causes A.** Towns with more police have more crime, perhaps because police are sent where the crime is.
3. **Something else causes both** (a **confounder**). Ice cream sales and drowning both rise in hot weather.
4. **Selection.** You only looked at a special group. A coaching centre that accepts only top students will have good results whatever it teaches.
5. **Chance.** Compare thousands of pairs of variables and some will match closely by luck.

## A confounder in code

Temperature drives both variables. Neither affects the other:

```python
rng = np.random.default_rng(3)
temp = rng.normal(30, 4, 2000)
ice_cream = 10 * temp + rng.normal(0, 25, 2000)
swimmers = 5 * temp + rng.normal(0, 12, 2000)

r = np.corrcoef(ice_cream, swimmers)[0, 1]
r > 0.6                         # True

same_temp = (temp > 29.5) & (temp < 30.5)
r2 = np.corrcoef(ice_cream[same_temp], swimmers[same_temp])[0, 1]
abs(r2) < 0.2                   # True
```

Among days with nearly the same temperature, the correlation almost disappears. Comparing like with like in this way is called **controlling for** a variable. It works only for the confounders you have thought of and measured.

## How to find out about causes

The best tool is a **randomised experiment**. Give a new study app to half of the students, **chosen at random**. Because chance decided who gets it, the two groups are alike on average in everything else: motivation, income, sleep. If their results then differ by more than chance would explain, the app is the likely reason. Medicine calls this a randomised controlled trial, and websites call it an **A/B test**.

Sometimes an experiment is impossible or wrong: you can't make people smoke. Then researchers combine many kinds of evidence and state their assumptions clearly.

## What this means for machine learning

A model finds correlations, not causes. That is enough for prediction as long as the world stays the same. It isn't enough to decide what to **change**:

- A model may learn that students with more library visits get better marks. Forcing everyone to swipe a library card won't raise marks.
- A model trained in one hospital may use the type of X-ray machine as a clue, and fail in the next hospital.

Before you act on a model, ask: *if we changed this variable, would the outcome really change?*

## Practice

1. Villages with more storks have more births. Suggest a confounder.
2. Find r for x = 1, 2, 3, 4 and y = 8, 6, 4, 2 without a computer.
3. Design an experiment to test whether music helps students to study. Who gets what, and how do you decide? What do you measure?

*Answers: (1) Size: larger villages have more roofs for storks and more families. (2) −1, a perfect falling line.*

## What's next

You now have the maths behind **Machine Learning: Regression & Classification**. After that, **Intro to Deep Learning & NLP** uses the chain rule and gradients on every page.
