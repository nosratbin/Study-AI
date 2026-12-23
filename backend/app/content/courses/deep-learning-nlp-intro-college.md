@module Module 1 · Neural networks
@lesson From a neuron to a network | 30
# From a neuron to a network

**Deep learning** is behind face unlock, translation and chatbots. It uses **neural networks**: many small calculations joined together, with numbers that the computer learns from examples. You need basic Python, a little NumPy, and the ideas from **Machine Learning: Regression & Classification**.

## One neuron

An artificial neuron does three things:

1. Multiply each input by a **weight**, which says how much that input matters.
2. Add everything up, plus a number called the **bias**.
3. Pass the result through an **activation function**.

Will a student pass? The inputs are hours studied and hours slept. We choose the weights by hand for now:

```python
import numpy as np

def sigmoid(z):
    return 1 / (1 + np.exp(-z))

weights = np.array([0.8, 0.4])
bias = -5.0

student = np.array([4, 6])               # 4 hours of study, 6 hours of sleep
z = student @ weights + bias             # 4×0.8 + 6×0.4 − 5
print(round(float(z), 2))                # 0.6
print(round(float(sigmoid(z)), 3))       # 0.646
```

**Sigmoid** squeezes any number into the range from 0 to 1, so we can read the result as a probability: about 65%. (This is an invented example, not a real rule about exams.)

The name comes from brain cells, but don't take it too far. A real neuron is a living cell and much more complicated. This one is a short sum.

## What one neuron can't do

One neuron draws a single straight line between "yes" and "no". Now look at this rule, called **XOR**: the answer is 1 if exactly one input is 1.

| a | b | a XOR b |
|---|---|---|
| 0 | 0 | 0 |
| 0 | 1 | 1 |
| 1 | 0 | 1 |
| 1 | 1 | 0 |

Draw the four points on paper. No single straight line separates the ones from the zeros.

## Two layers can

Put two neurons side by side and send their answers to a third:

```python
def step(z):
    return (z > 0).astype(int)

X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]])

hidden_weights = np.array([[1, 1],
                           [1, 1]])
hidden_bias = np.array([-0.5, -1.5])     # neuron 1: "at least one", neuron 2: "both"
hidden = step(X @ hidden_weights + hidden_bias)

output = step(hidden @ np.array([1, -1]) - 0.5)    # "at least one, but not both"
print(output)    # [0 1 1 0]
```

The first layer builds useful in-between facts. The next layer combines them. That is the main idea of deep learning: each layer builds on the one before it.

## The words

| Word | Meaning |
|---|---|
| Layer | Neurons that work side by side |
| Input layer | The data itself |
| Hidden layer | Any layer between the input and the output |
| Parameters | All the weights and biases |
| Deep | More than one hidden layer |

In a **fully connected** layer, each neuron sees every input. With 64 inputs and 32 neurons there are 64 × 32 weights and 32 biases: 2,080 parameters.

## Practice

1. Calculate the neuron's answer for 7 hours of study and 7 hours of sleep.
2. How many parameters does a layer with 10 inputs and 5 neurons have?
3. Change the bias of the output neuron or the hidden weights so that the network calculates AND.

*Answers: 1. z = 5.6 + 2.8 − 5 = 3.4, and sigmoid gives about 0.968. 2. 10 × 5 + 5 = 55. 3. One way: use the output weights `[0, 1]` with a bias of −0.5, so that only the "both" neuron counts.*

@lesson Activation functions | 25
# Activation functions

Why does a neuron need a function at the end? Without it, extra layers are useless.

## Straight lines stay straight

A layer without an activation only multiplies and adds. Two such layers in a row can be replaced by one:

```python
import numpy as np

A = np.array([[1, 2], [3, 4]])
B = np.array([[0, 1], [1, 1]])
x = np.array([5, 6])

print((x @ A) @ B)    # [34 57]
print(x @ (A @ B))    # [34 57]
```

A hundred layers would still draw one straight line. An **activation function** bends it, and many bends together can follow almost any shape.

## The common ones

```python
def sigmoid(z): return 1 / (1 + np.exp(-z))
def relu(z):    return np.maximum(0, z)

z = np.array([-3.0, -1.0, 0.0, 1.0, 3.0])
print(sigmoid(z).round(2))    # [0.05 0.27 0.5  0.73 0.95]
print(np.tanh(z).round(2))    # [-1.   -0.76  0.    0.76  1.  ]
print(relu(z))                # [0. 0. 0. 1. 3.]
```

| Function | Output | Where you use it |
|---|---|---|
| ReLU | 0 or more | Hidden layers: the usual first choice |
| Sigmoid | 0 to 1 | The output for one yes/no question |
| Tanh | −1 to 1 | Inside some networks for sequences |
| Softmax | Probabilities that add up to 1 | The output for one of several classes |

**ReLU** is very simple: negative numbers become 0, and the rest stay as they are. Large language models often use smoother relatives of it, such as GELU.

## Why not sigmoid everywhere?

Learning uses the **slope** of the function. The slope of sigmoid is at most 0.25, and nearly 0 for large positive or negative inputs. When learning passes back through many layers, these small numbers are multiplied:

```python
print(0.25 ** 10)    # 9.5367431640625e-07
```

After ten layers, less than a millionth of the signal is left, even in the best case for sigmoid. The first layers hardly learn. This is the **vanishing gradient** problem. ReLU's slope is exactly 1 for positive inputs.

ReLU has a weakness too. A neuron that gives 0 for every example has a slope of 0 and stops learning. If many neurons "die" like this, try a smaller learning rate or *leaky ReLU*, which keeps a small slope for negative inputs.

## Softmax

For several classes, the last layer gives one score per class. **Softmax** turns the scores into probabilities:

```python
def softmax(scores):
    e = np.exp(scores - scores.max())    # subtracting the maximum avoids huge numbers
    return e / e.sum()

p = softmax(np.array([2.0, 1.0, 0.1]))   # cat, dog, bird
print(p.round(3), round(float(p.sum()), 6))    # [0.659 0.242 0.099] 1.0
```

Be careful with the word "probability". A network can say 99% and be wrong, especially on pictures unlike its training examples. Show it a photo of a rickshaw, and this one must still choose cat, dog or bird.

## Which output?

| Task | Output neurons | Activation |
|---|---|---|
| A number, such as a price | 1 | None |
| Yes or no | 1 | Sigmoid |
| Exactly one of 10 classes | 10 | Softmax |
| Several labels at once, such as tags | One per label | Sigmoid on each |

## Practice

1. Calculate ReLU for −7, 0 and 4.5.
2. Add 100 to each score in the softmax example. What changes?
3. A news article can be about sport and politics at the same time. Which output do you choose?

*Answers: 1. 0, 0 and 4.5. 2. Nothing: only the differences between the scores matter. 3. One sigmoid per topic. Softmax would force the topics to compete.*

@lesson Training with gradient descent | 35
# Training with gradient descent

Until now we chose the weights by hand. With thousands of weights, the computer must find them.

## Measure how wrong you are

A **loss function** turns the mistakes into one number. Smaller is better.

- **Mean squared error**, for numbers: the average of (prediction − truth)².
- **Cross-entropy**, for classes: −ln(the probability that you gave to the right class).

```python
import numpy as np
for p in [0.9, 0.5, 0.01]:
    print(p, round(float(-np.log(p)), 2))
```

```text
0.9 0.11
0.5 0.69
0.01 4.61
```

Cross-entropy punishes confident mistakes hard.

## Walk downhill

Imagine you stand on a hill in thick fog and want to reach the valley. You feel the slope under your feet, take a step down and repeat. That is **gradient descent**. The **gradient** says how the loss changes when you change each weight a little.

**new weight = old weight − learning rate × gradient**

Let us learn the rule y = 2x + 1 from four examples:

```python
x = np.array([0.0, 1, 2, 3])
y = np.array([1.0, 3, 5, 7])
w, b, rate = 0.0, 0.0, 0.1

for step in range(1, 501):
    error = (w * x + b) - y
    w -= rate * 2 * (error * x).mean()
    b -= rate * 2 * error.mean()
    if step in (1, 10, 500):
        print(step, round(float(w), 3), round(float(b), 3))
```

```text
1 1.7 0.8
10 2.013 0.972
500 2.0 1.0
```

Nobody told the program that the answer is 2 and 1. It got there only by making the error smaller.

## The learning rate

```python
def final_loss(rate, steps=50):
    w = b = 0.0
    for _ in range(steps):
        error = (w * x + b) - y
        w, b = w - rate * 2 * (error * x).mean(), b - rate * 2 * error.mean()
    return float((((w * x + b) - y) ** 2).mean())

print(final_loss(0.001) > 5)       # True
print(final_loss(0.1) < 0.01)      # True
print(final_loss(0.3) > 1000)      # True
```

Too small, and it hardly moves. Too large, and each step jumps over the valley and lands higher on the other side: the loss explodes. If your loss grows or becomes `nan`, lower the learning rate first.

## Backpropagation

In a network with many layers, how do you find the gradient of a weight in the first layer? **Backpropagation** starts at the loss and goes back through the layers, using the chain rule from calculus. It finds all gradients in one backward pass. Libraries do it for you:

```python
import torch

w = torch.tensor(0.0, requires_grad=True)
loss = ((w * torch.tensor([1.0, 2.0]) - torch.tensor([2.0, 4.0])) ** 2).mean()
loss.backward()
print(w.grad)    # tensor(-10.)
```

The gradient is negative, so a larger `w` lowers the loss.

## Batches and epochs

Using all the data for each step is slow. Take a small random group, a **batch**, of for example 32 examples. One pass through all the data is an **epoch**. With 1,280 examples and batches of 32, an epoch has 40 steps.

**Adam** is a popular version of gradient descent that adapts the step size for each weight. It is a good first choice, often with a learning rate of 0.001.

## Practice

1. The weight is 3, the gradient is 4 and the learning rate is 0.1. What is the new weight?
2. You have 5,000 examples and use batches of 50 for 10 epochs. How many steps is that?
3. The loss goes 2.3, 2.9, 7.5, nan. What do you do?

*Answers: 1. 3 − 0.4 = 2.6. 2. 100 steps per epoch, so 1,000. 3. Lower the learning rate, for example ten times. Also check the data for missing or huge values.*

@module Module 2 · Building with Keras or PyTorch
@lesson Your first network on digits | 40
# Your first network on digits

**PyTorch** and **Keras** are the two best-known libraries for neural networks. The ideas are the same. This course uses PyTorch and shows the Keras version once.

You don't need a powerful computer. Install with `pip install torch scikit-learn`, or use Google Colab in the browser.

## The data

scikit-learn includes 1,797 small pictures of handwritten digits, each 8 × 8 pixels.

```python
import torch
from torch import nn
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X = torch.tensor(digits.data / 16, dtype=torch.float32)    # brightness 0–16 becomes 0–1
y = torch.tensor(digits.target)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=0, stratify=y)
print(X_train.shape, X_test.shape)    # torch.Size([1437, 64]) torch.Size([360, 64])
```

Networks learn better when the inputs are small numbers of similar size, so we divide by 16.

## The model

```python
torch.manual_seed(0)
model = nn.Sequential(
    nn.Linear(64, 32),     # 64 pixels in, 32 neurons
    nn.ReLU(),
    nn.Linear(32, 10),     # one score for each digit
)
print(sum(p.numel() for p in model.parameters()))    # 2410
```

Check it by hand: 64 × 32 + 32 = 2,080, and 32 × 10 + 10 = 330.

There is no softmax at the end. `nn.CrossEntropyLoss` includes it, because doing both together is more exact. Adding your own softmax as well is a common mistake.

## The training loop

```python
loss_fn = nn.CrossEntropyLoss()
optimiser = torch.optim.Adam(model.parameters(), lr=0.01)

for epoch in range(20):
    model.train()
    order = torch.randperm(len(X_train))
    for start in range(0, len(order), 32):
        batch = order[start:start + 32]
        loss = loss_fn(model(X_train[batch]), y_train[batch])    # 1. predict and measure
        optimiser.zero_grad()                                    # 2. forget old gradients
        loss.backward()                                          # 3. find the new ones
        optimiser.step()                                         # 4. change the weights
```

These four steps are the same in almost every PyTorch program. Without `zero_grad`, the gradients of all earlier batches add up.

## How good is it?

```python
def accuracy(model, X, y):
    model.eval()
    with torch.no_grad():
        return (model(X).argmax(dim=1) == y).float().mean().item()

print(accuracy(model, X_test, y_test) > 0.94)    # True
```

Expect about 96–98% on pictures that the model has never seen. Your number may differ a little with other versions. Guessing would give about 10%.

## Look at the mistakes

One number hides a lot. Which digits does it confuse?

```python
predicted = model(X_test).argmax(dim=1)
for i in (predicted != y_test).nonzero().flatten()[:5]:
    print("true", y_test[i].item(), "predicted", predicted[i].item())
```

Draw a few with `plt.imshow(X_test[i].reshape(8, 8), cmap="gray")`. Some are hard for people too.

## The same in Keras

```python
import keras   # needs: pip install keras, and a backend such as torch or tensorflow

model = keras.Sequential([
    keras.Input(shape=(64,)),
    keras.layers.Dense(32, activation="relu"),
    keras.layers.Dense(10, activation="softmax"),
])
model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
model.fit(X_train, y_train, epochs=20, batch_size=32)
```

Keras hides the loop, so there is less to write. PyTorch shows it, so it is easier to change. Here the softmax is in the model, because this loss expects probabilities.

## Practice

1. Train with 8 neurons, and then with 128. What happens to the accuracy?
2. Remove the `nn.ReLU()`. How many layers does the network really have now?
3. Why do we test on pictures that were not used for training?

*Answers: 2. One, in effect: two linear layers in a row equal one. The digits are easy enough that the accuracy stays fairly high. 3. A model can memorise its training pictures. Only new ones show whether it learned the idea.*

@lesson Overfitting and dropout | 35
# Overfitting and dropout

A student who memorises last year's answers gets full marks on last year's paper and fails the new one. Networks do this too. It is called **overfitting**: very good on the training data, clearly worse on new data.

## See it happen

We make it easy to overfit: only 100 training pictures and a large network.

```python
import torch
from torch import nn
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X = torch.tensor(digits.data / 16, dtype=torch.float32)
y = torch.tensor(digits.target)
X_train, X_rest, y_train, y_rest = train_test_split(X, y, train_size=100, random_state=0, stratify=y)
X_val, X_test, y_val, y_test = train_test_split(X_rest, y_rest, test_size=0.5, random_state=0, stratify=y_rest)

def accuracy(model, X, y):
    model.eval()
    with torch.no_grad():
        return (model(X).argmax(1) == y).float().mean().item()

def train(model, epochs=100, weight_decay=0.0):
    optimiser = torch.optim.AdamW(model.parameters(), lr=0.01, weight_decay=weight_decay)
    for _ in range(epochs):
        model.train()
        loss = nn.functional.cross_entropy(model(X_train), y_train)
        optimiser.zero_grad()
        loss.backward()
        optimiser.step()
    return model

torch.manual_seed(0)
big = train(nn.Sequential(nn.Linear(64, 256), nn.ReLU(), nn.Linear(256, 10)))
print(accuracy(big, X_train, y_train))            # 1.0
print(0.80 < accuracy(big, X_val, y_val) < 0.95)  # True
```

100% on the training pictures and about 90% on new ones. The **gap** is the sign to look for.

## Three sets, three jobs

| Set | Job |
|---|---|
| Training | The model learns from it |
| Validation | You compare settings with it |
| Test | One honest check at the very end |

If you try 50 settings and keep the best on the test set, you have fitted your choices to the test set, and its score is too good.

## What helps

**1. More data.** Usually the best medicine. If you can't collect more, make changed copies: move, turn or brighten the pictures a little. This is **data augmentation**. Think first: a mirrored cat is a cat, but a mirrored "2" isn't a 2, and mirrored Bangla letters aren't letters.

**2. Stop early.** Watch the validation loss. When it stops improving for a while, stop and keep the best version.

**3. Dropout.** During training, switch off a random part of the neurons at each step. The network can't depend on a single neuron, so it spreads what it learns.

```python
torch.manual_seed(0)
drop = nn.Dropout(0.5)
ones = torch.ones(8)

drop.train()
print(sorted(set(drop(ones).tolist())))    # [0.0, 2.0]
drop.eval()
print(drop(ones).tolist())                 # [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
```

In training mode, about half become 0 and the others are doubled, so the expected total stays the same. In `eval` mode it does nothing. If you forget `model.eval()` before you test, your predictions are random.

**4. Weight decay.** Pull all weights a little towards zero at each step. Smaller weights mean smoother behaviour.

**5. A smaller network.** Fewer parameters can memorise less.

## Does it help here?

```python
def average_accuracy(make, **options):
    scores = []
    for seed in range(5):
        torch.manual_seed(seed)
        scores.append(accuracy(train(make(), **options), X_val, y_val))
    return sum(scores) / len(scores)

plain = average_accuracy(lambda: nn.Sequential(nn.Linear(64, 256), nn.ReLU(), nn.Linear(256, 10)))
dropped = average_accuracy(lambda: nn.Sequential(nn.Linear(64, 256), nn.ReLU(), nn.Dropout(0.5), nn.Linear(256, 10)))
print(abs(plain - dropped) < 0.03)    # True
```

On this small task the two are almost equal. That is a real and common result: a method that helps large networks may do little for yours. So measure, use several seeds, and don't believe a difference that is as small as the difference between two seeds.

## Underfitting

The opposite: poor on the training data too. The network is too small, trained too briefly, or the inputs don't contain the answer.

| Training | Validation | Meaning | Try |
|---|---|---|---|
| Low | Low | Underfitting | Larger network, longer training, better inputs |
| High | Clearly lower | Overfitting | More data, dropout, weight decay, stop earlier |
| High | High | Good | Check once on the test set |

## Practice

1. Training accuracy is 99%, validation is 71%. What is it called, and what do you try first?
2. Use 1,000 training pictures instead of 100. What happens to the gap?
3. You flip photos of road signs to get more data. What can go wrong?

*Answers: 1. Overfitting: try more data or augmentation first. 2. It becomes much smaller. 3. "Turn left" becomes "turn right", with the wrong label.*

@lesson Saving and loading models | 25
# Saving and loading models

Training can take hours. Save the result, or you lose it when the program stops.

## Save the weights

In PyTorch, save the **state dict**: a dictionary with every weight.

```python
import json, os, tempfile
import torch
from torch import nn

def make_model():
    return nn.Sequential(nn.Linear(64, 32), nn.ReLU(), nn.Dropout(0.2), nn.Linear(32, 10))

folder = tempfile.mkdtemp()
path = os.path.join(folder, "digits.pt")

model = make_model()
torch.save(model.state_dict(), path)
print(list(model.state_dict()))    # ['0.weight', '0.bias', '3.weight', '3.bias']
```

The file holds the numbers and not the structure. To load, build the same structure first:

```python
loaded = make_model()
loaded.load_state_dict(torch.load(path, weights_only=True))
loaded.eval()                      # switches dropout off

example = torch.rand(1, 64)
model.eval()
print(torch.equal(model(example), loaded(example)))    # True
```

If the structure is different, `load_state_dict` raises an error, which is what you want.

## Only open files that you trust

Older model files use Python's **pickle** format, which can run hidden code when you open it. A "free model" from an unknown website can attack your computer. `weights_only=True` blocks this, and it is the default in current versions. For sharing, prefer the **safetensors** format, which can't contain code.

## Save everything you need to predict

A model is useless if you forget how you prepared its inputs. In the digits lesson we divided by 16. Someone who forgets that gets bad predictions and no error message. Store such facts next to the weights:

```python
info = {"version": "2026-03-01", "inputs": "64 pixels, divided by 16",
        "classes": list(range(10)), "test_accuracy": 0.97, "data": "scikit-learn digits"}
with open(os.path.join(folder, "digits.json"), "w", encoding="utf-8") as f:
    json.dump(info, f)
print(sorted(os.listdir(folder)))    # ['digits.json', 'digits.pt']
```

## Checkpoints

If training takes a long time, save during training too, so that a power cut costs minutes and not the whole day. To continue exactly, you also need the state of the optimiser:

```python
optimiser = torch.optim.Adam(model.parameters())
torch.save({"epoch": 7, "model": model.state_dict(), "optimiser": optimiser.state_dict()},
           os.path.join(folder, "checkpoint.pt"))

saved = torch.load(os.path.join(folder, "checkpoint.pt"), weights_only=True)
model.load_state_dict(saved["model"])
optimiser.load_state_dict(saved["optimiser"])
print("continue after epoch", saved["epoch"])    # continue after epoch 7
```

Keep two kinds: the latest one, to continue, and the one with the best validation score, to use.

## Start from someone else's model

Training a large network from zero needs a lot of data and money. **Transfer learning** starts from a model that already learned something similar. You replace the last layer and train it on your few examples:

```python
for p in model.parameters():
    p.requires_grad = False        # freeze what it knows
model[3] = nn.Linear(32, 3)        # a new last layer for 3 classes
print(sum(p.numel() for p in model.parameters() if p.requires_grad))    # 99
```

Only 99 numbers are left to learn: 32 × 3 + 3. You can later unfreeze the rest and continue with a very small learning rate.

Before you use someone's model, read its **model card**: what data it learned from, what it is good and bad at, and what the licence allows.

## Practice

1. Save your digits model, start Python again, load it and predict one picture.
2. Why must you call `eval()` after loading?
3. Your friend sends you `model.pkl` from a forum. What do you do?

*Answers: 2. Otherwise dropout stays on, and the same picture can give different answers. 3. Don't open it. Ask for a safetensors file from the official source.*

@module Module 3 · Language
@lesson Tokens and vocabularies | 30
# Tokens and vocabularies

A neural network works with numbers. So how do you give it a sentence?

1. Cut the text into pieces, called **tokens**.
2. Give each different token a number, its **id**. The full list is the **vocabulary**.

## Words

```python
import re

def words(text):
    return re.findall(r"\w+", text.lower())

print(words("I love Dhaka. Dhaka loves me!"))
```

```text
['i', 'love', 'dhaka', 'dhaka', 'loves', 'me']
```

Try the same on Bangla:

```python
print(words("আমি বাংলা ভালোবাসি"))
```

```text
['আম', 'ব', 'ল', 'ভ', 'ল', 'ব', 'স']
```

The words are broken! In Unicode, vowel signs such as `ি` and `া` are separate characters, "marks", and Python's `\w` doesn't include them. Code written for English often damages Bangla without any error. Include the whole Bangla block:

```python
def words(text):
    return re.findall(r"[a-z0-9]+|[\u0980-\u09FF]+", text.lower())

print(words("আমি বাংলা ভালোবাসি, really!"))
```

```text
['আমি', 'বাংলা', 'ভালোবাসি', 'really']
```

## The same letter in two forms

Some Bangla letters can be stored in two ways that look the same on the screen:

```python
import unicodedata

one = "\u09DF"           # য় as one character
two = "\u09AF\u09BC"     # য + the dot below
print(one == two)                                                          # False
print(unicodedata.normalize("NFC", one) == unicodedata.normalize("NFC", two))    # True
```

**Normalise** all text first, or your program treats the same word as two.

## A vocabulary

```python
from collections import Counter

texts = ["the food is good", "the food is cold", "good tea"]
counts = Counter(w for t in texts for w in words(t))
vocab = {"<pad>": 0, "<unk>": 1}
for word, _ in counts.most_common():
    vocab[word] = len(vocab)

def encode(text, length=5):
    ids = [vocab.get(w, 1) for w in words(text)][:length]
    return ids + [0] * (length - len(ids))

print(vocab)
print(encode("the tea is hot"))
```

```text
{'<pad>': 0, '<unk>': 1, 'the': 2, 'food': 3, 'is': 4, 'good': 5, 'cold': 6, 'tea': 7}
[2, 7, 4, 1, 0]
```

- `<unk>` stands for a word that isn't in the vocabulary: here "hot".
- `<pad>` fills short texts, so that all texts in a batch have the same length.

Build the vocabulary from the **training** texts only.

## Pieces of words

Whole words cause two problems. There are far too many of them, and each new or misspelt word becomes `<unk>`. Bangla adds many endings: বই, বইটি, বইগুলো, বইয়ের.

Modern models use **subwords**. Common words stay whole and rare ones are cut into known pieces, for example `বই` + `গুলো`. A popular method, **byte-pair encoding** (BPE), starts with single characters and again and again joins the pair that appears most often:

```python
def most_common_pair(words):
    pairs = Counter()
    for w in words:
        pairs.update(zip(w, w[1:]))
    return pairs.most_common(1)[0]

corpus = [list("low"), list("lower"), list("lowest"), list("new"), list("newer")]
print(most_common_pair(corpus))    # (('l', 'o'), 3)
```

The first step joins `l` and `o` into the new piece `lo`. Then the counting starts again, now with `lo` as one symbol. After thousands of steps you have a vocabulary of useful pieces.

## Tokens and cost

Language models charge and limit by tokens. If a model's vocabulary was made mostly from English, a Bangla sentence can need several times as many tokens as the same sentence in English. It then costs more and fills the limit sooner. Count with the tokenizer of the model that you plan to use.

## Practice

1. Encode "good food" with the vocabulary above and length 5.
2. Count the pairs in the `corpus` by hand. Which other pairs are as common as `lo`?
3. Why shouldn't you build the vocabulary from the test texts too?

*Answers: 1. `[5, 3, 0, 0, 0]`. 2. `ow` and `we`, also three times each. When there is a tie, this code takes the pair that it saw first. 3. In real use, new words will appear that the model has never seen. The test must show how well it handles them.*

@lesson Word embeddings | 30
# Word embeddings

The ids from the last lesson are only labels. That "tea" is 7 and "cold" is 6 says nothing about their meaning. An **embedding** gives each word a list of numbers, a **vector**, so that words with similar use get similar vectors.

## Meaning as a place

Imagine a map with two directions, invented for this example: how much something is a drink, and how sweet it is.

```python
import numpy as np

vectors = {
    "tea":    np.array([0.9, 0.3]),
    "coffee": np.array([0.9, 0.1]),
    "mishti": np.array([0.1, 0.9]),
    "juice":  np.array([0.8, 0.8]),
}

def similarity(a, b):
    a, b = vectors[a], vectors[b]
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))

print(round(similarity("tea", "coffee"), 2))    # 0.98
print(round(similarity("tea", "mishti"), 2))    # 0.42
```

This is **cosine similarity**: 1 means the same direction, 0 means nothing in common. Real embeddings have hundreds of directions. The computer finds them, and most have no simple name.

## Where do the numbers come from?

"You shall know a word by the company it keeps", wrote the linguist J. R. Firth in 1957. Words that appear in similar sentences have similar meanings: "I drink ___ in the morning" fits tea and coffee.

Let us build vectors from a few sentences by counting neighbours:

```python
from collections import Counter

sentences = """i drink hot tea in the morning
i drink hot coffee in the morning
we drink cold juice in summer
the dog runs in the field
the cat runs in the garden
my dog sleeps in the garden
my cat sleeps in the house""".split("\n")

near = Counter()
for s in sentences:
    w = s.split()
    for i, word in enumerate(w):
        for other in w[max(0, i - 2):i] + w[i + 1:i + 3]:
            near[word, other] += 1

vocab = sorted({w for s in sentences for w in s.split()})
vectors = {w: np.array([near[w, v] for v in vocab], dtype=float) for w in vocab}

def closest(word):
    others = [w for w in vocab if w != word]
    return max(others, key=lambda w: similarity(word, w))

print(closest("tea"), closest("dog"))    # coffee cat
```

Nobody told the program what a dog is. It noticed only that "dog" and "cat" have the same neighbours.

Famous methods such as **word2vec** do this with a small network and billions of words. It learns to guess a word from its neighbours, and the weights become the vectors.

## Inside a network

In PyTorch, an embedding layer is a table: one row per word, and training changes the rows.

```python
import torch
from torch import nn

torch.manual_seed(0)
table = nn.Embedding(num_embeddings=1000, embedding_dim=16, padding_idx=0)
batch = torch.tensor([[2, 7, 4, 1, 0]])      # one sentence of 5 tokens
print(table(batch).shape)                    # torch.Size([1, 5, 16])
print(table(batch)[0, 4].abs().sum().item()) # 0.0
```

`padding_idx=0` keeps the row for `<pad>` at zero.

## One word, one vector?

"Bank" can be a place for money or the side of a river. In word2vec it has a single vector, a mixture of both. **Transformers**, the networks behind today's language models, give each word a vector that depends on the whole sentence. You will study them in **Deep Learning: CNNs, RNNs & Transformers**.

## Embeddings learn our prejudice

Vectors learn from what people wrote. If texts mention nurses mostly with "she" and engineers mostly with "he", the vectors copy that. Researchers have found such patterns in widely used embeddings. A program that sorts job applications with them can treat people unfairly. Test for it before you use a model on people.

## What they are good for

- **Search by meaning**: a question about "tuition fees" finds a page about "course costs".
- **Grouping** similar news or complaints.
- **The first layer** of almost every network for language.

## Practice

1. Calculate the similarity of `[1, 0]` and `[0, 1]`, and of `[1, 2]` and `[2, 4]`.
2. Add sentences about "cha" that are like those about tea. Does `closest("cha")` find a drink?
3. "Hot" and "cold" often get similar vectors, although they mean the opposite. Why?

*Answers: 1. 0 and 1. The length doesn't matter, only the direction. 3. They appear in the same kinds of sentences: "hot tea", "cold tea". Neighbours show how a word is used, and not always what it means.*

@lesson A Bangla or English text classifier | 40
# A Bangla or English text classifier

Now put everything together: a program that reads a short review and says whether it is positive or negative.

## The data

We write a small set ourselves. For a real project you need at least hundreds of examples per class, from real users and with their permission.

```python
good = ["খাবারটা খুব ভালো ছিল", "দারুণ সেবা, আবার আসব", "শিক্ষক খুব সুন্দর করে বোঝান", "বইটা অসাধারণ",
        "খুব ভালো লেগেছে", "অনেক সুন্দর জায়গা", "সেবা ভালো, দামও কম", "চমৎকার অভিজ্ঞতা",
        "খাবার দারুণ মজার", "অনেক ভালো একটা কোর্স", "সুন্দর পরিবেশ", "আমি খুব খুশি",
        "ডেলিভারি দ্রুত ছিল, ভালো", "অসাধারণ শিক্ষক", "মজার বই", "দারুণ কোর্স, অনেক শিখেছি"]
bad = ["খাবারটা খুব খারাপ ছিল", "বাজে সেবা, আর আসব না", "কিছুই বুঝিনি, খুব খারাপ", "বইটা বিরক্তিকর",
       "একদম ভালো লাগেনি", "অনেক নোংরা জায়গা", "সেবা খারাপ, দামও বেশি", "জঘন্য অভিজ্ঞতা",
       "খাবার ঠান্ডা আর বাজে", "সময় নষ্ট হয়েছে", "নোংরা পরিবেশ", "আমি খুব হতাশ",
       "ডেলিভারি দেরিতে, খারাপ", "টাকা নষ্ট", "বিরক্তিকর কোর্স", "বাজে কোর্স, কিছুই শিখিনি"]
texts = good + bad
labels = [1] * len(good) + [0] * len(bad)
print(len(texts))    # 32
```

## Start simple

Always build a simple **baseline** first. If a neural network can't beat it, you don't need the network.

**TF-IDF** gives each piece of text a weight: high if it is frequent in this review and rare in the others. For Bangla, use pieces of 2 to 4 characters inside words, so that ভালো and ভালোই share pieces.

```python
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import make_pipeline

baseline = make_pipeline(
    TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)),
    LogisticRegression(C=10),
)
scores = cross_val_score(baseline, texts, labels, cv=4)
print(round(scores.mean(), 2))    # 0.91
```

We use **cross-validation**: train on three quarters, test on the last, and repeat four times. With 32 texts, one test set of 8 would be too small to believe. Don't celebrate the 91% either: we wrote all the reviews ourselves, and they repeat the same few words. Real reviews are much harder.

## A small network

This network looks up an embedding for each word, takes the average and decides:

```python
import re
import torch
from torch import nn

def words(text):
    return re.findall(r"[\u0980-\u09FF]+", text)

vocab = {"<pad>": 0, "<unk>": 1}
for t in texts:
    for w in words(t):
        vocab.setdefault(w, len(vocab))

def encode(text, length=8):
    ids = [vocab.get(w, 1) for w in words(text)][:length]
    return ids + [0] * (length - len(ids))

class Classifier(nn.Module):
    def __init__(self, size, dim=16):
        super().__init__()
        self.table = nn.Embedding(size, dim, padding_idx=0)
        self.out = nn.Linear(dim, 1)

    def forward(self, ids):
        real = (ids != 0).unsqueeze(-1)                       # ignore the padding
        average = (self.table(ids) * real).sum(1) / real.sum(1).clamp(min=1)
        return self.out(average).squeeze(-1)

torch.manual_seed(0)
model = Classifier(len(vocab))
ids, target = torch.tensor([encode(t) for t in texts]), torch.tensor(labels, dtype=torch.float32)
optimiser = torch.optim.Adam(model.parameters(), lr=0.02)
for _ in range(150):
    loss = nn.functional.binary_cross_entropy_with_logits(model(ids), target)
    optimiser.zero_grad()
    loss.backward()
    optimiser.step()

def positive(text):
    with torch.no_grad():
        return torch.sigmoid(model(torch.tensor([encode(text)]))).item()

print(positive("কোর্সটা দারুণ, খুব ভালো") > 0.5)    # True
print(positive("খুব বাজে আর নোংরা") > 0.5)         # False
```

It works on these two. With 32 examples it has mostly memorised which words are good and bad, so don't trust it yet.

## Try to break it

```python
print(positive("ভালো না") > 0.5)    # True
```

"ভালো না" means "not good", but the model says positive. It averages the words and hasn't learned what না does. Collect hard cases like these:

| Type | Example |
|---|---|
| Negation | ভালো না, খারাপ না |
| Mixed | খাবার ভালো, কিন্তু সেবা বাজে |
| Sarcasm | বাহ, দুই ঘণ্টা দেরি, দারুণ! |
| Bangla in English letters | khub bhalo chilo |
| New words, spelling mistakes, emoji | ভাল্লাগসে 😍 |

## The next step

Fine-tune a **pretrained** transformer that already knows Bangla, using a library such as Hugging Face Transformers. Such a model has read millions of sentences, so a few hundred labelled examples can go a long way. Compare it with your baseline on the same test set, and look at cost and speed too: the baseline runs on any laptop in milliseconds.

## Before anyone uses it

- Measure each class, and also each group: does it work for Bangla in English letters, or for dialects?
- Let a person check what the model isn't sure about.
- Never use a sentiment score to judge a student or a worker.
- Remove names and phone numbers from the texts.

## Practice

1. Add ten reviews with negation to the training data. Does "ভালো না" improve?
2. Why is an accuracy of 90% bad if 90% of your reviews are positive?
3. Build a version for another task: is a message a question or not?

*Answers: 1. It can, because না and similar words get a negative weight. But a model that only averages words still can't tell apart sentences with the same words in another order. 2. A program that always says "positive" gets the same. Look at precision and recall for each class.*

## What's next

Collect 200 real sentences for a problem that you care about, label them with a friend and see how often the two of you agree. Then continue with **Deep Learning: CNNs, RNNs & Transformers** and **NLP, Large Language Models & RAG**.
