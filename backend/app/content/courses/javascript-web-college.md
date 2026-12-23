@module Module 1 · The language
@lesson Values, variables and functions | 25
# Values, variables and functions

**JavaScript** is the programming language that runs in every browser. It also runs on servers through **Node.js**. You need to know basic HTML and CSS for this course, but no programming.

## Where to run it

Open any page, choose **Inspect → Console**, type a line and press Enter. For longer programs, create `script.js` and add this to your page's `<head>`:

```html
<script src="script.js" defer></script>
```

`defer` makes the browser finish reading the HTML before it runs the script.

## Variables

```js
const name = "Asha";      // can't be assigned again
let score = 10;           // can change
score = score + 5;
console.log(name, score); // Asha 15
```

Use `const` unless you know that the value will change. Avoid the old `var`: its rules cause surprises.

## Types

```js
console.log(typeof 3.14);       // number
console.log(typeof "hello");    // string
console.log(typeof true);       // boolean
console.log(typeof undefined);  // undefined
```

There is one ordinary number type for whole numbers and decimals. `undefined` means "no value was given", and `null` means "empty on purpose".

Decimals are approximate, as in most languages:

```js
console.log(0.1 + 0.2);              // 0.30000000000000004
console.log((0.1 + 0.2).toFixed(2)); // 0.30
```

For money, calculate in whole poisha.

## Text

A **template literal** uses backticks and puts values into text:

```js
const price = 120, qty = 3;
console.log(`Total: ৳${price * qty}`);  // Total: ৳360
```

What you read from a form is always text, and `+` joins text:

```js
console.log("5" + 3);          // 53
console.log(Number("5") + 3);  // 8
```

## Comparing

Use `===` and `!==`. The shorter `==` changes types first, with odd results:

```js
console.log(5 === "5");        // false
console.log(5 == "5");         // true
console.log(0 == "");          // true
```

## Decisions

```js
const mark = 72;
if (mark >= 80) {
  console.log("A+");
} else if (mark >= 70) {
  console.log("A");            // A
} else {
  console.log("Keep going");
}
console.log(mark >= 33 ? "Pass" : "Fail");  // Pass
```

`&&` means and, `||` means or, `!` means not.

These values count as false in an `if`: `false`, `0`, `""`, `null`, `undefined` and `NaN`. Everything else counts as true, even an empty list.

## Functions

```js
function area(width, height) {
  return width * height;
}

const double = (n) => n * 2;             // an arrow function

console.log(area(4, 5), double(21));     // 20 42
```

An arrow function with a single expression returns it without the word `return`.

## Practice

1. Write `toFahrenheit(c)`. (°F = °C × 9/5 + 32.)
2. What does `"10" * 2` give? And `"10" + 2`?
3. Write `ticketPrice(age)`: free under 5, ৳50 up to 17, ৳100 from 18.

*Answer to 2: 20 (the text becomes a number) and "102".*

@lesson Arrays and objects | 25
# Arrays and objects

## Arrays

```js
const fruits = ["mango", "jackfruit", "guava"];
console.log(fruits[0], fruits.length);   // mango 3
fruits.push("litchi");
console.log(fruits.at(-1));              // litchi
console.log(fruits.includes("guava"));   // true
```

Positions start at 0. `const` stops you from assigning a different array, but you can still change what is inside.

## Objects

An **object** groups named values:

```js
const student = { name: "Babu", district: "Khulna", marks: [70, 85] };
console.log(student.name);               // Babu
console.log(student["district"]);        // Khulna
student.class = 9;
console.log(student.phone);              // undefined
console.log(student.guardian?.phone);    // undefined
```

`?.` stops safely when the part before it is missing. Without it, `student.guardian.phone` throws an error.

## Unpacking and copying

```js
const { name, district } = student;
console.log(name, district);             // Babu Khulna

const moved = { ...student, district: "Dhaka" };
console.log(student.district, moved.district);  // Khulna Dhaka
```

`...` (**spread**) copies the parts into a new object. It is a **shallow** copy: `moved.marks` is still the same array as `student.marks`.

## Going through a list

```js
for (const m of [70, 85]) {
  console.log(m);
}
```

## map, filter and reduce

Most work on lists fits one of these. They don't change the original array.

```js
const items = [
  { name: "Pen", price: 10, qty: 5 },
  { name: "Notebook", price: 60, qty: 2 },
  { name: "Bag", price: 900, qty: 1 },
];

const names = items.map((i) => i.name);
console.log(names.join(", "));           // Pen, Notebook, Bag

const cheap = items.filter((i) => i.price < 100);
console.log(cheap.length);               // 2

const total = items.reduce((sum, i) => sum + i.price * i.qty, 0);
console.log(total);                      // 1070

console.log(items.find((i) => i.name === "Bag").price);  // 900
```

- `map` makes a new list with each item changed.
- `filter` keeps the items for which the function gives true.
- `reduce` combines everything into one value. The `0` is the starting value.
- `find` returns the first match, or `undefined`.

## Sorting

```js
console.log([10, 9, 100].sort().join());                  // 10,100,9
console.log([10, 9, 100].sort((a, b) => a - b).join());   // 9,10,100
```

Without a function, `sort` compares values as **text**. It also changes the array itself. Use `toSorted` to get a sorted copy.

## JSON

JSON is a text format for sending data. It looks like a JavaScript object with double quotes around every key:

```js
const text = JSON.stringify({ id: 1, done: false });
console.log(text);                       // {"id":1,"done":false}
console.log(JSON.parse(text).id);        // 1
```

## Practice

Use `items` from above.

1. Make a list of texts such as "Pen × 5".
2. Find the name of the most expensive item.
3. Use `reduce` to count how many times each word appears in `["a", "b", "a"]`. The result should be `{ a: 2, b: 1 }`.

*Answers: (1) `items.map((i) => i.name + " × " + i.qty)`. (2) `items.toSorted((a, b) => b.price - a.price)[0].name`.*

@lesson Errors and debugging | 20
# Errors and debugging

Every programmer spends a lot of time finding bugs. The difference is in the method.

## Read the message

```
Uncaught TypeError: Cannot read properties of undefined (reading 'name')
    at showStudent (script.js:12:23)
```

It tells you **what** (you asked for `.name` of something that is `undefined`), **where** (line 12, character 23) and **in which function**. Click the link in the console to jump to the line.

| Message | Usual reason |
|---|---|
| `x is not defined` | a spelling mistake, or the variable lives in another block |
| `Cannot read properties of undefined` / `null` | data hasn't arrived yet, or an element wasn't found |
| `x is not a function` | wrong name, or it's a value and not a function |
| `Assignment to constant variable` | you changed a `const`; use `let` |
| `Unexpected token` | a missing bracket, comma or quote just before this place |

## Find it in four steps

1. **Make it happen again**, the same way each time.
2. **Guess** one cause.
3. **Check** the guess with a value, not with your eyes.
4. **Fix** it, and make sure that the original problem is gone.

## Tools

`console.log({ total })` prints the name together with the value. `console.table(items)` shows a list of objects as a table.

Better still, use **breakpoints**. In Inspect → **Sources**, click a line number and reload. The page stops there. You can see every variable and go on one line at a time. Writing `debugger;` in your code does the same.

## Catching errors

```js
function readSettings(text) {
  try {
    return JSON.parse(text);
  } catch (err) {
    console.log("Bad settings:", err.name);   // Bad settings: SyntaxError
    return {};
  }
}
readSettings("{ not json");
```

Catch an error only where you can do something useful about it. An empty `catch {}` hides the bug from you as well.

You can throw your own errors:

```js
function average(numbers) {
  if (numbers.length === 0) throw new Error("average needs at least one number");
  return numbers.reduce((a, b) => a + b, 0) / numbers.length;
}
console.log(average([4, 8]));                 // 6
```

Without the check, `average([])` would return `NaN` ("not a number"), which spreads quietly through every later calculation. An early, clear error is kinder.

## A small test

```js
console.assert(average([1, 2, 3]) === 2, "average of 1, 2, 3");
console.assert(average([5]) === 5, "one number");
```

`console.assert` prints a message only when something is wrong. Test the normal case and the edges: one item, zero, a very large number, wrong types.

## Practice

1. Which line causes the error, and how do you fix it? `const n = 5; n = n + 1;`
2. This loop never ends: `for (let i = 0; i < 5; i--) {}`. Why?
3. Set a breakpoint inside `average` and watch the values change.

*Answers: (1) The second statement changes a constant. Use `let n`. (2) `i` goes down, so it is always less than 5.*

@module Module 2 · Pages that react
@lesson Changing the page with the DOM | 25
# Changing the page with the DOM

When the browser reads your HTML, it builds a tree of objects: the **DOM** (Document Object Model). JavaScript can read and change that tree, and the page updates at once.

## Finding elements

```
document.querySelector(".card")        the first element that matches a CSS selector
document.querySelectorAll(".card")     all of them
document.querySelector("#total")       the element with id="total"
```

If nothing matches, `querySelector` returns `null`.

## Changing them

| Code | Effect |
|---|---|
| `el.textContent = "Hi"` | replaces the text |
| `el.classList.add("done")` | adds a class; also `remove` and `toggle` |
| `el.setAttribute("href", "/home")` | changes an attribute |
| `el.hidden = true` | hides it |
| `el.remove()` | deletes it |

Change **classes** in JavaScript and keep the colours and sizes in CSS.

## Building a list from data

Save this as an HTML file and open it:

```html
<!doctype html>
<html lang="en">
  <head><meta charset="utf-8"><title>Books</title></head>
  <body>
    <h1>Books</h1>
    <ul id="list"></ul>
    <p id="total"></p>
    <script>
      const books = [
        { title: "Physics", price: 250 },
        { title: "Higher Maths", price: 320 },
      ];

      const list = document.querySelector("#list");
      for (const b of books) {
        const li = document.createElement("li");
        li.textContent = `${b.title}: ৳${b.price}`;
        list.append(li);
      }
      const sum = books.reduce((s, b) => s + b.price, 0);
      document.querySelector("#total").textContent = `Total: ৳${sum}`;
    </script>
  </body>
</html>
```

The script is at the end of `<body>`, so the list already exists when it runs. In a separate file, `defer` does the same.

## The danger of innerHTML

`innerHTML` reads text **as HTML**. If the text came from another person, they can put code in it:

```
comment = '<img src=x onerror="alert(1)">'
div.innerHTML = comment       the code runs in every visitor's browser
div.textContent = comment     the visitor sees harmless text
```

This attack is called **cross-site scripting (XSS)**. An attacker could use it to act as your visitor. Use `textContent` and `createElement` for anything that people typed.

## Keep data and page apart

Don't store information in the page and read it back later. Keep an array or object as the truth, change it, and draw the page again from it:

```
data changes → render() → page shows the data
```

You'll use this in the to-do list project, and React works in the same way.

## Practice

1. Add a third book. Which lines did you have to change?
2. Give books over ৳300 the class `expensive`, and colour it with CSS.
3. Use Inspect → Console on any page, and run `document.querySelector("h1").textContent = "Hello"`. Did you change the real website?

*Answer to 3: no, only the copy in your browser.*

@lesson Events and forms | 25
# Events and forms

An **event** is something that happens: a click, a key, a form being sent. You tell the browser which function to run when it does:

```
button.addEventListener("click", () => { ... });
```

Pass the function itself. `addEventListener("click", save())` with brackets runs `save` immediately and not on the click.

## A counter

```html
<!doctype html>
<html lang="en">
  <head><meta charset="utf-8"><title>Counter</title></head>
  <body>
    <button id="plus" type="button">Add one</button>
    <p>Count: <output id="count">0</output></p>
    <script>
      let count = 0;
      const out = document.querySelector("#count");
      document.querySelector("#plus").addEventListener("click", () => {
        count += 1;
        out.textContent = count;
      });
    </script>
  </body>
</html>
```

`<output>` is meant for results. Screen readers announce it when it changes.

## Useful events

| Event | When |
|---|---|
| `click` | a mouse click, a tap, or Enter on a button |
| `input` | on each change in a text box |
| `change` | when a choice is finished |
| `submit` | a form is sent, with the button or with Enter |
| `keydown` | a key is pressed; look at `event.key` |

## Forms

Listen for `submit` on the **form**, not for `click` on the button. Then Enter works too.

```html
<!doctype html>
<html lang="en">
  <head><meta charset="utf-8"><title>Sign up</title></head>
  <body>
    <form id="signup" novalidate>
      <label for="email">Email</label>
      <input id="email" name="email" type="email" aria-describedby="email-error" required>
      <p id="email-error" role="alert"></p>
      <button>Sign up</button>
    </form>
    <p id="done"></p>
    <script>
      const form = document.querySelector("#signup");
      form.addEventListener("submit", (event) => {
        event.preventDefault();                       // don't reload the page
        const email = new FormData(form).get("email").trim();
        const ok = form.elements.email.validity.valid;
        document.querySelector("#email-error").textContent = ok ? "" : "Enter an email such as name@example.com";
        document.querySelector("#done").textContent = ok ? `Thanks, ${email}!` : "";
      });
    </script>
  </body>
</html>
```

- Without `preventDefault()`, the browser sends the form and loads a new page.
- `new FormData(form)` collects every field that has a `name`.
- `novalidate` switches off the browser's own pop-ups, so that you can show your own message next to the field.
- `role="alert"` makes screen readers read the error aloud.

Good error messages say how to **fix** the problem. "Invalid input" doesn't help anyone. And remember that the server must check everything again.

## One listener for many items

If a list has 100 delete buttons, add **one** listener to the list. Clicks travel up from the button to its parents (they **bubble**):

```
list.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-id]");
  if (!button) return;                 // clicked somewhere else
  remove(button.dataset.id);           // from <button data-id="7">
});
```

It also works for items that you add later.

## Practice

1. Add a "Reset" button to the counter.
2. Make a text box that shows how many characters are left out of 100 while you type. Which event do you need?
3. Your form reloads the page and your message flashes for a moment. What did you forget?

*Answers: (2) `input`. (3) `event.preventDefault()`.*

@lesson Project: a to-do list that remembers | 35
# Project: a to-do list that remembers

You'll build a list that you can add to, tick and delete, and that is still there when you come back tomorrow.

## Storage in the browser

`localStorage` keeps small pieces of **text** on this device, for this website:

```
localStorage.setItem("key", "text")
localStorage.getItem("key")            the text, or null if there is none
```

Turn arrays into text with `JSON.stringify` and back with `JSON.parse`. Don't keep passwords or other secrets there: any script on the page can read them.

## The complete page

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>To-do list</title>
    <style>
      body { font-family: system-ui, sans-serif; max-width: 30rem; margin: 0 auto; padding: 1rem; }
      form, li { display: flex; gap: 0.5rem; align-items: center; }
      ul { list-style: none; padding: 0; }
      li { padding: 0.5rem 0; }
      label { flex: 1; }
      .done { text-decoration: line-through; opacity: 0.7; }
    </style>
  </head>
  <body>
    <h1>To-do</h1>
    <form id="add">
      <input name="text" aria-label="New task" required maxlength="100">
      <button>Add</button>
    </form>
    <ul id="list"></ul>
    <p id="left" role="status"></p>

    <script>
      const KEY = "todos";
      const list = document.querySelector("#list");
      const form = document.querySelector("#add");
      let todos = load();

      function load() {
        try {
          return JSON.parse(localStorage.getItem(KEY)) ?? [];
        } catch {
          return [];                       // the saved text is damaged: start again
        }
      }

      function update(next) {
        todos = next;
        localStorage.setItem(KEY, JSON.stringify(todos));
        render();
      }

      function render() {
        list.replaceChildren(...todos.map((t) => {
          const li = document.createElement("li");
          const label = document.createElement("label");
          const box = document.createElement("input");
          box.type = "checkbox";
          box.checked = t.done;
          box.dataset.id = t.id;
          label.append(box, " ", t.text);
          label.classList.toggle("done", t.done);

          const del = document.createElement("button");
          del.type = "button";
          del.textContent = "Delete";
          del.dataset.id = t.id;
          del.setAttribute("aria-label", `Delete ${t.text}`);

          li.append(label, del);
          return li;
        }));
        document.querySelector("#left").textContent = `${todos.filter((t) => !t.done).length} left`;
      }

      form.addEventListener("submit", (event) => {
        event.preventDefault();
        const text = new FormData(form).get("text").trim();
        if (!text) return;
        update([...todos, { id: Date.now(), text, done: false }]);
        form.reset();
      });

      list.addEventListener("change", (event) => {
        const id = Number(event.target.dataset.id);
        update(todos.map((t) => (t.id === id ? { ...t, done: !t.done } : t)));
      });

      list.addEventListener("click", (event) => {
        const button = event.target.closest("button[data-id]");
        if (button) update(todos.filter((t) => t.id !== Number(button.dataset.id)));
      });

      render();
    </script>
  </body>
</html>
```

## How it works

- `todos` is the only truth. Every change goes through `update`, which saves the list and draws it again.
- `render` builds the whole list from the data. That is simple, and quick enough for hundreds of items.
- `label.append(..., t.text)` adds plain text, so a task called `<b>hi</b>` can't become HTML.
- `??` uses the right side when the left is `null` or `undefined`. That happens on the first visit.
- `id` is the time in milliseconds. It is good enough for one person clicking. For more, use `crypto.randomUUID()`.

One weakness: drawing the whole list again means that keyboard focus is lost after you tick a box. Libraries such as React change only what is different, so they avoid this.

## Test it

1. Add three tasks, tick one, delete one, then reload the page.
2. Try an empty task, a very long one, and `<img src=x onerror=alert(1)>`.
3. Use only the keyboard.

## Practice

1. Add a filter with three buttons: All, Active and Done. Keep the chosen filter in a variable and use it in `render`.
2. Add a "Clear finished" button.
3. After adding a task, put the cursor back in the text box. (Hint: `form.elements.text.focus()`.)

@module Module 3 · Working with data
@lesson Waiting for things: promises and async | 25
# Waiting for things: promises and async

Getting data over the internet takes time, perhaps half a second and sometimes ten. JavaScript doesn't stop and wait, because then the whole page would freeze. It starts the work, carries on, and comes back when the answer is ready. This is called **asynchronous** code.

## See the order

```js
console.log("1: start");                          // 1: start
setTimeout(() => console.log("3: later"), 10);
console.log("2: end");                            // 2: end
```

`setTimeout` runs its function after at least 10 milliseconds. The last line doesn't wait for it, so 2 is printed before 3.

## Promises

A **promise** is an object that stands for a result that will come later. It is **pending**, then either **fulfilled** with a value or **rejected** with an error.

```js
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function makeTea() {
  console.log("boil water");
  await wait(20);
  console.log("add tea");
  return "tea is ready";
}
```

`await` pauses **this function** until the promise is finished. The rest of the page keeps working. You can use `await` only inside an `async` function, or at the top level of a module.

An `async` function always returns a promise. So this is a common mistake:

```
const cup = makeTea();          a promise, not "tea is ready"
const cup = await makeTea();    "tea is ready"
```

## Errors

If the promise is rejected, `await` throws the error, and you catch it as usual:

```js
async function risky() {
  await wait(5);
  throw new Error("no connection");
}

async function run() {
  try {
    await risky();
  } catch (err) {
    console.log("Failed:", err.message);
  } finally {
    console.log("hide the spinner");
  }
}
```

`finally` runs in both cases. It's the right place to hide a loading sign.

## One after another, or together?

```js
async function slow() {                 // about 60 ms
  await wait(30);
  await wait(30);
}

async function fast() {                 // about 30 ms
  await Promise.all([wait(30), wait(30)]);
}
```

If the second task needs the result of the first, do them one after another. If not, start both with `Promise.all`. It fails as soon as any of them fails. `Promise.allSettled` waits for all of them and tells you how each one ended.

A trap: `forEach` doesn't wait for `async` functions. Use `for (const x of list) { await ... }`.

## Practice

1. In which order are these printed? `console.log("a"); wait(0).then(() => console.log("b")); console.log("c");`
2. Load three things that take 1, 2 and 3 seconds. How long does it take one after another, and with `Promise.all`?
3. Write `withTimeout(promise, ms)` that rejects if the promise takes too long. (Hint: `Promise.race`.)

*Answers: (1) a, c, b. (2) 6 seconds and 3 seconds.*

@lesson Loading data with fetch | 30
# Loading data with fetch

An **API** is a web address that returns data instead of a page. `fetch` asks for it.

```
const res = await fetch("https://api.example.com/books");
if (!res.ok) throw new Error(`Server answered ${res.status}`);
const books = await res.json();
```

There are two waits: first for the answer to start, then for its whole body to arrive and be read as JSON.

## fetch doesn't fail on 404

This surprises almost everybody. `fetch` rejects only when **no** answer came: no internet, a wrong address, or blocked by CORS. A 404 or 500 **is** an answer, so you must check `res.ok` (true for 200–299) yourself.

## Three states

Every screen that loads data has at least three states: **loading**, **error** and **ready**. "Ready but empty" is a fourth. Beginners build only the last one, and then the page is blank on a slow connection.

This example reads a file, `books.json`, from the same folder:

```json
[
  { "title": "Physics", "price": 250 },
  { "title": "Higher Maths", "price": 320 }
]
```

```html
<!doctype html>
<html lang="en">
  <head><meta charset="utf-8"><title>Books</title></head>
  <body>
    <h1>Books</h1>
    <p id="status" role="status"></p>
    <ul id="list"></ul>
    <button id="retry" type="button" hidden>Try again</button>
    <script>
      const status = document.querySelector("#status");
      const list = document.querySelector("#list");
      const retry = document.querySelector("#retry");

      async function load() {
        status.textContent = "Loading…";
        retry.hidden = true;
        try {
          const res = await fetch("books.json", { signal: AbortSignal.timeout(8000) });
          if (!res.ok) throw new Error(`Status ${res.status}`);
          const books = await res.json();
          status.textContent = books.length ? "" : "No books yet.";
          list.replaceChildren(...books.map((b) => {
            const li = document.createElement("li");
            li.textContent = `${b.title}: ৳${b.price}`;
            return li;
          }));
        } catch (err) {
          console.error(err);
          status.textContent = "We couldn't load the books. Check your connection.";
          retry.hidden = false;
        }
      }

      retry.addEventListener("click", load);
      load();
    </script>
  </body>
</html>
```

`fetch` doesn't work when you open the file by double-clicking it. Start a small server in the folder with `python -m http.server 8000` and open `http://localhost:8000`.

`AbortSignal.timeout(8000)` gives up after 8 seconds instead of leaving someone looking at "Loading…" for ever.

## Sending data

```
await fetch("/api/books", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ title: "Chemistry", price: 280 }),
});
```

Disable the button while you are sending, so that a double click doesn't create two books.

## CORS

A page from `a.com` normally can't read data from `b.com` unless **b.com** allows it with a special header. The browser enforces this rule, **CORS**, to protect visitors. You can't switch it off from your page. The owner of the API must allow your site, or your own server must fetch the data for you.

## Never put a secret key in a page

Everything in your JavaScript can be read by everybody. If an API needs a secret key, call it from **your server** and let your page talk to that.

## Practice

1. Rename `books.json` and load the page. What do you see? Put it back and press "Try again".
2. Add a search box that filters the loaded books without fetching them again.
3. In Inspect → **Network**, choose a slow connection and reload. Is the loading state clear?

@lesson Modules, npm and next steps | 25
# Modules, npm and next steps

As a project grows, one big file becomes hard to follow. **Modules** split it up.

## import and export

```
// money.js
export function taka(amount) {
  return `৳${amount.toLocaleString("en-IN")}`;
}
export const VAT = 0.15;
```

```
// main.js
import { taka, VAT } from "./money.js";
console.log(taka(125000 * (1 + VAT)));
```

```html
<script type="module" src="main.js"></script>
```

- Only what you `export` can be used outside the file. Everything else stays private.
- In the browser, write the full path with `./` and `.js`.
- Modules wait for the HTML, like `defer`, and need a local server, like `fetch`.

`toLocaleString("en-IN")` groups digits the way we do in South Asia:

```js
console.log((1250000).toLocaleString("en-IN"));   // 12,50,000
console.log((1250000).toLocaleString("en-US"));   // 1,250,000
```

## npm

**npm** comes with Node.js and downloads other people's code:

```bash
npm init -y
npm install date-fns
```

- `package.json` lists what your project needs. `package-lock.json` keeps the exact versions. Commit both to Git.
- `node_modules` is the downloaded code. Put it in `.gitignore`. Anyone can recreate it with `npm install`.

Every package is code from strangers that runs in your project. Before you add one, ask: can ten lines of my own do this? Is it maintained? How many people use it? Check the spelling of the name too, because attackers publish packages with names that look nearly right.

## Build tools

A tool such as **Vite** joins your modules into a few small files and reloads the page while you work:

```bash
npm create vite@latest my-app
cd my-app
npm install
npm run dev
```

## Testing your code

Node has a test runner built in. Save this as `slug.test.js` and run `node --test`:

```js
import test from "node:test";
import assert from "node:assert/strict";

function slug(title) {
  return title.toLowerCase().trim().replaceAll(/[^a-z0-9]+/g, "-").replaceAll(/^-|-$/g, "");
}

test("makes a web address from a title", () => {
  assert.equal(slug("  My First Post! "), "my-first-post");
});
```

What would `slug("আমার বাংলা")` return? An empty text, because the rule keeps only a–z and 0–9. A test with Bangla would have found that before your users did.

## TypeScript

**TypeScript** is JavaScript with types. `function area(w: number, h: number)` tells the editor to warn you when someone calls `area("4")`. Many teams use it. Learn it after you are comfortable with JavaScript, because everything here stays true.

## Practice

1. Split the to-do project into `storage.js` (load and save) and `main.js`.
2. Write three tests for `average` from the debugging lesson, including one for the error. (Hint: `assert.throws`.)
3. Change `slug` so that it keeps Bangla letters. (Hint: with the `u` flag, `\p{L}` matches a letter, `\p{M}` a vowel sign and `\p{N}` a digit.)

*Answer to 3: use `/[^\p{L}\p{M}\p{N}]+/gu` in the first `replaceAll`. Without `\p{M}` the vowel signs would be lost.*

## What's next

Continue with **Full-Stack Web Apps** to build the server behind the page, and with **Git & GitHub: Basic to Advanced** to keep your work safe and share it.
