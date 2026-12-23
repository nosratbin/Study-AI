@module Module 1 · Thinking in steps
@lesson What is an algorithm? | 15
# What is an algorithm?

An **algorithm** is a list of clear steps that solves a problem. You already use many: a recipe, the way to school, long division. A program is an algorithm written in a language that a computer understands.

## Making tea

> Make tea.

You know what this means. A robot doesn't. It needs:

1. Pour 1 cup of water into the pot.
2. Heat the water until it boils.
3. Add 1 teaspoon of tea leaves.
4. Wait 3 minutes.
5. Pour the tea through a strainer into the cup.

Try to swap steps 2 and 5. The **order** matters.

## What makes a good algorithm?

| It is… | Bad example |
|---|---|
| **Clear**: only one meaning | "Add some sugar" |
| **In order** | "Eat the egg. Boil the egg." |
| **Finite**: it stops | "Stir." For how long? |
| **Correct for every case** | It works for 5 numbers but not for 1 |

## The three building blocks

Every program, even a big game, is built from three patterns:

- **Sequence**: do one step after another.
- **Selection**: *if* it rains, take an umbrella, *otherwise* take a cap.
- **Repetition**: *repeat* until the bucket is full.

## Finding the tallest student

Twenty students stand in a row. You may look at only one at a time. How do you find the tallest?

1. Remember the height of the first student as "tallest so far".
2. Go to the next student.
3. If this student is taller, remember the new height.
4. Repeat steps 2 and 3 until nobody is left.
5. The height that you remember is the answer.

With the heights 150, 148, 156, 151, 160 your memory changes like this: 150 → 150 → 156 → 156 → 160.

In Python, it looks almost the same:

```python
heights = [150, 148, 156, 151, 160]
tallest = heights[0]
for h in heights:
    if h > tallest:
        tallest = h
print(tallest)    # 160
```

You don't need to know Python for this course. The code is here to show you that the thinking comes first and the language second.

## Some ways are faster

You look for a name in a printed phone book with 1,000 names.

- **One by one** from the start: up to 1,000 looks.
- **In the middle**: open the book at the middle. Is the name before or after? Throw away the wrong half. Repeat. After 10 looks at most, you have it.

This second way is called **binary search**. It works only because the book is sorted. For a million names it needs only 20 looks.

## Practice

1. Write an algorithm for brushing your teeth in at most 8 steps. Let a friend follow it word by word. What went wrong?
2. Change the "tallest" algorithm so that it finds the shortest student.
3. I think of a number from 1 to 100. You guess, and I say "higher" or "lower". What is the best first guess?

*Answers: 2. Remember "shortest so far", and replace it if the next student is shorter. 3. 50, because it cuts the possibilities in half.*

@lesson Flowcharts | 15
# Flowcharts

A **flowchart** draws an algorithm. You see at once where the way divides and where it goes back.

## The shapes

| Shape | Meaning | Example |
|---|---|---|
| Rounded box | Start or end | Start |
| Rectangle | Do something | Add 1 to the count |
| Slanted box | Input or output | Ask for the age |
| Diamond | A question with yes or no | Age 18 or more? |
| Arrow | Go on here | |

A rectangle has **one** arrow going out. A diamond has **two**: yes and no.

## A decision

```text
          ( Start )
              |
     / Ask for the mark /
              |
      < Mark 33 or more? >
        |yes          |no
   / Say "Pass" /  / Say "Try again" /
        |             |
        +------+------+
               |
            ( End )
```

Follow it with your finger for the marks 50, 33 and 20. What comes out? Pass, pass, try again. Always test the **border** (33), because most mistakes hide there.

## A loop

An arrow that goes **back** makes a loop:

```text
          ( Start )
              |
       [ count = 1 ]
              |
   +--> < count 5 or less? > --no--> ( End )
   |          |yes
   |    / Show count /
   |          |
   +--- [ Add 1 to count ]
```

This shows 1, 2, 3, 4, 5. What happens if you forget the box "Add 1 to count"? The count stays 1, the answer is always yes, and it never ends. This is an **endless loop**, a very common mistake.

## Follow it with a table

To test a flowchart, write down the values after each round. This is called a **trace table**:

| Round | count | 5 or less? | Shown |
|---|---|---|---|
| 1 | 1 | yes | 1 |
| 2 | 2 | yes | 2 |
| 3 | 3 | yes | 3 |
| 4 | 4 | yes | 4 |
| 5 | 5 | yes | 5 |
| 6 | 6 | no | |

You play the computer, with a pencil. Programmers do exactly this when they look for a mistake.

## Drawing well

1. Write the steps as a list first.
2. Start at the top and go down.
3. Write a real question in each diamond, with yes and no at the arrows.
4. Check that every way reaches the end.
5. If the chart is larger than a page, cut it into parts with names, such as "Check the password".

## Practice

1. Draw a flowchart for crossing a street with a traffic light.
2. Draw one for a rickshaw fare: up to 2 km it costs ৳40, for more it costs ৳70. Which distances do you test?
3. What does this do? Start with total = 0 and n = 1. While n is 4 or less: add n to total, and add 1 to n. Then show total.

*Answers: 2. For example 1, 2 and 3 km, because 2 is the border. 3. It adds 1 + 2 + 3 + 4 and shows 10.*

@lesson Finding and fixing mistakes | 20
# Finding and fixing mistakes

A mistake in a program is a **bug**, and finding and removing it is **debugging**. Professional programmers spend a large part of their time on this. A bug doesn't mean that you are bad at it. It means that you are programming.

## Three kinds of mistakes

| Kind | What happens | Compare it with |
|---|---|---|
| **Syntax error** | The program doesn't even start | A sentence without a verb |
| **Runtime error** | It starts and then stops | "Turn left" where there is no road |
| **Logic error** | It runs, but the answer is wrong | A perfect way to the wrong house |

The third kind is the hardest, because nobody tells you.

## Example: the average

A friend calculates the average of 60, 70 and 80:

```python
average = 60 + 70 + 80 / 3
print(round(average, 1))    # 156.7
```

It runs, but 156.7 can't be right: the average must lie between the smallest and the largest number. The reason: division comes before addition, so only 80 was divided by 3. Brackets repair it:

```python
average = (60 + 70 + 80) / 3
print(average)    # 70.0
```

The lesson: **estimate the answer before you calculate**. Then you notice when something is wrong.

## A plan for detectives

1. **Make it happen again.** With which input does it go wrong?
2. **Make it small.** Does it also happen with 3 numbers, and not only with 300?
3. **Say what you expect** and what you get.
4. **Look in the middle.** Is the value still right halfway through? Then the bug is in the second half. Again you halve the problem.
5. **Change one thing**, then test.
6. **Test the old cases too.** Perhaps your repair broke something else.

## One too many, one too few

How many days are there from 5 March to 9 March, if both days count? 9 − 5 = 4, but on your fingers you count 5, 6, 7, 8, 9: that is **5** days. The right rule is last − first + 1.

A fence 10 metres long with a post every 2 metres needs 6 posts and not 5. Programmers call this an **off-by-one error**, and it happens to everyone.

## Test the edges

When you test, don't try only normal values. A program that divides sweets among children should also be tried with:

- 1 child
- 0 children (you can't divide by zero!)
- more children than sweets
- a very large number

## Explain it to a duck

Some programmers keep a rubber duck on the desk and explain their program to it, line by line. Often they find the bug in the middle of a sentence. A brother, a friend or a cat works as well.

## Practice

1. This should find the total price of 3 pens at ৳10 and 2 books at ৳50: `3 + 10 * 2 + 50`. What does it give, and how do you repair it?
2. You read from page 12 to page 20. How many pages did you read?
3. A program says that someone born in 2012 is −14 years old in 2026. What was probably mixed up?

*Answers: 1. It gives 3 + 20 + 50 = 73. Right is 3 * 10 + 2 * 50 = 130. 2. 20 − 12 + 1 = 9. 3. It calculated 2012 − 2026 and not 2026 − 2012.*

@module Module 2 · Logic
@lesson True, false, AND, OR, NOT | 20
# True, false, AND, OR, NOT

A computer decides with **statements** that are either **true** or **false**. "Dhaka is the capital of Bangladesh" is true. "7 is larger than 9" is false. "Mangoes taste better than jackfruit" is an opinion, and no computer can decide it for you. This kind of logic is named after George Boole: **Boolean logic**.

## Comparing

| Sign | Meaning | Example | Result |
|---|---|---|---|
| `>` | larger than | 5 > 3 | true |
| `<` | smaller than | 5 < 3 | false |
| `>=` | larger or equal | 5 >= 5 | true |
| `==` | equal | 5 == 6 | false |
| `!=` | not equal | 5 != 6 | true |

Why two signs for "equal"? In many programming languages, one `=` means "put this value into the box", and `==` means "are they equal?".

## AND

**Both** parts must be true.

> You may go out if your homework is done AND it isn't raining.

Homework done, but rain? You stay at home.

## OR

**At least one** part must be true.

> You get a discount if you are a student OR older than 60.

What if a student is 65? Also a discount. In logic, OR includes "both". In daily life we sometimes mean "only one of them": "Do you want tea or coffee?"

## NOT

NOT turns the truth around. NOT true is false.

> NOT (it is raining) means that it isn't raining.

## Together

A computer works through brackets first, then NOT, then AND, then OR. Use brackets, so that people understand it as well.

```python
age = 14
has_ticket = True
with_parent = False

print(has_ticket and age >= 12)                    # True
print(has_ticket and (age >= 18 or with_parent))   # False
print(not has_ticket)                              # False
```

Look at the second line: 14 >= 18 is false and `with_parent` is false, so the bracket is false. True AND false is false.

## Between two numbers

"The mark lies between 60 and 69" has two parts: mark >= 60 **AND** mark <= 69. With OR, every number in the world would pass. Try 5: 5 >= 60 is false, but 5 <= 69 is true.

## The opposite

What is the opposite of "It is hot and dry"? Not "It is not hot and not dry"! One of them failing is enough:

- NOT (A AND B) = (NOT A) OR (NOT B)
- NOT (A OR B) = (NOT A) AND (NOT B)

These are **De Morgan's laws**. If the rule "you need a ticket and a passport" isn't fulfilled, then the ticket is missing **or** the passport is missing (or both).

## Practice

1. True or false: (3 < 5) AND (2 > 4). And with OR?
2. Write as logic: "Children under 5 and people over 65 travel free."
3. What is the opposite of "I have a pen or a pencil"?

*Answers: 1. False. With OR, true. 2. age < 5 OR age > 65. The sentence says "and", but nobody is both! 3. I have no pen and no pencil.*

@lesson Truth tables | 20
# Truth tables

How can you be sure that a rule is right in **every** case? Write all the cases down. That is a **truth table**. We write 1 for true and 0 for false.

## The three basic tables

| A | B | A AND B | A OR B |
|---|---|---|---|
| 0 | 0 | 0 | 0 |
| 0 | 1 | 0 | 1 |
| 1 | 0 | 0 | 1 |
| 1 | 1 | 1 | 1 |

| A | NOT A |
|---|---|
| 0 | 1 |
| 1 | 0 |

## How many rows?

Each statement has two possibilities. So each new statement doubles the rows: 1 statement has 2 rows, 2 have 4, 3 have 8, and 10 have 1,024.

To forget none, count in binary: 000, 001, 010, 011, 100, 101, 110, 111.

## Step by step

The rule for a school's computer room: "You may enter if a teacher is there (T), or if you have a pass (P) and it isn't lunchtime (L)."

T OR (P AND NOT L)

| T | P | L | NOT L | P AND NOT L | Result |
|---|---|---|---|---|---|
| 0 | 0 | 0 | 1 | 0 | **0** |
| 0 | 0 | 1 | 0 | 0 | **0** |
| 0 | 1 | 0 | 1 | 1 | **1** |
| 0 | 1 | 1 | 0 | 0 | **0** |
| 1 | 0 | 0 | 1 | 0 | **1** |
| 1 | 0 | 1 | 0 | 0 | **1** |
| 1 | 1 | 0 | 1 | 1 | **1** |
| 1 | 1 | 1 | 0 | 0 | **1** |

You are allowed in 5 of the 8 cases. Give each part of the rule its own column, and it stays easy.

The computer can fill it in for you:

```python
count = 0
for t in (0, 1):
    for p in (0, 1):
        for l in (0, 1):
            if t or (p and not l):
                count += 1
print(count)    # 5
```

## Are two rules the same?

Two rules are equal if their columns are equal. Let's prove De Morgan's law:

| A | B | NOT (A AND B) | (NOT A) OR (NOT B) |
|---|---|---|---|
| 0 | 0 | 1 | 1 |
| 0 | 1 | 1 | 1 |
| 1 | 0 | 1 | 1 |
| 1 | 1 | 0 | 0 |

The columns are the same in every row. This isn't only an example: there are no other cases, so it is a **proof**.

## XOR: only one of them

**XOR** (exclusive or) is true if exactly **one** is true: 0, 1, 1, 0. A light with two switches on the stairs works like this. Each switch changes the light.

## From logic to machines

In a processor, tiny circuits called **gates** do exactly this: an AND gate has two inputs, and gives electricity only if both have some. With a few gates you can add two bits:

| A | B | A + B in binary | Left digit = A AND B | Right digit = A XOR B |
|---|---|---|---|---|
| 0 | 0 | 00 | 0 | 0 |
| 0 | 1 | 01 | 0 | 1 |
| 1 | 0 | 01 | 0 | 1 |
| 1 | 1 | 10 | 1 | 0 |

Billions of such gates make your phone.

## Practice

1. Make the table for (NOT A) AND B. In which row is it true?
2. How many rows do you need for 5 statements?
3. Show with a table that A OR (A AND B) is the same as A.

*Answers: 1. Only for A = 0 and B = 1. 2. 32. 3. For AB = 00, 01, 10, 11 the result is 0, 0, 1, 1, which is exactly the column of A.*

@lesson Logic puzzles | 25
# Logic puzzles

Puzzles train the muscle that you need for programming: to say exactly what you know, and to conclude the next thing from it. No guessing!

## Tool 1: a grid

Asha, Babu and Mina each have one pet: a cat, a parrot or a goldfish.

1. Asha's pet can't fly and doesn't live in water.
2. Mina is afraid of birds.

| | Cat | Parrot | Goldfish |
|---|---|---|---|
| Asha | ✔ | ✘ | ✘ |
| Babu | ✘ | | |
| Mina | ✘ | ✘ | |

From clue 1, Asha has the cat. So nobody else has it. From clue 2, Mina has no parrot, so only the goldfish is left for Mina. Babu gets the parrot.

Whenever you write a ✔, fill the rest of its **row and column** with ✘. This does half of the work.

## Tool 2: suppose it were true

On an island live **knights**, who always tell the truth, and **knaves**, who always lie. You meet two people. Rana says: "We are both knaves."

- *Suppose Rana is a knight.* Then the sentence is true, so Rana is a knave. That is impossible!
- So Rana is a **knave**, and the sentence is false: they aren't both knaves. The other one must be a **knight**.

You assume something and follow it until it breaks. This is called **proof by contradiction**, and mathematicians use it every day.

## Tool 3: if … then

> If it rains, the street gets wet.

What can you conclude?

| You know | Conclusion |
|---|---|
| It rains | The street is wet |
| The street is dry | It doesn't rain |
| The street is wet | **Nothing!** Perhaps someone washed a car |
| It doesn't rain | **Nothing!** |

The last two are the most frequent mistakes in arguments, in the news and in programs too.

## Four cards

Each card has a letter on one side and a number on the other. You see:

**A  K  4  7**

Rule: "If there is an A on one side, then there is a 4 on the other." Which cards must you turn to check the rule?

Most people say A and 4. Think of the table above. **A**: yes, there must be a 4 behind it. **4**: no, because a K behind it wouldn't break the rule. **7**: yes! If an A is behind it, the rule is broken. So **A and 7**.

## Tool 4: small steps

A farmer must cross a river with a goat, a cabbage and a tiger. The boat holds the farmer and one of them. Alone, the tiger eats the goat, and the goat eats the cabbage.

Write each state down and don't be afraid to go back:

1. Take the goat over. Return alone.
2. Take the tiger over. **Bring the goat back.**
3. Take the cabbage over. Return alone.
4. Take the goat over.

The trick is step 2: sometimes you have to undo something to go forward. A computer solves such puzzles by trying every allowed state in order. That is called **search**, and it was one of the first ideas in AI.

## Practice

1. Three boxes say "Apples", "Oranges" and "Mixed". **Every** label is wrong. You may take one fruit from one box. Which box do you choose?
2. On the island, Tuli says: "At least one of us two is a knave." What are the two?
3. "If you practise, you will improve." Karim improved. Did Karim practise?

*Answers: 1. The box "Mixed". It isn't mixed, so if you get an apple, it holds only apples. Then the box "Oranges" can't be oranges and can't be apples, so it is mixed, and the box "Apples" holds the oranges. 2. If Tuli were a knave, the sentence would be true, but knaves lie. So Tuli is a knight, and the other is a knave. 3. You can't know.*

@module Module 3 · Numbers and space
@lesson Patterns and sequences | 20
# Patterns and sequences

A **sequence** is a list of numbers that follows a rule. If you find the rule, you can predict the next number, and you can teach the rule to a computer.

## Always the same step

4, 7, 10, 13, …

The step is always +3. To find the 100th number, you needn't write all of them. From the first to the 100th there are 99 steps: 4 + 99 × 3 = 301.

> number n = first + (n − 1) × step

```python
print(4 + (100 - 1) * 3)    # 301
```

It is n − 1 and not n, because the first number needs no step. (Remember the fence posts!)

## Always the same factor

1, 2, 4, 8, 16, …

Here each number is **doubled**. Such sequences explode. An old story tells of a chessboard: one grain of rice on the first square, two on the second, four on the third, and so on. On the 64th square alone:

```python
print(2 ** 63)    # 9223372036854775808
```

More than 9 quintillion grains, far more than the world harvests in a year. This is why a rumour or a virus spreads so quickly, and why the numbers look harmless at the start.

## Look at the differences

2, 5, 10, 17, 26, …

Not the same step and not the same factor. Write down the differences: 3, 5, 7, 9. They grow by 2 each time, so the next difference is 11, and the next number is 37. (It is n × n + 1. Check it: 4 × 4 + 1 = 17.)

## Fibonacci

1, 1, 2, 3, 5, 8, 13, 21, …

Each number is the sum of the two before it. You find these numbers in many flowers and pine cones: count the spirals of a sunflower.

```python
a, b = 1, 1
for i in range(8):
    print(a, end=" ")
    a, b = b, a + b
```

```text
1 1 2 3 5 8 13 21
```

## Repeating patterns and the remainder

The days of the week repeat after 7. If today is Sunday, which day is it in 100 days?

100 ÷ 7 = 14, remainder 2. Fourteen whole weeks change nothing, so only the remainder counts: Sunday + 2 = **Tuesday**.

Programmers call the remainder **modulo** and write `%`:

```python
print(100 % 7)    # 2
print(10 % 2)     # 0
```

A number is even exactly if `n % 2` is 0. With modulo you make stripes, take turns in a game, or show 15 o'clock as 3.

## Be careful with patterns

1, 2, 4, … The next one is 8? If it doubles, yes. If the steps are +1, +2, +3, then it is 7. A few numbers never prove a rule. A machine that learns from too few examples has the same problem.

## Practice

1. What are the next number and the 50th number of 5, 9, 13, 17, …?
2. The lights blink red, green, blue, red, green, blue, … What colour is the 20th?
3. You save ৳10 in the first week, and each week ৳5 more than the week before. How much do you save in week 10?

*Answers: 1. 21, and 5 + 49 × 4 = 201. 2. 20 ÷ 3 has the remainder 2, so it is green. 3. 10 + 9 × 5 = ৳55.*

@lesson Coordinates and the grid | 20
# Coordinates and the grid

How does a game know where your character stands? With two numbers. The idea is almost 400 years old and is named after René Descartes.

## x and y

- **x** says how far to the right (or left, if it is negative).
- **y** says how far up (or down).
- The point (0, 0) is the **origin**.

The point (3, 2) means: 3 to the right, then 2 up. (2, 3) is a different place. x always comes first, as in the alphabet.

```text
 y
 3 |     B
 2 |        A
 1 |
 0 +-----------  x
   0  1  2  3
```

A is (3, 2), and B is (2, 3).

## Moving

A robot stands on (1, 1). "3 steps right, 2 steps up" means: add 3 to x and add 2 to y. It arrives at (4, 3).

A list of moves is called a **path**:

```python
x, y = 0, 0
for move in "RRUULU":
    if move == "R": x += 1
    if move == "L": x -= 1
    if move == "U": y += 1
    if move == "D": y -= 1
print(x, y)    # 1 3
```

Does the order of the moves change the place where it arrives? No: R and L only change x, and U and D only change y.

## Careful: the screen is upside down

In Scratch, (0, 0) is in the **middle** of the stage. x goes from −240 to 240, and y from −180 to 180, with up as positive.

On most screens, in web pages and in pictures, (0, 0) is the **top left corner**, and y grows **downwards**. A point with y = 500 lies further down than one with y = 100. If your character falls up, this is probably the reason.

## How far apart?

**If you must follow the streets**, count the blocks. From (1, 1) to (4, 5): 3 to the right and 4 up are **7** steps.

**If you can fly**, use the theorem of Pythagoras. The way is the long side of a triangle with a right angle:

distance² = 3² + 4² = 9 + 16 = 25, so the distance is **5**.

```python
import math
print(math.dist((1, 1), (4, 5)))    # 5.0
```

Games use this all the time: "If the distance between the ball and the goal is smaller than 10, then…"

## Did they collide?

A box begins at x = 10 and is 5 wide, so it reaches from 10 to 15. A point at x = 12 is inside if 12 >= 10 AND 12 <= 15. Test y in the same way. The mouse click on a button is checked exactly like this.

## Maps

A map of the Earth uses two numbers as well: **latitude** (north or south) and **longitude** (east or west). Dhaka lies at about 23.8° north and 90.4° east. Here the order is the other way round: north–south comes first. Always check which order a map or a program expects.

## Practice

1. A robot stands on (2, 5) and goes 4 left and 3 down. Where is it now?
2. A screen is 800 wide and 600 high, with (0, 0) at the top left. Which point is the middle, and which is the bottom right corner?
3. How far is it from (0, 0) to (6, 8), on the streets and through the air?

*Answers: 1. (−2, 2). 2. (400, 300) and (800, 600), or (799, 599) if you count pixels from 0. 3. 14 and 10.*

@lesson Percentages and averages | 25
# Percentages and averages

A game shows your health as a bar, a phone shows 40% battery, and a teacher gives an average. These are the two calculations that you will program most often.

## Percent means "of a hundred"

40% = 40/100 = 0.4

**Part of a whole:** 18 of 24 answers are right. 18 ÷ 24 = 0.75 = **75%**.

**A share of an amount:** 15% of ৳800 is 0.15 × 800 = **৳120**.

> percent = part ÷ whole × 100

```python
right, total = 18, 24
print(right / total * 100)     # 75.0
print(round(0.15 * 800))       # 120
```

## Up and down

A shirt costs ৳500, and today it is 20% cheaper. You pay 80%: 0.8 × 500 = **৳400**.

Tomorrow the price rises by 20% again. Back to ৳500? No: 1.2 × 400 = **৳480**. The second 20% is taken from a smaller number. Always ask: **percent of what?**

| Change | Multiply by |
|---|---|
| +5% | 1.05 |
| +20% | 1.2 |
| −20% | 0.8 |
| −50%, half | 0.5 |
| +100%, double | 2 |

## Percent and percentage points

The share of students who read daily rises from 10% to 15%. That is **5 percentage points** more, but **50% more** readers, because 5 is half of 10. Both are right. Advertisements like to choose the larger number.

## Average

Add all numbers and divide by how many there are:

(70 + 80 + 60 + 90) ÷ 4 = 300 ÷ 4 = **75**

Imagine that you shovel all hills into all valleys until the ground is flat. The height that you get is the average.

```python
marks = [70, 80, 60, 90]
print(sum(marks) / len(marks))    # 75.0
```

## Two traps

**The empty list.** If nobody took the test, you divide by 0, and the program stops. Check first whether there is at least one number.

**The average of averages.** Class A has 10 students with an average of 80. Class B has 40 students with an average of 60. Together it isn't 70:

(10 × 80 + 40 × 60) ÷ 50 = 3200 ÷ 50 = **64**

The larger class counts more. This is called a **weighted average**, and your final mark is often calculated like this as well.

## Which mark do I need?

You have 72, 65 and 78 and want an average of 75 after four tests. Four tests need 4 × 75 = 300 points together. You have 215. So you need 300 − 215 = **85**.

## Chance

A percentage can also describe a chance. A die shows a six in 1 of 6 cases, that is about 17%. If you haven't had a six for ten throws, the chance for the next throw is still 17%. The die has no memory.

## Practice

1. A battery holds 5,000 mAh, and 1,750 mAh are left. How many percent is that?
2. A game gives you 10% more points, and then again 10% more. How many percent is that together?
3. The average height of 4 friends is 150 cm. A fifth, 160 cm tall, joins them. What is the new average?

*Answers: 1. 35%. 2. 1.1 × 1.1 = 1.21, so 21%. 3. (4 × 150 + 160) ÷ 5 = 152 cm.*

## What's next

You can now think in steps, decide with logic and calculate positions and percentages. Use it in **Coding with Scratch & Python**, or go on with **Data, Statistics & Charts** and find out more about averages, chance and honest charts.
