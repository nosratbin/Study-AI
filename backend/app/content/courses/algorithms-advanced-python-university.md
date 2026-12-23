@module Module 1 · Analysis
@lesson Big-O and measuring time | 30
# Big-O and measuring time

A program that is quick with 100 records can take hours with a million. This course teaches you to predict that before it happens, and to write Python that other people can trust. You should already know functions, lists, dictionaries and classes.

## Counting steps

Here are two ways to check a list for duplicates:

```python
def has_duplicate_slow(items):
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if items[i] == items[j]:
                return True
    return False


def has_duplicate(items):
    seen = set()
    for item in items:
        if item in seen:
            return True
        seen.add(item)
    return False

print(has_duplicate_slow([4, 8, 4]), has_duplicate([4, 8, 5]))    # True False
```

With *n* different items, the first makes n(n − 1)/2 comparisons. The second does about *n* set lookups:

| n | Slow: comparisons | Fast: lookups |
|---|---|---|
| 10 | 45 | 10 |
| 1,000 | 499,500 | 1,000 |
| 1,000,000 | 499,999,500,000 | 1,000,000 |

## Big-O notation

**Big-O** describes how the work grows when the input grows. Keep the fastest-growing part and drop constant factors: n(n − 1)/2 becomes O(n²).

| Big-O | Name | If n doubles, the work… | Example |
|---|---|---|---|
| O(1) | Constant | stays the same | Reading `items[5]` |
| O(log n) | Logarithmic | grows by one step | Binary search |
| O(n) | Linear | doubles | Adding up a list |
| O(n log n) | Linearithmic | a little more than doubles | Good sorting |
| O(n²) | Quadratic | becomes 4 times as much | Comparing every pair |
| O(2ⁿ) | Exponential | is squared | Trying every subset |

## Reading it from code

- One loop over the data: O(n).
- A loop inside a loop, both over the data: O(n²).
- Two loops, one after the other: O(n) + O(n) = O(n).
- Halving the data at each step: O(log n).

Look for hidden loops. `x in my_list`, `my_list.insert(0, x)` and `sum(my_list)` each go through the list. Put one inside a loop and you have O(n²).

## Measuring

```python
from timeit import timeit

data = list(range(2000))
slow = timeit(lambda: has_duplicate_slow(data), number=3) / 3
fast = timeit(lambda: has_duplicate(data), number=3) / 3
print(slow > fast * 20)    # True
```

`timeit` runs the code several times. Exact times depend on your computer, so look at the ratio, and test several sizes: if doubling *n* makes the time four times as long, the code is probably quadratic.

## What Big-O leaves out

It ignores constant factors, so for small inputs a "worse" method can win. It also depends on the case: Big-O here means the worst case, unless we say otherwise. And memory counts too. `has_duplicate` is faster because it uses O(n) extra memory for the set. Trading memory for time is one of the most common choices in computing.

## Practice

1. Give the Big-O of finding the largest number in an unsorted list, and of printing every pair of students in a class.
2. A program takes 2 seconds for 10,000 records and is O(n²). About how long for 100,000?
3. What is hidden in `for name in names: if name not in result: result.append(name)`?

*Answers: 1. O(n) and O(n²). 2. The input is 10 times larger, so the work is 100 times larger: about 200 seconds. 3. `not in result` searches a list, so the whole is O(n²). Use a set, or `list(dict.fromkeys(names))`.*

@lesson Recursion | 30
# Recursion

A **recursive** function calls itself on a smaller version of the same problem. Every one needs two things:

1. A **base case** that it answers directly.
2. A **step** that moves towards the base case.

```python
def factorial(n):
    if n == 0:                       # base case
        return 1
    return n * factorial(n - 1)      # a smaller problem

print(factorial(5))    # 120
```

Python keeps each unfinished call on the **call stack**: `factorial(5)` waits for `factorial(4)`, which waits for `factorial(3)`, and so on. When the base case answers, the waiting calls finish in reverse order.

## Where it shines: nested data

Folders contain folders, and comments have replies. A loop doesn't know how deep the data goes. Recursion doesn't need to know.

```python
folder = {"notes.txt": 4, "photos": {"a.jpg": 120, "eid": {"b.jpg": 200}}, "cv.pdf": 90}

def total_size(item):
    if isinstance(item, int):        # a file: its size in KB
        return item
    return sum(total_size(child) for child in item.values())

print(total_size(folder))    # 414
```

## The trap of repeated work

The Fibonacci numbers start with 0 and 1, and each next one is the sum of the two before it.

```python
calls = 0

def fib(n):
    global calls
    calls += 1
    return n if n < 2 else fib(n - 1) + fib(n - 2)

print(fib(20), calls)    # 6765 21891
```

It takes 21,891 calls for a sum that you could do by hand in 19 additions, because it solves the same small problems again and again. The work grows exponentially. Save the answers and it disappears:

```python
from functools import cache

@cache
def fast_fib(n):
    return n if n < 2 else fast_fib(n - 1) + fast_fib(n - 2)

print(fast_fib(90))    # 2880067194370816120
```

This is called **memoisation**. You will meet it again under dynamic programming.

## Depth has a limit

Python stops at about 1,000 nested calls, to protect you from endless recursion:

```python
def count_down(n):
    return 0 if n == 0 else count_down(n - 1)

try:
    count_down(100_000)
except RecursionError:
    print("too deep")    # too deep
```

For long chains, use a loop. For deep trees, keep your own stack in a list:

```python
def total_size_loop(item):
    total, stack = 0, [item]
    while stack:
        x = stack.pop()
        if isinstance(x, int):
            total += x
        else:
            stack.extend(x.values())
    return total

print(total_size_loop(folder))    # 414
```

## Loop or recursion?

Use recursion when the data or the problem is itself nested: trees, folders, "split it in half" methods. Use a loop when you simply repeat something.

## Practice

1. Write `digit_sum(n)` with recursion: `digit_sum(2026)` is 10. Use `n // 10` and `n % 10`.
2. Write `depth(folder)`: how many levels of folders are there? The example above has 3.
3. What happens in `factorial(-1)`, and how would you fix it?

*Answers: 1. `return n if n < 10 else n % 10 + digit_sum(n // 10)`. 3. It never reaches 0, so you get a `RecursionError`. Check first and raise `ValueError` for negative numbers.*

@lesson Arrays, hash maps and sets | 30
# Arrays, hash maps and sets

Choosing the right container often matters more than clever code.

## Lists are arrays

A Python list keeps its items in numbered places next to each other in memory. So Python can jump straight to `items[5000]`. But inserting at the front means moving every other item one place.

| Operation on a list | Cost |
|---|---|
| `items[i]`, `items[i] = x` | O(1) |
| `items.append(x)`, `items.pop()` | O(1) on average |
| `items.insert(0, x)`, `items.pop(0)` | O(n) |
| `x in items` | O(n) |

Why "on average"? When the reserved space is full, Python copies the list to a larger one. That is rare enough that the average cost per `append` stays constant. This is called **amortised** O(1).

If you need both ends, use a `deque` (say "deck"):

```python
from collections import deque

queue = deque(["Asha", "Rafi"])
queue.append("Mina")
print(queue.popleft(), len(queue))    # Asha 2
```

## Hash maps

A dictionary is a **hash map**. Python turns the key into a number with `hash(key)`, and the number says where to look. It doesn't matter whether there are ten keys or ten million: finding, adding and deleting are O(1) on average.

Two keys can land in the same place, a **collision**. Python then checks further places, and compares the keys with `==` to be sure.

This is why keys must be **hashable**, which in practice means that they don't change:

```python
seats = {("A", 12): "Asha"}        # a tuple works as a key
try:
    seats[["A", 13]] = "Rafi"      # a list doesn't
except TypeError as problem:
    print("unhashable" in str(problem))    # True
```

## Sets

A set is like a dictionary with keys only. It gives you fast membership tests and the operations from maths:

```python
monday = {"Asha", "Rafi", "Mina"}
tuesday = {"Rafi", "Tuli"}
print(sorted(monday & tuesday))    # ['Rafi']
print(sorted(monday - tuesday))    # ['Asha', 'Mina']
print(len(monday | tuesday))       # 4
```

## Two patterns to know

**Counting.** `Counter` is a dictionary made for this:

```python
from collections import Counter

votes = ["cricket", "football", "cricket", "chess", "cricket", "football"]
print(Counter(votes).most_common(2))    # [('cricket', 3), ('football', 2)]
```

**Remember what you have seen.** Find two prices that add up to exactly ৳500. Comparing each pair is O(n²). With a dictionary, one pass is enough:

```python
def find_pair(prices, target):
    seen = {}
    for i, price in enumerate(prices):
        if target - price in seen:
            return seen[target - price], i
        seen[price] = i
    return None

print(find_pair([120, 340, 275, 160, 380], 500))    # (1, 3)
```

The question changed from "which later price fits?" to "have I already seen the price I need?".

## Choosing

| You need | Use |
|---|---|
| Items in order, by position | `list` |
| To add and remove at both ends | `deque` |
| To look something up by a key | `dict` |
| "Is it there?", or no duplicates | `set` |
| A fixed group of values, or a key | `tuple` |

## Practice

1. Two lists hold 50,000 phone numbers each. How do you find the common ones quickly?
2. Write `is_anagram(a, b)`: do two words have the same letters?
3. Group `["bat", "tab", "cat", "act"]` by their letters.

*Answers: 1. `set(a) & set(b)`. 2. `Counter(a) == Counter(b)`. 3. Use `"".join(sorted(word))` as the key in a dictionary of lists: bat and tab share "abt", cat and act share "act".*

@module Module 2 · Classic algorithms
@lesson Sorting and binary search | 30
# Sorting and binary search

## Sorting in Python

```python
marks = [72, 88, 65, 91]
print(sorted(marks))                   # [65, 72, 88, 91]
print(sorted(marks, reverse=True))     # [91, 88, 72, 65]
```

`sorted` returns a new list. `marks.sort()` changes the list itself and returns `None`. To sort records, give a `key`: a function that returns what to compare.

```python
students = [("Rafi", 88), ("Asha", 91), ("Mina", 88)]
by_mark = sorted(students, key=lambda s: (-s[1], s[0]))
print(by_mark)    # [('Asha', 91), ('Mina', 88), ('Rafi', 88)]
```

The tuple means: highest mark first, and for equal marks by name. Python's sort is **stable**: items that compare as equal keep their old order.

## How merge sort works

You will rarely write your own sort, but this one shows a powerful idea, **divide and conquer**: split the problem, solve the halves, combine the answers.

```python
def merge_sort(items):
    if len(items) <= 1:
        return items
    middle = len(items) // 2
    left, right = merge_sort(items[:middle]), merge_sort(items[middle:])
    merged, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    return merged + left[i:] + right[j:]

print(merge_sort([5, 2, 9, 1, 5, 6]))    # [1, 2, 5, 5, 6, 9]
```

You can halve *n* items about log₂ n times, and each level merges *n* items: O(n log n). A sort that works by comparing items can't do better in the worst case. Python's own sort is also O(n log n), and close to O(n) when the data is nearly in order.

## Binary search

To find a name in a sorted register, open the middle. Is the name before or after? Throw away the wrong half and repeat.

```python
def binary_search(items, target):
    low, high = 0, len(items) - 1
    while low <= high:
        middle = (low + high) // 2
        if items[middle] == target:
            return middle
        if items[middle] < target:
            low = middle + 1
        else:
            high = middle - 1
    return -1

rolls = [3, 8, 15, 21, 34, 55, 89]
print(binary_search(rolls, 34), binary_search(rolls, 20))    # 4 -1
```

A million items need at most 20 steps, because 2²⁰ is 1,048,576. The list **must be sorted**. If it isn't, you get wrong answers and no error message.

Python has it ready in `bisect`, which finds where a value belongs:

```python
from bisect import bisect_right

limits = [33, 40, 50, 60, 70, 80]
grades = ["F", "D", "C", "B", "A-", "A", "A+"]

def grade(mark):
    return grades[bisect_right(limits, mark)]

print(grade(32), grade(33), grade(79), grade(80))    # F D A A+
```

## Search the answer

Binary search also works without a list, when the possible answers go from "no" to "yes" only once. Example: boxes must be sent in order, on at most 3 trips. What is the smallest van that can do it?

```python
def trips(boxes, capacity):
    count, load = 1, 0
    for box in boxes:
        if load + box > capacity:
            count, load = count + 1, 0
        load += box
    return count

def smallest_van(boxes, max_trips):
    low, high = max(boxes), sum(boxes)
    while low < high:
        middle = (low + high) // 2
        if trips(boxes, middle) <= max_trips:
            high = middle
        else:
            low = middle + 1
    return low

print(smallest_van([4, 8, 5, 3, 9, 2], 3))    # 12
```

If a van of 12 works, every larger one works too. That single change from "no" to "yes" makes the search possible.

## Practice

1. Sort `["Dhaka", "Sylhet", "Khulna", "Bogura"]` by length, then by alphabet.
2. You search one unsorted list once. Should you sort it first? And if you search it 10,000 times?
3. How many steps at most for a sorted list of 1,000 items?

*Answers: 1. `sorted(cities, key=lambda c: (len(c), c))` gives Dhaka, Bogura, Khulna, Sylhet. 2. Once: no, a plain search is O(n) and sorting costs more. Many times: yes, or use a set if you only need "is it there?". 3. 10, because 2¹⁰ = 1,024.*

@lesson Graphs: BFS, DFS and shortest paths | 40
# Graphs: BFS, DFS and shortest paths

A **graph** is a set of things (**nodes**) with links between them (**edges**): cities and roads, people and friendships, web pages and links, courses and the courses you need first.

## Storing a graph

Use a dictionary: each node maps to its neighbours.

```python
friends = {
    "Asha": ["Rafi", "Mina"],
    "Rafi": ["Asha", "Tuli"],
    "Mina": ["Asha", "Tuli"],
    "Tuli": ["Rafi", "Mina", "Joy"],
    "Joy": ["Tuli"],
}
```

This graph is **undirected**: each link goes both ways, so it appears twice. In a **directed** graph, such as "follows", a link has one direction.

## Breadth-first search

**BFS** visits the start, then everything one step away, then two steps, like a wave in a pond. So the first time it reaches a node, it has used the smallest number of steps.

```python
from collections import deque

def shortest_path(graph, start, goal):
    came_from = {start: None}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        if node == goal:
            path = []
            while node is not None:
                path.append(node)
                node = came_from[node]
            return path[::-1]
        for neighbour in graph[node]:
            if neighbour not in came_from:
                came_from[neighbour] = node
                queue.append(neighbour)
    return None

print(shortest_path(friends, "Asha", "Joy"))    # ['Asha', 'Rafi', 'Tuli', 'Joy']
```

`came_from` does two jobs. It remembers which nodes we have seen, so that a circle doesn't trap us, and it lets us walk back to build the path. The cost is O(V + E): every node and every edge once.

## Depth-first search

**DFS** follows one way as far as it can, then goes back. It suits questions about structure: what is connected, is there a circle, what comes before what.

```python
def reachable(graph, start):
    seen, stack = set(), [start]
    while stack:
        node = stack.pop()
        if node not in seen:
            seen.add(node)
            stack.extend(graph[node])
    return seen

print(len(reachable(friends, "Joy")))    # 5
```

The only real difference is the container: BFS takes the oldest item from a queue, and DFS takes the newest from a stack.

## An order for tasks

Some courses need others first. Python can find an order in which that always works, a **topological sort**:

```python
from graphlib import TopologicalSorter

needs = {"Deep Learning": ["ML"], "ML": ["Python", "Maths"], "Python": [], "Maths": []}
order = list(TopologicalSorter(needs).static_order())
print(order.index("Python") < order.index("ML") < order.index("Deep Learning"))    # True
```

If two courses need each other, it raises a `CycleError`.

## Roads with different lengths: Dijkstra

BFS counts steps. On a map, two short roads can be better than one long road. **Dijkstra's algorithm** always continues from the closest node that it hasn't finished. A **heap** gives us the smallest item in O(log n).

```python
import heapq

minutes = {      # travel times, invented for this example
    "Home": {"Bazar": 5, "Station": 15},
    "Bazar": {"Home": 5, "Station": 7, "College": 20},
    "Station": {"Home": 15, "Bazar": 7, "College": 8},
    "College": {"Bazar": 20, "Station": 8},
}

def dijkstra(graph, start):
    best = {start: 0}
    heap = [(0, start)]
    while heap:
        time, node = heapq.heappop(heap)
        if time > best[node]:
            continue                     # an old, slower entry
        for neighbour, cost in graph[node].items():
            new = time + cost
            if new < best.get(neighbour, float("inf")):
                best[neighbour] = new
                heapq.heappush(heap, (new, neighbour))
    return best

print(dijkstra(minutes, "Home"))    # {'Home': 0, 'Bazar': 5, 'Station': 12, 'College': 20}
```

The best way to the college is Home → Bazar → Station → College: 5 + 7 + 8 = 20 minutes. Going Bazar → College directly takes 25.

Dijkstra needs costs that are never negative. If costs can be negative, use the Bellman–Ford algorithm.

## Which one?

| Question | Use |
|---|---|
| Fewest steps | BFS |
| Smallest total cost, no negative costs | Dijkstra |
| Is it connected? Is there a circle? | DFS or BFS |
| In which order? | Topological sort |

## Practice

1. Change `shortest_path` to return the number of steps from the start to every node.
2. A robot moves up, down, left and right on a grid with walls. What are the nodes and the edges?
3. Why is it wrong to use BFS for the cheapest bus journey?

*Answers: 1. Keep a dictionary `steps`, with `steps[neighbour] = steps[node] + 1`. 2. Each free square is a node, with edges to the free squares next to it. 3. BFS finds the fewest buses, and the journey with the fewest buses may cost more.*

@lesson Dynamic programming | 40
# Dynamic programming

**Dynamic programming** (DP) solves a big problem by solving each smaller one once and saving the answer. It fits when two things are true:

1. The best answer is built from best answers to smaller problems.
2. The same smaller problems come back many times.

## Coins: when greedy fails

You have coins of ৳1, ৳5 and ৳8, and want ৳10 with as few coins as possible. The **greedy** way always takes the biggest coin: 8 + 1 + 1, three coins. But 5 + 5 needs only two.

Ask a smaller question: what is the best for each amount from 0 up? If the last coin is *c*, the rest is the best answer for `amount − c`, which we already know.

```python
def fewest_coins(coins, amount):
    best = [0] + [float("inf")] * amount
    for value in range(1, amount + 1):
        for coin in coins:
            if coin <= value:
                best[value] = min(best[value], best[value - coin] + 1)
    return best[amount]

print(fewest_coins([1, 5, 8], 10))    # 2
print(fewest_coins([5, 8], 7))        # inf
```

`inf` means that it can't be done. The cost is O(amount × number of coins).

## Two directions

- **Top-down**: write the recursion and add `@cache`. It is close to how you think about the problem.
- **Bottom-up**: fill a table from the smallest problem up, as above. It is usually faster and has no recursion limit.

```python
from functools import cache

def fewest_coins_top_down(coins, amount):
    @cache
    def best(value):
        if value == 0:
            return 0
        return min((best(value - c) + 1 for c in coins if c <= value), default=float("inf"))
    return best(amount)

print(fewest_coins_top_down((1, 5, 8), 10))    # 2
```

## The knapsack

You have 10 hours before the exams. Each topic takes some hours and brings some marks. Which topics should you study?

| Topic | Hours | Marks |
|---|---|---|
| Algebra | 5 | 10 |
| Physics | 4 | 40 |
| ICT | 6 | 30 |
| English | 3 | 50 |

For each topic you have two choices: skip it or take it. `best[h]` is the most marks possible with *h* hours.

```python
topics = [("Algebra", 5, 10), ("Physics", 4, 40), ("ICT", 6, 30), ("English", 3, 50)]

def most_marks(topics, hours):
    best = [0] * (hours + 1)
    for name, cost, marks in topics:
        for h in range(hours, cost - 1, -1):         # from high to low
            best[h] = max(best[h], best[h - cost] + marks)
    return best[hours]

print(most_marks(topics, 10))    # 90
```

The answer is Physics and English: 7 hours, 90 marks. The inner loop runs from high to low so that each topic counts only once. From low to high, you could study the same topic twice.

## Comparing two texts

**Edit distance** is the smallest number of letters to add, remove or change to turn one word into another. Spelling checkers use this idea.

```python
def edit_distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        previous, row = row, [i]
        for j, y in enumerate(b, 1):
            row.append(min(previous[j] + 1,              # remove x
                           row[j - 1] + 1,               # add y
                           previous[j - 1] + (x != y)))  # keep or change
    return row[-1]

print(edit_distance("recieve", "receive"))    # 2
print(edit_distance("color", "colour"))       # 1
```

## A recipe

1. Say in words what one table entry means. This is the hardest and most important step.
2. Write how an entry follows from smaller ones.
3. Fill in the base cases.
4. Choose an order in which the smaller ones are ready first.
5. Test against a simple slow solution that tries everything, on small inputs.

## Practice

1. You climb stairs one or two at a time. In how many ways can you climb 5 stairs?
2. In how many different ways can you pay ৳10 with ৳1, ৳5 and ৳8 coins, if the order doesn't matter?
3. What does the table entry `best[h]` mean at the end of the knapsack?

*Answers: 1. ways(n) = ways(n − 1) + ways(n − 2), which gives 1, 2, 3, 5, 8: 8 ways. 2. Four: ten 1s; one 5 and five 1s; two 5s; one 8 and two 1s. 3. The most marks that you can get with at most h hours from all the topics.*

@module Module 3 · Professional Python
@lesson Type hints and dataclasses | 30
# Type hints and dataclasses

In a small script you remember what each variable holds. In a project with 50 files and four people, you don't. **Type hints** write it down.

```python
def average(marks: list[float]) -> float:
    return sum(marks) / len(marks)

def find_phone(book: dict[str, str], name: str) -> str | None:
    return book.get(name)

print(average([70, 80, 90]))    # 80.0
```

`str | None` says that there may be no answer, so the caller must deal with that.

Python **doesn't check** hints when the program runs. They help your editor, your readers and a **type checker** such as mypy or Pyright:

```python
# report.py
def find_phone(book: dict[str, str], name: str) -> str | None:
    return book.get(name)

phone = find_phone({"Asha": "0170"}, "Asha")
print(phone.replace("0", "+880", 1))    # +880170
```

```bash
pip install mypy
mypy report.py
```

mypy reports that `None` has no attribute `replace`. It has found a crash that would happen for the first unknown name, before any user does.

## Dataclasses

A class that mainly holds data needs a lot of repeated code. `@dataclass` writes it for you:

```python
from dataclasses import dataclass, field

@dataclass
class Student:
    name: str
    roll: int
    marks: list[int] = field(default_factory=list)

    @property
    def average(self) -> float | None:
        return sum(self.marks) / len(self.marks) if self.marks else None

asha = Student("Asha", 12, [80, 91])
print(asha)                                      # Student(name='Asha', roll=12, marks=[80, 91])
print(asha == Student("Asha", 12, [80, 91]))     # True
print(asha.average, Student("Rafi", 13).average) # 85.5 None
```

You get `__init__`, a readable `__repr__` and `==`. For a list as a default, use `default_factory`, which makes a new list for each student. A normal function doesn't protect you from this old trap:

```python
def add_mark(mark, marks=[]):      # one list, shared by all calls
    marks.append(mark)
    return marks

add_mark(80)
print(add_mark(90))    # [80, 90]
```

Use `marks=None` and create the list inside the function.

## Values that can't change

```python
@dataclass(frozen=True)
class Money:
    poisha: int

    def __add__(self, other: "Money") -> "Money":
        return Money(self.poisha + other.poisha)

    def __str__(self) -> str:
        return f"৳{self.poisha // 100}.{self.poisha % 100:02d}"

print(Money(19900) + Money(550))    # ৳204.50
```

A `frozen` dataclass gives an error when you try to change it, and you can use it as a dictionary key. Money as whole poisha also avoids rounding errors.

## Fixed choices

```python
from enum import Enum

class Status(Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    REVIEWED = "reviewed"

print(Status("submitted") is Status.SUBMITTED)    # True
```

A typing mistake in a plain string passes silently. `Status("submited")` raises a `ValueError` at once.

## Describing behaviour

A `Protocol` says "anything that has these methods", without inheritance:

```python
from typing import Protocol

class Sender(Protocol):
    def send(self, to: str, text: str) -> None: ...

def remind(sender: Sender, phone: str) -> None:
    sender.send(phone, "Your class starts at 4 pm.")

class Printer:
    def send(self, to: str, text: str) -> None:
        print(f"{to}: {text}")

remind(Printer(), "0170")    # 0170: Your class starts at 4 pm.
```

In a test you pass a fake sender, and in production one that sends real messages.

## Where to start

Add hints to the functions that other files use. Hints on every small local variable add noise and little value. Data from outside, such as JSON or a form, needs a real check while the program runs: hints don't do that, and libraries such as Pydantic do.

## Practice

1. Write a dataclass `Book` with a title, a price in poisha and an optional author.
2. Add a type hint for a function that takes a list of students and returns a dictionary from roll to name.
3. Why is `average` a property, and not a field that you fill in?

*Answers: 2. `def by_roll(students: list[Student]) -> dict[int, str]:`. 3. A saved average becomes wrong when someone adds a mark. A property is calculated each time.*

@lesson Iterators, generators and context managers | 35
# Iterators, generators and context managers

## What `for` really does

A `for` loop asks the object for an **iterator** and then calls `next` until it is finished:

```python
letters = iter(["ক", "খ"])
print(next(letters))              # ক
print(next(letters))              # খ
print(next(letters, "finished"))  # finished
```

Without the second argument, `next` raises `StopIteration` at the end. The loop catches it for you.

## Generators

A function with `yield` is a **generator**. It gives one value, pauses, and continues from the same place when you ask for the next one.

```python
def countdown(n):
    while n > 0:
        yield n
        n -= 1

print(list(countdown(3)))    # [3, 2, 1]
```

Nothing is calculated until you ask. So the data can be larger than your memory, or even endless:

```python
from itertools import count, islice, takewhile

squares = (n * n for n in count(1))                  # a generator expression
print(list(islice(squares, 5)))                      # [1, 4, 9, 16, 25]
print(sum(takewhile(lambda s: s < 50, (n * n for n in count(1)))))    # 140
```

## A pipeline

A log file of 20 GB doesn't fit into memory. Generators pass one line at a time through each step:

```python
import io

log = io.StringIO("""INFO start
ERROR payment timeout
INFO ok
ERROR disk full
""")                                 # stands in for open("app.log")

def errors(lines):
    for line in lines:
        if line.startswith("ERROR"):
            yield line.removeprefix("ERROR").strip()

for message in errors(log):
    print(message)
```

```text
payment timeout
disk full
```

An open file is itself an iterator over its lines, so `errors(open_file)` works in the same way.

**A generator works once.** After you have gone through it, it is empty:

```python
numbers = (n for n in [1, 2, 3])
print(sum(numbers), sum(numbers))    # 6 0
```

If you need the values again, make a list.

## Context managers

Files, database connections and locks must be closed, even after an error. `with` guarantees it. You can write your own with a generator:

```python
from contextlib import contextmanager
from time import perf_counter

@contextmanager
def timer(label):
    start = perf_counter()
    try:
        yield
    finally:
        print(label, "took", "less" if perf_counter() - start < 5 else "more", "than 5 seconds")

with timer("Sum"):
    total = sum(range(1000))
```

```text
Sum took less than 5 seconds
```

The code before `yield` runs at the start, your block runs at the `yield`, and `finally` runs at the end in every case.

A useful one replaces a file only when the writing worked. If the program crashes half-way, the old file stays whole:

```python
import os, tempfile

@contextmanager
def safe_write(path):
    temporary = f"{path}.tmp"
    try:
        with open(temporary, "w", encoding="utf-8") as f:
            yield f
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)

path = os.path.join(tempfile.mkdtemp(), "marks.txt")
with safe_write(path) as f:
    f.write("Asha 80")
try:
    with safe_write(path) as f:
        f.write("Asha")
        raise ValueError("power cut")
except ValueError:
    pass
print(open(path, encoding="utf-8").read())    # Asha 80
```

## Decorators

A **decorator** wraps a function to add something to it. You have already used `@cache` and `@dataclass`.

```python
from functools import wraps

def retry(times):
    def decorate(function):
        @wraps(function)                   # keep the name and the help text
        def wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return function(*args, **kwargs)
                except ConnectionError:
                    if attempt == times:
                        raise
        return wrapper
    return decorate

tries = 0

@retry(times=3)
def fetch():
    global tries
    tries += 1
    if tries < 3:
        raise ConnectionError
    return "data"

print(fetch(), tries)    # data 3
```

For real network calls, also wait a little longer before each new attempt, and repeat only actions that are safe to repeat.

## Practice

1. Write a generator `batches(items, size)` that gives lists of up to `size` items.
2. Why does `len(countdown(3))` fail?
3. When is a list better than a generator?

*Answers: 1. `for i in range(0, len(items), size): yield items[i:i + size]`. Python 3.12 and newer also have `itertools.batched`, which gives tuples. 2. A generator doesn't know how many values will come. 3. When you need the length, a position, or the values more than once, and they fit in memory.*

@lesson Testing with pytest | 30
# Testing with pytest

You test your code already: you run it and look. An **automated test** does the same in a second, every time, and never forgets a case.

```bash
pip install pytest
```

## First tests

```python
# marks.py
def grade(mark):
    if not 0 <= mark <= 100:
        raise ValueError(f"mark must be from 0 to 100, got {mark}")
    for limit, name in [(80, "A+"), (70, "A"), (60, "A-"), (50, "B"), (40, "C"), (33, "D")]:
        if mark >= limit:
            return name
    return "F"
```

```python
# test_marks.py
import pytest
from marks import grade


def test_top_grade():
    assert grade(95) == "A+"


@pytest.mark.parametrize("mark, expected", [
    (100, "A+"), (80, "A+"), (79, "A"), (33, "D"), (32, "F"), (0, "F"),
])
def test_edges(mark, expected):
    assert grade(mark) == expected


@pytest.mark.parametrize("bad", [-1, 101])
def test_impossible_marks(bad):
    with pytest.raises(ValueError):
        grade(bad)
```

```bash
python -m pytest -q
```

pytest finds files named `test_*.py` and functions named `test_*`. You should see `9 passed`: one, plus six, plus two. When an `assert` fails, pytest shows the values on both sides.

## Test the edges

Most bugs live where a rule changes. If the limit is 80, test 80 and 79. Also try: an empty list, one item, zero, negative numbers, very long text, Bangla text, duplicates and `None`.

## Fixtures

A **fixture** prepares something that several tests need. A test asks for it by name:

```python
# test_register.py
import json
import pytest


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def register(tmp_path):
    path = tmp_path / "register.json"
    path.write_text(json.dumps({"আশা": 80}), encoding="utf-8")
    return path


def test_loads_bangla_names(register):
    assert load(register) == {"আশা": 80}


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load(tmp_path / "nothing.json")
```

`tmp_path` is a fixture that comes with pytest: a new empty folder for each test.

## Code that is hard to test

This function depends on today's date, so a test that passes today can fail tomorrow:

```python
from datetime import date

def is_late(due):
    return date.today() > due
```

Pass the changing part in:

```python
def is_late(due, today=None):
    return (today or date.today()) > due

print(is_late(date(2026, 3, 1), today=date(2026, 3, 2)))    # True
print(is_late(date(2026, 3, 1), today=date(2026, 3, 1)))    # False
```

Do the same with random numbers, the network and payments: give the function an object that does the work, and in a test give it a simple fake. If you can't change the code, pytest's `monkeypatch` fixture can replace a part during a test.

## A bug is a missing test

When you find a bug: write a test that shows it, see it fail, fix the code, see it pass. The bug can't come back without anyone noticing.

## How much is enough?

**Coverage** (`pip install pytest-cov`, then `pytest --cov`) shows which lines your tests ran. Low coverage tells you something is untested. High coverage doesn't prove the tests are good: a test without an `assert` covers lines and checks nothing. Aim your effort at the code where a mistake would hurt.

## Practice

1. Write tests for `find_pair` from the lesson on hash maps. Which edges do you choose?
2. Test your `merge_sort` against `sorted` with 200 random lists.
3. A test fails about once in ten runs. Name three possible causes.

*Answers: 1. For example: no pair, an empty list, two equal prices such as `[250, 250]`, and one price of 250 alone, which must not pair with itself. 2. Fix the random seed, so that a failure can be repeated. 3. The time or date, random numbers, the network, the order of the tests, or two tests that share data.*

@lesson Profiling and speeding up code | 35
# Profiling and speeding up code

People guess badly about which part of a program is slow. So follow this order: make it correct, **measure**, change one thing, measure again.

## Find the slow part

A **profiler** counts the calls and the time in each function:

```python
import cProfile, io, pstats

def clean(names):
    return [n.strip().title() for n in names]

def unique(names):
    result = []
    for n in names:
        if n not in result:
            result.append(n)
    return result

def report(names):
    return len(unique(clean(names)))

names = [f" student {i} " for i in range(3000)]
profiler = cProfile.Profile()
profiler.enable()
report(names)
profiler.disable()

text = io.StringIO()
pstats.Stats(profiler, stream=text).sort_stats("tottime").print_stats(1)
print("unique" in text.getvalue())    # True
```

For a whole script, run `python -m cProfile -s tottime script.py`. Two columns matter most: `tottime` is the time inside the function itself, and `cumtime` includes the functions that it calls. Here `unique` takes almost all the time.

If a part takes 5% of the time, making it endlessly fast saves only 5%. If a part takes 90%, making it twice as fast saves 45%. Work on the big one.

## First: a better algorithm

`n not in result` searches a list inside a loop, so `unique` is O(n²). This does the same work in O(n) and keeps the order:

```python
def unique_fast(names):
    return list(dict.fromkeys(names))

print(unique_fast(["b", "a", "b"]))                          # ['b', 'a']
print(unique_fast(clean(names)) == unique(clean(names)))     # True
```

The last line matters: check that the fast version gives the same answers.

## Second: do less

- **Don't repeat work.** Move what doesn't change out of the loop. Save results with `@cache` when a function with the same input is called often.
- **Don't fetch one by one.** One database query for 500 students is far faster than 500 queries. The same holds for files and web requests.
- **Stop early.** `any(...)` stops at the first true value.

## Third: let fast code do the loop

Python's built-in functions and NumPy run their loops in compiled code:

```python
import numpy as np
from timeit import timeit

values = list(range(200_000))
array = np.arange(200_000)

def with_loop():
    total = 0
    for v in values:
        total += v * v
    return total

assert with_loop() == int((array * array).sum())
loop_time = timeit(with_loop, number=5)
numpy_time = timeit(lambda: (array * array).sum(), number=5)
print(numpy_time * 5 < loop_time)    # True
```

NumPy is often ten or more times faster for work on large arrays of numbers. For ten numbers, it is slower than a plain list. Note that NumPy integers have a fixed size and can overflow, while Python's own integers grow as needed.

## Waiting or calculating?

| Your program is… | Example | What helps |
|---|---|---|
| Waiting | Downloads, databases | Threads or `asyncio` |
| Calculating | Big loops in Python | NumPy, or several processes |

In standard Python, only one thread runs Python code at a time (the **GIL**), so threads don't speed up calculations. They help a lot while waiting:

```python
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter, sleep

def download(n):
    sleep(0.2)             # stands in for a slow website
    return n * 10

start = perf_counter()
with ThreadPoolExecutor(max_workers=5) as pool:
    results = list(pool.map(download, range(5)))
print(results, perf_counter() - start < 0.9)    # [0, 10, 20, 30, 40] True
```

One after the other, this would take at least a second. For calculations, `ProcessPoolExecutor` uses several processor cores. Newer versions of Python also have a separate "free-threaded" build without the GIL. Check that your libraries support it before you rely on it.

## Memory

A list of a million numbers needs many megabytes, and a generator needs almost nothing:

```python
import sys
print(sys.getsizeof([0] * 1_000_000) > 7_000_000)          # True
print(sys.getsizeof(n for n in range(1_000_000)) < 1_000)  # True
```

`tracemalloc`, in the standard library, shows which lines use the most memory.

## When to stop

Set a target first, such as "the report opens in under 2 seconds". When you reach it, stop. Faster code is often harder to read, and somebody has to maintain it.

## Practice

1. A script takes 60 seconds: 48 in the database, 9 in one loop, 3 elsewhere. You can make one part three times as fast. Which one, and what is the new total?
2. Profile one of your own scripts. Was your guess right?
3. Why is `text += line` in a loop over a million lines a risk, and what do you use instead?

*Answers: 1. The database: 48 becomes 16, so the total is 28 seconds. The loop would only bring it to 54. 3. Each `+=` may copy all the text so far, which can become O(n²). Collect the lines in a list and use `"".join(lines)`.*

## What's next

Solve one small problem a day for a month, and write down its Big-O before you run it. Then continue with **Machine Learning & Reinforcement Learning**, or use your testing skills in **Full-Stack Web Apps**.
