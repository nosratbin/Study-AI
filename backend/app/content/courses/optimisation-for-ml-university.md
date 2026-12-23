@module Module 1 · Foundations
@lesson Loss functions | 35
# Loss functions

Training a model means: choose the parameters so that a number, the **loss**, becomes as small as possible. The loss is the only thing that the optimiser sees. If it measures the wrong thing, you get a model that is very good at the wrong thing.

## The set-up

A model $f_\theta$ makes a prediction for each input. The loss $\ell$ compares it with the truth, and we average over the data:

$$L(\theta) = \frac{1}{n}\sum_{i=1}^{n} \ell\big(f_\theta(x_i),\, y_i\big)$$

We look for the $\theta$ with the smallest $L(\theta)$. This is called **empirical risk minimisation**: "empirical", because we use the data that we have and not the whole world.

## Regression: MSE and MAE

```python
import numpy as np

y = np.array([3.0, 5.0, 8.0])
p = np.array([2.5, 5.5, 10.0])
print(np.mean((y - p) ** 2))       # 1.5
print(np.mean(np.abs(y - p)))      # 1.0
```

The **mean squared error** punishes large errors much more. The **mean absolute error** counts every unit equally. This has a surprising consequence. Which single number describes a list best?

```python
y = np.array([10.0, 11.0, 12.0, 13.0, 60.0])
c = np.linspace(0, 70, 7001)
mse = [np.mean((y - k) ** 2) for k in c]
mae = [np.mean(np.abs(y - k)) for k in c]
print(round(c[np.argmin(mse)], 2))    # 21.2
print(round(c[np.argmin(mae)], 2))    # 12.0
```

MSE leads to the **mean**, 21.2, which the outlier 60 has pulled up. MAE leads to the **median**, 12. So the question "MSE or MAE?" really is: *do I want to predict the mean or the median, and are the outliers errors or important?*

The **Huber loss** is a compromise: square for small errors, linear for large ones.

## Classification: cross-entropy

The model gives a probability $p$ for the correct class. The loss is $-\log p$:

| Probability of the correct class | Loss |
|---|---|
| 0.9 | 0.105 |
| 0.6 | 0.511 |
| 0.1 | 2.303 |
| 0.01 | 4.605 |

Being sure and wrong is expensive. This is the same as **maximum likelihood**: the product of the probabilities becomes largest exactly when the sum of the negative logarithms becomes smallest. In the same way, MSE is maximum likelihood if the errors are normally distributed with constant variance.

Why not optimise accuracy directly? It changes in jumps. If you move a weight a little, usually no prediction flips, so the gradient is 0 and says nothing. Cross-entropy is a smooth **surrogate**.

## Numerically safe

Computing softmax and then the logarithm can overflow:

```python
z = np.array([1000.0, 0.0])
with np.errstate(over="ignore", invalid="ignore"):
    naive = np.exp(z) / np.exp(z).sum()
print(np.isnan(naive[0]))                      # True

m = z.max()
log_p = z - (m + np.log(np.exp(z - m).sum()))
print(log_p[0] == 0.0, log_p[1] == -1000.0)    # True True
```

Subtracting the maximum first is called the **log-sum-exp trick**. This is why PyTorch's `CrossEntropyLoss` wants the raw scores (logits). If you apply softmax before it, you apply it twice, and training becomes slow without any error message.

## Loss and metric

| | Loss | Metric |
|---|---|---|
| For whom? | The optimiser | People |
| Must be | Differentiable almost everywhere | Understandable |
| Example | Cross-entropy | F1, accuracy, taka saved |

Watch both. They can go in different directions, for example when the model becomes too sure of its errors.

## Practice

1. Deliveries that come late cost much more than early ones. Which loss do you build?
2. With 10 classes, a model that has learned nothing gives each a probability of 0.1. What is its loss?
3. Derive that the mean minimises the MSE.

*Answers: 1. An asymmetric one, for example the quantile (pinball) loss, which weighs one direction more. 2. −ln 0.1 ≈ 2.303. Check this at the start of a training run! 3. Set the derivative −2/n · Σ(yᵢ − c) to 0. Then Σyᵢ = n·c, so c is the mean.*

@lesson Convex and non-convex problems | 35
# Convex and non-convex problems

For some problems, going downhill always leads to the best solution. For others, it depends on where you start. The word for this difference is **convexity**.

## Definition

A function is **convex** if the straight line between any two points of its graph never lies below the graph:

$$f(tx + (1-t)y) \le t\,f(x) + (1-t)\,f(y), \qquad 0 \le t \le 1$$

It has the form of a bowl. For functions that can be differentiated twice, this is the same as: in one dimension $f'' \ge 0$ everywhere, and in several dimensions the Hessian has no negative eigenvalue anywhere.

## Why it matters

For a convex function, **every local minimum is a global minimum**. If the gradient is zero, you are done, and nobody can find a better solution.

| Convex | Not convex |
|---|---|
| Linear regression with MSE | Neural networks with hidden layers |
| Logistic regression | k-means |
| Support vector machines | Matrix factorisation |
| Ridge, lasso | Most reinforcement learning |

Convex doesn't mean that there is only *one* solution. The bottom may be flat. If it is **strictly** convex, there is at most one. Ridge with a positive penalty has exactly one.

Useful rules: sums of convex functions are convex, the maximum of convex functions is convex, and a convex function of a linear expression, $f(Ax + b)$, is convex.

## The start decides

$$f(x) = x^4 - 3x^2 + x$$

This function has two valleys. We go downhill from four different places:

```python
f = lambda x: x**4 - 3 * x**2 + x
df = lambda x: 4 * x**3 - 6 * x + 1

for start in (-2.0, 0.0, 1.0, 2.0):
    x = start
    for _ in range(500):
        x -= 0.01 * df(x)
    print(start, "->", round(x, 3), round(f(x), 3))
```

```text
-2.0 -> -1.301 -3.514
0.0 -> -1.301 -3.514
1.0 -> 1.131 -1.07
2.0 -> 1.131 -1.07
```

From 1 and 2, we land in the worse valley at 1.131, and the gradient there is zero as well. Gradient descent can't know that there is a deeper valley behind the hill.

## Saddle points

A point with zero gradient can also be a **saddle**: uphill in one direction, downhill in another, like a mountain pass. $f(x, y) = x^2 - y^2$ has one at the origin.

In high dimensions, saddles are far more common than bad local minima. An intuition: for a minimum, the curvature must be upwards in *all* directions. If each of a thousand directions were a coin toss, that would almost never happen. The noise of stochastic gradients usually helps to leave saddles.

## Why neural networks work all the same

Their loss is not convex. If you only swap two neurons in a hidden layer, you get a different point with the same loss, so there are very many equally good minima. In practice, large networks nearly always reach a low training loss:

- With more parameters than data, there are many ways to a solution.
- Different runs reach different weights but usually similar quality.
- We don't need the global minimum. We need a point that works well on **new** data.

The theory behind this isn't complete. It is a topic of current research.

## What you do in practice

1. Is a convex model good enough? Then take it. The result doesn't depend on luck.
2. Otherwise start several times with different seeds, and report the mean **and** the spread.
3. Use a proven initialisation (He for ReLU, Xavier/Glorot for tanh). All weights at zero would leave every neuron in a layer the same.

## Practice

1. Is |x| convex? Is it differentiable everywhere?
2. Show with f'' where x⁴ − 3x² + x isn't convex.
3. Your colleague reports the best of 20 runs. What is the problem?

*Answers: 1. Convex, but not differentiable at 0. 2. f'' = 12x² − 6 is negative for |x| < √0.5 ≈ 0.707. 3. The number is too optimistic. Report the mean and the spread, or choose with validation data and report the test result of the chosen one.*

@lesson Gradients and Hessians | 40
# Gradients and Hessians

The gradient tells you where it goes uphill. The Hessian tells you how the ground bends. Together they explain nearly everything that you will see while training.

## The gradient

For a function of several variables, the **gradient** collects the partial derivatives:

$$\nabla L(w) = \left(\frac{\partial L}{\partial w_1}, \dots, \frac{\partial L}{\partial w_d}\right)$$

It points in the direction of the steepest **ascent**, and its length says how steep. So we go in the direction $-\nabla L$. It is at a right angle to the contour lines.

We use one example through the whole course, a long, narrow valley:

$$L(w) = (w_1 - 3)^2 + 10\,(w_2 + 1)^2$$

The minimum lies at $(3, -1)$.

```python
import numpy as np

def L(w):
    return (w[0] - 3) ** 2 + 10 * (w[1] + 1) ** 2

def grad(w):
    return np.array([2 * (w[0] - 3), 20 * (w[1] + 1)])

print(grad(np.array([0.0, 0.0])))    # [-6. 20.]
```

## Check it with numbers

If you derive a gradient by hand, compare it with **central differences**:

```python
def numeric_grad(f, w, h=1e-5):
    out = np.zeros_like(w)
    for i in range(len(w)):
        e = np.zeros_like(w)
        e[i] = h
        out[i] = (f(w + e) - f(w - e)) / (2 * h)
    return out

print(numeric_grad(L, np.array([0.0, 0.0])).round(4))    # [-6. 20.]
```

This takes two evaluations **for each parameter**. For a million parameters, it is hopeless. **Backpropagation** computes the whole gradient for a small multiple of the cost of one evaluation, no matter how many parameters there are. This is what makes deep learning possible. The numeric version stays a test.

## The Hessian

The **Hessian** contains all second derivatives. In our example it is constant:

$$H = \begin{pmatrix} 2 & 0 \\ 0 & 20 \end{pmatrix}$$

Its **eigenvalues** are the curvatures along the main axes.

| Eigenvalues at a point with gradient 0 | The point is |
|---|---|
| all positive | a local minimum |
| all negative | a local maximum |
| positive and negative | a saddle |
| some are zero | undecided |

```python
H = np.array([[2.0, 0.0], [0.0, 20.0]])
print(np.linalg.eigvalsh(H))        # [ 2. 20.]
print(np.linalg.cond(H))            # 10.0
```

## The condition number

The ratio of the largest to the smallest eigenvalue is the **condition number** $\kappa$. Here it is 10. If $\kappa$ is large, the valley is long and narrow. A step that is right for the steep direction is far too small for the flat one. This is the main reason why gradient descent is slow, and why we **standardise** features: if the area of a flat is in the thousands and the number of rooms is below ten, $\kappa$ becomes huge.

## Newton's method

With the Hessian, you can jump directly to the minimum of the local parabola:

$$w_{\text{new}} = w - H^{-1}\nabla L(w)$$

```python
w = np.array([0.0, 0.0])
print(w - np.linalg.solve(H, grad(w)))    # [ 3. -1.]
```

One step, and we are there, because our function *is* a parabola. Why doesn't everyone do this?

- For $d$ parameters, $H$ has $d^2$ entries. With 1 million parameters, that is $10^{12}$ numbers, or 4 TB in 32 bit.
- Away from a minimum, Newton can run to a saddle or a maximum.
- With noisy mini-batches, $H$ is unreliable.

**L-BFGS** approximates the curvature from the last few gradients and is good for small, smooth problems. Adam uses only a rough scale for each parameter, as you will see.

## Practice

1. Compute the gradient of L(w) = w₁² + 3w₁w₂ + 5w₂² by hand, and check it numerically at (1, 2).
2. What kind of point is (0, 0) for x² − y²? Give the eigenvalues.
3. How much memory does the Hessian of a model with 10,000 parameters need in 64 bit?

*Answers: 1. (2w₁ + 3w₂, 3w₁ + 10w₂) = (8, 23). 2. A saddle, with the eigenvalues 2 and −2. 3. 10⁸ × 8 bytes = 800 MB.*

@module Module 2 · Gradient methods
@lesson Gradient descent and learning rates | 40
# Gradient descent and learning rates

$$w_{t+1} = w_t - \eta\,\nabla L(w_t)$$

One line, one setting: the **learning rate** $\eta$. It is the most important hyperparameter in deep learning.

## Five learning rates

We take the valley from the last lesson, start at (0, 0) and go 100 steps:

```python
import numpy as np

def L(w):
    return (w[0] - 3) ** 2 + 10 * (w[1] + 1) ** 2

def grad(w):
    return np.array([2 * (w[0] - 3), 20 * (w[1] + 1)])

for lr in (0.001, 0.01, 0.09, 0.1, 0.11):
    w = np.array([0.0, 0.0])
    for _ in range(100):
        w = w - lr * grad(w)
    print(lr, f"{L(w):.1e}")
```

```text
0.001 6.2e+00
0.01 1.6e-01
0.09 5.3e-17
0.1 1.0e+01
0.11 6.9e+16
```

| Learning rate | What happens |
|---|---|
| 0.001 | Far too slow: not there after 100 steps |
| 0.01 | The right way, still slow |
| 0.09 | Practically at the minimum |
| 0.1 | Jumps from one wall to the other for ever |
| 0.11 | Explodes |

Between "excellent" and "useless" there is only a factor of 1.1. The best rate lies close to the edge.

## Why exactly 0.1?

Along an axis with curvature $\lambda$, each step multiplies the distance to the minimum by $(1 - \eta\lambda)$. It shrinks only if $|1 - \eta\lambda| < 1$, so

$$0 < \eta < \frac{2}{\lambda_{\max}}$$

Here $\lambda_{\max} = 20$, and the limit is $2/20 = 0.1$. At exactly 0.1 the factor is −1: the point jumps back and forth.

The steep direction sets the speed limit, and the flat one has to wait. For a parabola, the best fixed rate is $2/(\lambda_{\min} + \lambda_{\max}) = 2/22 \approx 0.091$. Each step then multiplies the error by $(\kappa - 1)/(\kappa + 1) = 9/11 \approx 0.82$. With $\kappa = 1000$ it would be 0.998, and you would need thousands of steps.

## Standardising helps

```python
def condition(X):
    return np.linalg.cond(X.T @ X / len(X))

rng = np.random.default_rng(0)
X = np.c_[rng.uniform(500, 2500, 1000), rng.uniform(1, 6, 1000)]
Z = (X - X.mean(axis=0)) / X.std(axis=0)
print(condition(X) > 100_000)    # True
print(condition(Z) < 1.2)        # True
```

Without scaling, the condition number is over 100,000. After it, it is almost 1. Two lines of preprocessing can save thousands of steps. (Calculate the mean and standard deviation on the training data only.)

## Finding a learning rate

1. **Try powers of ten**: 1e-4, 1e-3, 1e-2, 1e-1. Then refine around the best.
2. **Range test**: raise the rate during one short run from tiny to large, and plot the loss. Take a value somewhat below the point where the loss begins to explode.
3. **Known starting points**: Adam 1e-3, fine-tuning a language model 1e-5 to 5e-5, SGD with momentum 0.1 to 0.01.

Search on a **logarithmic** scale. The step from 0.001 to 0.002 matters as much as the step from 0.1 to 0.2.

## When do you stop?

- The length of the gradient falls below a limit (small convex problems).
- The **validation** loss hasn't improved for some epochs: early stopping.
- The budget is used up.

## Practice

1. A parabola has the curvatures 1 and 50. From which learning rate does it diverge?
2. The loss is `nan` after 30 steps. What do you try first?
3. Why is a learning rate that works at the start perhaps too large at the end?

*Answers: 1. From 2/50 = 0.04. 2. Divide the learning rate by 10. Then look for bad values in the data. 3. Near the minimum, the noise of the mini-batches dominates, and with large steps the weights keep jumping around it. In networks, the curvature changes during training as well.*

@lesson Stochastic and mini-batch gradient descent | 40
# Stochastic and mini-batch gradient descent

With 10 million examples, one exact gradient step costs 10 million evaluations. But you don't need the exact direction. A good estimate is enough.

## The idea

Take a random sample $B$ of the data, the **mini-batch**, and compute the gradient on it only:

$$g_B = \frac{1}{|B|}\sum_{i \in B}\nabla \ell_i(w)$$

On average, $g_B$ is the true gradient: the estimate is **unbiased**. It is noisy, but cheap.

| Name | Batch size |
|---|---|
| Batch gradient descent | all $n$ |
| Mini-batch | usually 16 to 4096 |
| Stochastic (strictly speaking) | 1 |

In practice, people say "SGD" for mini-batches too. One pass through all the data is an **epoch**.

## The same work, very different progress

```python
import numpy as np

rng = np.random.default_rng(0)
n = 10_000
x = rng.uniform(0, 10, n)
y = 4 * x + 7 + rng.normal(0, 2, n)
A = np.c_[(x - x.mean()) / x.std(), np.ones(n)]

def train(batch, lr=0.01, seed=1):
    r = np.random.default_rng(seed)
    w = np.zeros(2)
    steps = 0
    order = r.permutation(n)
    for i in range(0, n, batch):
        j = order[i:i + batch]
        w -= lr * 2 * A[j].T @ (A[j] @ w - y[j]) / len(j)
        steps += 1
    return steps, np.mean((A @ w - y) ** 2)

for batch in (10_000, 100, 1):
    steps, loss = train(batch)
    print(batch, steps, round(loss, 2))
```

```text
10000 1 831.69
100 100 19.09
1 10000 3.96
```

All three saw each example **once**. The best possible loss here is about 3.94. The full batch made one step and is nowhere. With batches of 1, we are almost there.

Is a batch of 1 best, then? No. 10,000 small steps take much longer than 100 vectorised ones, because the hardware can't work in parallel. In practice the *time* counts, and that is why we take mini-batches.

## How much noise?

The standard error of a mean falls with $1/\sqrt{|B|}$. We measure the typical distance between $g_B$ and the true gradient at $w = 0$:

```python
full = 2 * A.T @ (-y) / n
for b in (1, 10, 100, 1000):
    errors = []
    for _ in range(2000):
        j = rng.choice(n, b)
        errors.append(np.linalg.norm(2 * A[j].T @ (-y[j]) / b - full))
    print(b, round(np.sqrt(np.mean(np.square(errors))), 1))
```

```text
1 63.7
10 20.3
100 6.2
1000 1.9
```

100 times more data gives only 10 times less noise. So huge batches bring less and less.

## Shuffle

If the data is sorted, for example first all cats and then all dogs, the batches are no longer random samples, and the model swings back and forth. **Shuffle anew in every epoch.** Exceptions are time series, where you mustn't mix the future into the past when you *split* the data.

## Choosing the batch size

- **Start** with 32 to 256, as large as the memory allows.
- **Larger batch, larger learning rate.** A common rule for SGD: double the batch, double the rate, with warm-up. For Adam, the square root is often used. Both are rules of thumb with limits.
- **Too little memory?** Collect the gradients of several small batches before one step (**gradient accumulation**).
- The noise isn't only bad. It helps to leave saddles. Very large batches sometimes generalise a little worse if nothing else is adjusted.

A frequent error is the last batch: if it is very small, its gradient is very noisy. `drop_last=True` in the PyTorch `DataLoader` leaves it out during training.

## Near the minimum

With a constant learning rate, SGD never comes to rest. It jumps around the minimum in a cloud, and the cloud is larger the larger the rate is. That is why the rate is lowered towards the end. You will do that in Module 3.

## Practice

1. 50,000 examples, batch 128. How many steps does an epoch have, with and without the last incomplete batch?
2. You want half the noise. How much larger must the batch be?
3. In the experiment, run three epochs with a batch of 100. What loss do you get?

*Answers: 1. 391 and 390. 2. Four times larger. 3. It comes close to 3.94, because it now has 300 steps.*

@lesson Momentum, RMSProp and Adam | 45
# Momentum, RMSProp and Adam

Plain gradient descent has two weaknesses: it zigzags in narrow valleys, and it uses the same step size for every parameter. Three small ideas repair this.

## Momentum: remember the direction

Imagine a heavy ball that rolls downhill. It keeps its speed:

$$m_t = \beta\,m_{t-1} + g_t, \qquad w_t = w_{t-1} - \eta\,m_t$$

Directions that change their sign all the time cancel out. Directions that stay the same add up, up to $1/(1-\beta)$ times. With $\beta = 0.9$, that is a factor of 10. So if you turn momentum on, you often have to **lower** the learning rate.

## RMSProp: a step size for each parameter

Remember the size of the last gradients for each parameter and divide by it:

$$v_t = \beta\,v_{t-1} + (1-\beta)\,g_t^2, \qquad w_t = w_{t-1} - \eta\,\frac{g_t}{\sqrt{v_t} + \epsilon}$$

Steep directions get smaller steps, flat ones larger ones.

## Adam: both together

$$m_t = \beta_1 m_{t-1} + (1-\beta_1)\,g_t, \qquad v_t = \beta_2 v_{t-1} + (1-\beta_2)\,g_t^2$$

$$\hat m_t = \frac{m_t}{1-\beta_1^t}, \qquad \hat v_t = \frac{v_t}{1-\beta_2^t}, \qquad w_t = w_{t-1} - \eta\,\frac{\hat m_t}{\sqrt{\hat v_t} + \epsilon}$$

The usual values are $\beta_1 = 0.9$, $\beta_2 = 0.999$ and $\epsilon = 10^{-8}$. The terms with a hat are the **bias correction**: $m$ and $v$ start at 0 and would be too small in the first steps.

## Compare them

```python
import numpy as np

def L(w):
    return (w[0] - 3) ** 2 + 10 * (w[1] + 1) ** 2

def grad(w):
    return np.array([2 * (w[0] - 3), 20 * (w[1] + 1)])

def run(name, lr, steps=100):
    w, m, v = np.zeros(2), np.zeros(2), np.zeros(2)
    for t in range(1, steps + 1):
        g = grad(w)
        if name == "sgd":
            w = w - lr * g
        elif name == "momentum":
            m = 0.9 * m + g
            w = w - lr * m
        elif name == "adam":
            m = 0.9 * m + 0.1 * g
            v = 0.999 * v + 0.001 * g ** 2
            m_hat = m / (1 - 0.9 ** t)
            v_hat = v / (1 - 0.999 ** t)
            w = w - lr * m_hat / (np.sqrt(v_hat) + 1e-8)
    return L(w)

for name, lr in (("sgd", 0.01), ("momentum", 0.01), ("adam", 0.1)):
    print(name, f"{run(name, lr):.1e}")
```

```text
sgd 1.6e-01
momentum 2.4e-04
adam 4.6e-04
```

With the same learning rate, momentum is several hundred times closer than plain SGD.

**Read this table with care.** Two lessons ago, plain gradient descent reached 5e-17 with a learning rate of 0.09. So the "worst" method was the best, once it was tuned. A comparison of optimisers is only fair if **each** gets its own search for the learning rate. Many published comparisons fail on this point.

## Adam's first step

At $t = 1$, $\hat m = g$ and $\sqrt{\hat v} = |g|$. So the first step is almost exactly $\eta$ in every direction, whether the gradient is 0.001 or 1000. This is why Adam needs so little tuning, and why the learning rate means something different than in SGD: it is roughly the **step length**.

## AdamW

L2 regularisation adds $\lambda w$ to the gradient. In Adam, this term is also divided by $\sqrt{v}$, so weights with large gradients are punished less. **AdamW** takes the weight decay out and applies it directly to the weights:

$$w_t = w_{t-1} - \eta\left(\frac{\hat m_t}{\sqrt{\hat v_t} + \epsilon} + \lambda\,w_{t-1}\right)$$

For transformers, AdamW is the standard choice.

## Which one?

| Situation | Start with |
|---|---|
| Transformers, language | AdamW, with warm-up |
| Image networks (CNN) | SGD with momentum 0.9, or AdamW |
| Quick first attempt | Adam, 1e-3 |
| Small, smooth, all the data at once | L-BFGS |
| Linear or logistic regression | The solver of the library |

Adam often reaches a low training loss faster. Well-tuned SGD with momentum is sometimes better on test data for image networks. Measure it on your own problem.

Adam needs memory for $m$ and $v$: two more numbers for each parameter. With 1 billion parameters in 32 bit, that is 8 GB extra.

## Practice

1. With β = 0.9 and a constant gradient g, what does m approach in the momentum formula above?
2. Add RMSProp to `run`, with β = 0.9 and a learning rate of 0.1.
3. In the first step without bias correction, how large would Adam's step be?

*Answers: 1. g/(1 − 0.9) = 10g. 2. `v = 0.9 * v + 0.1 * g ** 2` and `w = w - lr * g / (np.sqrt(v) + 1e-8)`. 3. 0.1g / √(0.001g²) ≈ 3.16 times η: too large, because v is even further too small than m.*

@module Module 3 · In practice
@lesson Regularisation | 40
# Regularisation

The optimiser makes the training loss small. But you want a model that works on **new** data. Regularisation is everything that improves the second, even if the first becomes a little worse.

## Overfitting, seen in numbers

15 noisy points from a sine curve, and a polynomial of degree 12. That is almost as many parameters as points:

```python
import numpy as np

rng = np.random.default_rng(0)
x = np.sort(rng.uniform(-1, 1, 15))
y = np.sin(3 * x) + rng.normal(0, 0.2, 15)
x_new = np.linspace(-1, 1, 200)
y_new = np.sin(3 * x_new)

P = np.vander(x, 13, increasing=True)
P_new = np.vander(x_new, 13, increasing=True)

def fit(lam):
    if lam == 0:
        return np.linalg.lstsq(P, y, rcond=None)[0]
    penalty = np.eye(13)
    penalty[0, 0] = 0                     # don't punish the constant term
    return np.linalg.solve(P.T @ P + lam * penalty, P.T @ y)

for lam in (0, 1e-4, 1e-2, 1, 100):
    w = fit(lam)
    train = np.mean((P @ w - y) ** 2)
    new = np.mean((P_new @ w - y_new) ** 2)
    print(lam, round(train, 3), round(new, 3))
```

```text
0 0.001 74.776
0.0001 0.008 0.11
0.01 0.013 0.034
1 0.089 0.314
100 0.288 0.617
```

- **λ = 0**: the smallest training error and a disaster on new points. The largest coefficient is over 8,000.
- **λ = 0.01**: a slightly larger training error, and by far the best on new points.
- **λ = 100**: too stiff. Both errors are large (**underfitting**).

Choose λ with validation data or cross-validation, never with the test data.

## L2 (ridge, weight decay)

$$L_{\text{new}}(w) = L(w) + \lambda\,\lVert w \rVert_2^2$$

All weights become smaller, but hardly ever exactly 0. For plain SGD, L2 and weight decay are the same up to a constant factor. For Adam they aren't, hence AdamW.

It also helps the optimiser: $2\lambda$ is added to every eigenvalue of the Hessian. That makes the condition number smaller.

## L1 (lasso)

$$L_{\text{new}}(w) = L(w) + \lambda\,\lVert w \rVert_1$$

L1 makes many weights **exactly 0**, so it selects features. The reason is that its pull towards 0 stays equally strong near 0, while that of L2 becomes weaker and weaker. One step of the algorithm for it (**soft-thresholding**) shows this:

```python
def soft(w, t):
    return np.sign(w) * np.maximum(np.abs(w) - t, 0)

w = np.array([3.0, -0.4, 0.05, -2.0])
print(soft(w, 0.5))    # [ 2.5 -0.   0.  -1.5]
```

## In neural networks

| Method | Idea | Remember |
|---|---|---|
| **Early stopping** | Stop when the validation loss rises, and keep the best weights | Free, and nearly always useful |
| **Dropout** | Switch off random neurons while training | `model.eval()` for predictions! |
| **Data augmentation** | Change examples so that the label stays right | Don't flip a "b" into a "d" |
| **Label smoothing** | Target 0.9 and not 1.0 | Less overconfidence |
| **More data** | Learn from more examples | Usually the best, when it is possible |

Standardise the features before L1 or L2. Otherwise the punishment depends on the units: the same length in metres needs a weight 1,000 times larger than in millimetres, so it is punished far more.

Bias terms and the parameters of normalisation layers are usually left out of weight decay.

## In which order?

1. First make the model **able to overfit** a small part of the data. If it can't, there is a bug, or it is too small.
2. Then get more data or augment.
3. Then early stopping and weight decay.
4. Then dropout, or a smaller model.

## Practice

1. Training loss 0.9, validation loss 0.95, and both should be about 0.3. Does more regularisation help?
2. Why is the constant term not punished?
3. In the experiment, use 200 training points and λ = 0. What changes?

*Answers: 1. No, it is underfitting. Take a larger model, train longer or use less regularisation. 2. It only moves the curve up or down. Punishing it would pull the predictions towards 0 without any reason. 3. The error on new points becomes small, although λ is 0. More data also regularises.*

@lesson Learning-rate schedules | 35
# Learning-rate schedules

Large steps at the beginning, small ones at the end: you want to move fast, and then come to rest. A **schedule** changes the learning rate during training.

## The usual forms

| Schedule | Rule | Used for |
|---|---|---|
| **Step** | Divide by 10 after certain epochs | Classic CNN training |
| **Exponential** | Multiply by e.g. 0.95 in every epoch | Simple |
| **Cosine** | Along half a cosine wave down to about 0 | The most common today |
| **Linear** | In a straight line to 0 | Fine-tuning language models |
| **On plateau** | Lower it when the validation loss stands still | When you don't know the length |

## Warm-up

At the start, the weights are random and the gradients are large and unreliable. Adam's estimate of $v$ also rests on only a few values. With the full rate, the training can go wrong in the first steps and never recover. So raise the rate linearly from almost 0 over the first few percent of the steps. For transformers and for large batches, this is standard.

## Warm-up with cosine

```python
import math

def lr_at(step, total=1000, warmup=100, peak=0.1):
    if step < warmup:
        return peak * (step + 1) / warmup
    progress = (step - warmup) / (total - warmup)
    return peak * 0.5 * (1 + math.cos(math.pi * progress))

for step in (0, 49, 99, 325, 550, 775, 1000):
    print(step, round(lr_at(step), 4))
```

```text
0 0.001
49 0.05
99 0.1
325 0.0854
550 0.05
775 0.0146
1000 0.0
```

`step + 1` prevents the first step from having a learning rate of 0.

## Does it really help?

A test: minimise $w^2$ from $w = 10$. The gradient carries strong noise, as with small batches. We average over 200 runs:

```python
import numpy as np

def final_error(schedule, runs=200):
    r = np.random.default_rng(0)
    w = np.full(runs, 10.0)
    for step in range(1000):
        w -= schedule(step) * (2 * w + r.normal(0, 5, runs))
    return np.mean(w ** 2)

print(f"{final_error(lambda s: 0.1):.2f}")      # 0.68
print(f"{final_error(lambda s: 0.001):.2f}")    # 1.83
print(f"{final_error(lr_at):.2f}")              # 0.03
```

- **Constant 0.1**: there quickly, but then it jumps around the minimum.
- **Constant 0.001**: calm, but not there yet after 1,000 steps.
- **Schedule**: first fast, then calm, and by far the best.

## In PyTorch

```python
import torch

model = torch.nn.Linear(4, 1)
opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=1e-3, total_steps=100)

for step in range(100):
    loss = model(torch.randn(8, 4)).pow(2).mean()
    opt.zero_grad()
    loss.backward()
    opt.step()
    sched.step()

print(opt.param_groups[0]["lr"] < 1e-6)    # True
```

Three typical errors:

1. `sched.step()` stands **before** `opt.step()`. Then the first value is skipped, and PyTorch warns you.
2. A schedule meant for **steps** is called once per **epoch**, or the other way round. With a planned length of 10,000 steps and only 20 calls, the rate hardly changes.
3. After loading a checkpoint, the state of the scheduler is missing. Save the model, the optimiser **and** the scheduler.

Always log the learning rate next to the loss. Then you see such errors at once.

## If you don't want to think

Cosine or linear down to 0, with 5% warm-up. Then tune only the **peak** value. This beats most complicated ideas for the time that you invest.

If you change the length of the training, the schedule changes too. A run that you stop halfway isn't the same as a run that was planned to be half as long, because the calm phase at the end is missing.

## Practice

1. 2,000 steps, 5% warm-up, peak 3e-4. How large is the rate after 50 finished warm-up steps?
2. The loss falls sharply each time the step schedule divides the rate. Why?
3. Rewrite `lr_at` so that it ends at 10% of the peak and not at 0.

*Answers: 1. The warm-up has 100 steps, so half of the peak: 1.5e-4. 2. Before, the weights were jumping around the minimum in a cloud. With smaller steps, the cloud shrinks. 3. `floor = 0.1 * peak`, and return `floor + (peak - floor) * 0.5 * (1 + math.cos(math.pi * progress))`.*

@lesson Debugging training curves | 40
# Debugging training curves

Deep learning rarely fails with an error message. It fails quietly, with a loss that doesn't fall. The curve is your most important instrument.

## Before the first run

Four checks that take five minutes and save days:

**1. Is the initial loss right?** With $K$ balanced classes, it should be close to $\ln K$:

```python
import math
print(round(math.log(10), 3))      # 2.303
print(round(math.log(1000), 3))    # 6.908
```

Is it 15 at the start with 10 classes? Then the initialisation is wrong, or the input isn't scaled.

**2. Can the model overfit one batch?** Take 32 examples and train until the loss is almost 0. If this doesn't work, no amount of data will help: there is a bug.

```python
import torch

torch.manual_seed(0)
X = torch.randn(32, 20)
y = torch.randint(0, 3, (32,))
net = torch.nn.Sequential(torch.nn.Linear(20, 64), torch.nn.ReLU(), torch.nn.Linear(64, 3))
opt = torch.optim.Adam(net.parameters(), lr=1e-2)
for _ in range(300):
    loss = torch.nn.functional.cross_entropy(net(X), y)
    opt.zero_grad()
    loss.backward()
    opt.step()
print(loss.item() < 0.01)    # True
```

The labels here are pure chance, and the network learns them by heart all the same. That shows that the pipeline works. It also shows that a low training loss alone proves nothing.

**3. Look at the batch** just before it enters the model: shape, range of values, and do the labels fit the pictures?

**4. Have a simple baseline**, such as "always the most frequent class" or logistic regression.

## Reading the curve

| Curve | Probable cause | Try |
|---|---|---|
| Flat from the start | Rate too small, gradient doesn't arrive, wrong labels | Overfit one batch, look at the gradients |
| Rises or becomes `nan` | Rate too large, log(0), bad data | Rate ÷ 10, clip the gradients |
| Falls, then jumps wildly | Rate too large, batch too small | Smaller rate, schedule |
| Falls very slowly | Rate too small, bad scaling | Rate × 3, standardise |
| Training falls, validation rises | Overfitting | Early stopping, more data, regularisation |
| Both high and close together | Underfitting | Larger model, train longer |
| Validation better than training | Often dropout, or measured at a different moment. Or a leak | Compare both in `eval()` mode |
| Steps at the start of each epoch | The model remembers, or it isn't shuffled | Check the shuffling |

Plot the loss on a **logarithmic** axis, and smooth it only lightly. Strong smoothing hides exactly the jumps that you are looking for.

## Look at the gradients

```python
total = math.sqrt(sum(p.grad.pow(2).sum().item() for p in net.parameters()))
print(total < 1.0)    # True

big = [torch.full((2,), 30.0, requires_grad=True)]
big[0].grad = torch.tensor([30.0, 40.0])
norm = torch.nn.utils.clip_grad_norm_(big, max_norm=1.0)
print(round(norm.item(), 1), [round(v, 2) for v in big[0].grad.tolist()])    # 50.0 [0.6, 0.8]
```

`clip_grad_norm_` shortens the gradient to the length 1 but keeps its direction. It is standard for RNNs and transformers. It returns the length **before** clipping: log it. If it grows and grows, trouble is coming.

A useful number is the size of the update compared with the weight, |Δw| / |w|. As a rough guide, about 1e-3 is healthy. At 1e-6, nothing is learned. At 1e-1, it is very restless.

## The classic bugs

1. `zero_grad()` forgotten: the gradients add up.
2. Softmax before `CrossEntropyLoss`.
3. `model.eval()` forgotten when validating, or `model.train()` afterwards.
4. Shapes (n,) and (n, 1) subtracted from each other:

```python
a = torch.zeros(4)
b = torch.zeros(4, 1)
print((a - b).shape)    # torch.Size([4, 4])
```

There is no error, but the result is 16 numbers and not 4. The loss is then wrong.

5. Test data in the preprocessing, for example the mean over all the data.
6. Parameters that were never given to the optimiser.

## Working like a scientist

- Change **one** thing at a time.
- Fix the seed while you are looking for a bug. Use several seeds when you compare.
- Write for each run: the change, the expectation, the result.
- Start with something simple that works, and add one part after the other.

## Practice

1. Training loss 0.05, validation loss falls until epoch 8 and then rises. Which weights do you take, and what do you change next?
2. With 4 balanced classes, the loss stands still at 1.386. What has the model learned?
3. Take out `opt.zero_grad()` in the overfitting test. What happens to the curve?

*Answers: 1. Those of epoch 8. Then more data, augmentation or weight decay. 2. Nothing: ln 4 ≈ 1.386, so it is guessing. 3. The gradients of all the steps add up, so the steps become too large, and the loss jumps or falls much more unevenly.*

## What's next

You can choose a loss, tune an optimiser and read training curves. Use it in **Deep Learning: CNNs, RNNs & Transformers**, and make your experiments reproducible with **MLOps & Model Deployment**.
