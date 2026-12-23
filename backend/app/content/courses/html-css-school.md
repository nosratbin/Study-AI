@module Module 1 · Your first pages
@lesson How a web page works | 15
# How a web page works

When you open a website, your **browser** (Chrome, Firefox, Safari) asks another computer, a **server**, for a file. The server sends back text. The browser reads that text and draws the page.

Three languages build almost every page:

| Language | Job | In a house, it would be |
|---|---|---|
| **HTML** | what is on the page | walls, doors and rooms |
| **CSS** | how it looks | paint and furniture |
| **JavaScript** | what it does | lights and switches |

In this course you'll learn HTML and CSS and build a real page of your own.

## What you need

A browser and a text editor. On a computer, use the free editor **VS Code**, or even Notepad. On a phone, use an online editor such as CodePen.

## Your first page

Make a folder called `my-site`. In it, create a file called `index.html` and type:

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>My first page</title>
  </head>
  <body>
    <h1>Hello, Bangladesh!</h1>
    <p>This is my first web page.</p>
  </body>
</html>
```

Save it and double-click the file. It opens in your browser. When you change something, save the file and reload the page.

## What each part means

- `<!doctype html>` tells the browser that this is modern HTML.
- `<html lang="en">` wraps everything and names the language. Use `lang="bn"` for a page in Bangla. Screen readers use it to choose the right voice.
- `<head>` holds information *about* the page. Visitors don't see it on the page itself.
- `<meta charset="utf-8">` makes letters from every language work, including বাংলা.
- `<meta name="viewport" ...>` makes the page fit a phone screen.
- `<title>` is the text on the browser tab.
- `<body>` holds everything that visitors see.

## Look inside any page

On a computer, right-click a page and choose **Inspect**. You can see its HTML and even change it. Don't worry: you change only your own copy, and reloading brings the original back.

## Practice

1. Change the heading and the title of your page. Which one appears on the tab?
2. Add a second paragraph in Bangla.
3. Open your favourite website, choose Inspect, and find its `<title>`.

@lesson Headings, paragraphs and lists | 20
# Headings, paragraphs and lists

## Tags and elements

HTML marks text with **tags**. Most come in pairs, an opening tag and a closing tag with a slash:

```html
<p>Tea is popular in Sylhet.</p>
```

The opening tag, the text and the closing tag together make an **element**. Elements can sit inside others, but they must close in the right order, like boxes in boxes:

```html
<p>This is <strong>very important</strong> text.</p>
```

## Headings

There are six levels, from `<h1>` (the most important) to `<h6>`:

```html
<h1>My village</h1>
<h2>History</h2>
<h2>Food</h2>
<h3>Winter cakes</h3>
```

Use one `<h1>` for the page's main title, and don't skip levels. Choose a level for its **meaning**, not its size: you'll change sizes with CSS. People who use screen readers jump from heading to heading, just as you look down a contents list.

## Text

| Element | Meaning |
|---|---|
| `<p>` | a paragraph |
| `<strong>` | important (usually bold) |
| `<em>` | stressed (usually italic) |
| `<br>` | a new line inside a paragraph, as in a poem or an address |

`<br>` has nothing inside it, so it has no closing tag.

The browser turns any number of spaces and new lines in your file into **one** space. To start a new paragraph, use a new `<p>`.

## Lists

Use `<ul>` (unordered) when the order doesn't matter, and `<ol>` (ordered) when it does. Each item is an `<li>`:

```html
<h2>Ingredients</h2>
<ul>
  <li>Rice flour</li>
  <li>Date-palm jaggery</li>
  <li>Coconut</li>
</ul>

<h2>Steps</h2>
<ol>
  <li>Mix the flour with a little water.</li>
  <li>Fill the mould and add jaggery and coconut.</li>
  <li>Steam it for a few minutes.</li>
</ol>
```

## Special characters and comments

`<` starts a tag, so to show one on the page write `&lt;`. For `>` write `&gt;`, and for `&` write `&amp;`.

A comment is a note for people. The browser ignores it, but anyone can read it with Inspect, so never put a secret in one:

```html
<!-- Add photos here later -->
```

## Practice

1. Find the mistake: `<p>I love <strong>cricket</p></strong>`
2. Write a page about your favourite food with an `<h1>`, two `<h2>` headings, a paragraph, a `<ul>` and an `<ol>`.
3. Show this text on a page: 5 < 10 & 10 > 5

*Answer to 1: the closing tags are in the wrong order. It should be `<p>I love <strong>cricket</strong></p>`.*

@lesson Links, images and tables | 25
# Links, images and tables

## Attributes

A tag can carry extra information in **attributes**, written as `name="value"` inside the opening tag.

## Links

```html
<a href="https://en.wikipedia.org/wiki/Sundarbans">Read about the Sundarbans</a>
<a href="about.html">About me</a>
<a href="#food">Jump to the food section</a>
```

- The first goes to another website, so it needs the full address with `https://`.
- The second opens a file in the **same folder**.
- The third jumps to the element with `id="food"` on this page.

Write link text that makes sense by itself. "Read about the Sundarbans" is good. "Click here" tells nobody anything.

## Images

```html
<img src="images/boat.jpg" alt="A wooden boat on the river at sunset" width="600" height="400">
```

- `src` is the path to the file: here, `boat.jpg` in the folder `images`.
- `alt` describes the picture for people who can't see it, and appears if the picture doesn't load. If a picture is only decoration, write `alt=""`.
- `width` and `height` let the browser keep the right space free, so the text doesn't jump while the picture loads.

File names matter: `Boat.JPG` and `boat.jpg` are different files on most servers. Use small letters and no spaces.

Use your own photos, or pictures with a licence that lets you use them, such as those on Wikimedia Commons. Make large photos smaller before you put them online: a 5 MB photo is slow and expensive on mobile data.

## Tables

Tables are for **data**, not for arranging a page:

```html
<table>
  <caption>Class routine</caption>
  <thead>
    <tr><th scope="col">Day</th><th scope="col">First class</th><th scope="col">Second class</th></tr>
  </thead>
  <tbody>
    <tr><th scope="row">Sunday</th><td>Bangla</td><td>Maths</td></tr>
    <tr><th scope="row">Monday</th><td>English</td><td>Science</td></tr>
  </tbody>
</table>
```

- `<tr>` is a row, `<td>` is a cell and `<th>` is a heading cell.
- `<caption>` names the table.
- `scope` tells screen readers whether a heading belongs to its column or its row.

## Folders of a small site

```
my-site/
  index.html
  about.html
  images/
    boat.jpg
```

`index.html` is the page that visitors get first.

## Practice

1. Make `about.html` and link the two pages to each other.
2. Write a good `alt` text for a photo of your school.
3. An image doesn't show. List three things to check.

*Answer to 3: the spelling and capital letters of the file name, the folder in the path, and whether the file really is there.*

@module Module 2 · Style with CSS
@lesson Colours, fonts and selectors | 25
# Colours, fonts and selectors

**CSS** describes how elements look. Create `style.css` next to `index.html` and connect it inside `<head>`:

```html
<link rel="stylesheet" href="style.css">
```

## Rules

```css
h1 {
  color: darkgreen;
  font-size: 2rem;
}
```

- `h1` is the **selector**: which elements to style.
- `color` is a **property** and `darkgreen` is its **value**.
- Each line ends with a semicolon. If you forget one, the next line stops working too.

## Selectors

| Selector | Chooses |
|---|---|
| `p` | every `<p>` |
| `.card` | every element with `class="card"` |
| `#menu` | the one element with `id="menu"` |
| `nav a` | links inside a `<nav>` |
| `a:hover` | a link while the mouse is over it |

You'll use classes most. An element can have several, separated by spaces:

```html
<p class="note important">Bring your ID card.</p>
```

```css
.note { background: #fff7d6; padding: 1rem; }
.important { font-weight: bold; }
```

## Colours

Use a name (`tomato`), a hex code (`#006a4e`) or `rgb(0 106 78)`. A hex code has two digits each for red, green and blue, from `00` to `ff`.

**Contrast matters.** Pale grey text on white is hard to read, especially on a phone in sunlight. The browser's Inspect tool shows the contrast ratio. For normal text aim for at least **4.5 to 1**.

## Fonts

```css
body {
  font-family: "Noto Sans Bengali", system-ui, sans-serif;
  font-size: 1rem;
  line-height: 1.6;
}
```

The browser uses the first font in the list that the device has. Always end with a general name such as `sans-serif`.

`1rem` is the browser's normal text size, usually 16 pixels. If someone sets larger text in their browser, sizes in `rem` grow with it. Sizes in `px` don't.

## Who wins?

When two rules disagree, the more **specific** selector wins: an id beats a class, and a class beats a tag name. If they are equal, the **later** rule wins.

```css
p { color: black; }
.note { color: brown; }
```

A `<p class="note">` is brown, whichever rule comes first. Text styles such as `color` and `font-family` also pass down from an element to the elements inside it. This is called **inheritance**, and it is why you set the font once, on `body`.

## Practice

1. Give your page a background colour and a font, and check that the text is easy to read.
2. Make a class `highlight` and use it on two different elements.
3. What colour is the text in `<p id="intro" class="note">` if `#intro { color: navy; }` comes *before* `.note { color: brown; }`?

*Answer to 3: navy. An id is more specific than a class.*

@lesson The box model | 20
# The box model

Every element on a page is a rectangular **box**, even round buttons. Once you understand boxes, spacing stops being a mystery.

## Four layers

From the inside out:

```
┌──────────── margin ─────────────┐   space outside, between boxes
│  ┌───────── border ──────────┐  │   the line around the box
│  │  ┌────── padding ──────┐  │  │   space inside, around the content
│  │  │       content       │  │  │   text or image
│  │  └─────────────────────┘  │  │
│  └───────────────────────────┘  │
└─────────────────────────────────┘
```

```css
.card {
  width: 300px;
  padding: 20px;
  border: 2px solid #006a4e;
  border-radius: 12px;
  margin: 16px;
  background: white;
}
```

The background colours the content and the padding, but not the margin.

## How wide is the card?

By default `width` means only the **content**. So the box you see is:

> 300 + 20 + 20 + 2 + 2 = **344 px** wide

That surprises everyone. Most developers put this at the top of their CSS:

```css
*, *::before, *::after {
  box-sizing: border-box;
}
```

Now `width: 300px` means the whole box including padding and border, and the content gets 256 px.

## Short ways to write it

| Written | Means |
|---|---|
| `padding: 10px` | all four sides |
| `padding: 10px 20px` | top and bottom 10, left and right 20 |
| `padding: 1px 2px 3px 4px` | top, right, bottom, left (clockwise) |
| `margin-top: 10px` | only the top |

`margin: 0 auto` with a `max-width` puts a block in the middle of the page:

```css
main {
  max-width: 40rem;
  margin: 0 auto;
  padding: 1rem;
}
```

Lines that are too long are tiring to read. About 40rem is comfortable.

## Block and inline

- **Block** elements (`<p>`, `<h1>`, `<div>`) start on a new line and take the full width.
- **Inline** elements (`<a>`, `<strong>`, `<span>`) sit in the line of text. `width` and `height` do nothing for them.

`display: inline-block` stays in the line but accepts a width and height, which is useful for a link that looks like a button.

## Margins that collapse

When one paragraph has `margin-bottom: 20px` and the next has `margin-top: 30px`, the gap between them is **30px**, not 50. Vertical margins between blocks overlap, and the larger one wins.

## Practice

1. A box has `width: 200px; padding: 10px; border: 5px solid`. How wide is it without `border-box`, and with it?
2. Make two cards with different padding and compare them with Inspect. It colours each layer.
3. Style a link as a button with padding, a background and rounded corners.

*Answer to 1: 230 px and 200 px.*

@lesson Layout with flexbox and grid | 30
# Layout with flexbox and grid

Normally blocks stack from top to bottom. To put things side by side, use **flexbox** for one direction and **grid** for rows and columns.

## Flexbox

Put `display: flex` on the **parent**, and its children line up in a row:

```html
<nav class="menu">
  <a href="index.html">Home</a>
  <a href="about.html">About</a>
  <a href="contact.html">Contact</a>
</nav>
```

```css
.menu {
  display: flex;
  gap: 1rem;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
}
```

| Property | What it does |
|---|---|
| `gap` | space between the children |
| `justify-content` | places them **along** the row: `flex-start`, `center`, `space-between` |
| `align-items` | places them **across** the row: `center`, `stretch` |
| `flex-wrap: wrap` | lets them move to a new line when there isn't enough room |
| `flex-direction: column` | stacks them instead |

To put something exactly in the middle of a box:

```css
.hero {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 50vh;
}
```

`50vh` is half the height of the screen.

A child with `flex: 1` grows to fill the space that is left.

## Grid

Grid is best for cards, photo galleries and whole pages:

```css
.gallery {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 1rem;
}
```

`fr` means "a share of the free space". `1fr 1fr 1fr` gives three equal columns, and `2fr 1fr` gives a wide one and a narrow one.

## The most useful line in CSS

```css
.gallery {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1rem;
}
```

It says: "make as many columns as fit, each at least 200 px wide, and share the rest equally". You get one column on a small phone and four or five on a laptop, with no extra code.

## Which one?

- A row of buttons, a menu, a picture next to text: **flexbox**.
- Cards in rows and columns: **grid**.
- You can put one inside the other. A grid of cards can use flexbox inside each card.

## Practice

1. Make a menu with your name on the left and three links on the right. (Hint: `justify-content: space-between`, with the links in their own flex box.)
2. Make a gallery of six coloured boxes with the "most useful line" and change the width of the window.
3. With a container 1,000 px wide, `gap: 0` and `grid-template-columns: 3fr 1fr`, how wide is each column?

*Answer to 3: 750 px and 250 px.*

@module Module 3 · Real pages
@lesson Pages that fit every screen | 25
# Pages that fit every screen

Many visitors in Bangladesh open your page on a phone, and others on a laptop. A **responsive** page works well for both.

## Start with the phone

Write the simple one-column version first. Then add columns for wider screens. This is called **mobile first**. It keeps your CSS short, because a plain page already works on a phone.

Three things break phone screens most often:

1. The `viewport` line in `<head>` is missing, so the page appears tiny.
2. Something has a fixed width, such as `width: 900px`. Use `max-width` instead.
3. Images are wider than the screen.

This rule fixes images:

```css
img {
  max-width: 100%;
  height: auto;
}
```

## Media queries

A **media query** applies CSS only when a condition is true:

```css
.page {
  display: grid;
  gap: 1rem;
}

@media (min-width: 48rem) {
  .page {
    grid-template-columns: 2fr 1fr;
  }
}
```

Below 48rem (usually 768 px) there is one column. From 48rem up, the main text and the side column sit next to each other.

Don't choose the width for one particular phone. Make the window wider slowly, and add a media query where the page starts to look stretched.

## Sizes that adapt

```css
h1 {
  font-size: clamp(1.75rem, 5vw, 3rem);
}
```

`clamp(smallest, preferred, largest)` lets the heading grow with the screen but never become too small or too big. `5vw` is 5% of the screen's width.

## Fingers are bigger than a mouse pointer

- Make buttons and links in menus at least about 44 px high.
- Leave space between them.
- Don't hide anything important behind `:hover`. Phones have no hover.

## Respect the visitor's settings

```css
@media (prefers-color-scheme: dark) {
  body { background: #121212; color: #eeeeee; }
}

@media (prefers-reduced-motion: reduce) {
  * { animation: none; transition: none; }
}
```

The first gives a dark page to people who chose dark mode. The second stops movement for people who feel ill when things move on the screen.

## Test it

In Chrome, open Inspect and click the phone icon to try different screen sizes. Then test on a real phone too. Look for sideways scrolling, text that is too small and buttons that are hard to press.

## Practice

1. Make your page from the earlier lessons fit a screen 360 px wide with no sideways scrolling.
2. Add a media query that gives your gallery a different background on wide screens. At which width does it change?
3. What is the font size from `clamp(1rem, 4vw, 2rem)` on a screen 600 px wide, if 1rem is 16 px?

*Answer to 3: 4% of 600 is 24 px, which is between 16 and 32, so 24 px.*

@lesson Meaningful HTML and forms | 25
# Meaningful HTML and forms

## Elements that say what they are

You could build a whole page from `<div>`, a box with no meaning. It would look right, but a screen reader or a search engine couldn't tell the menu from the article. **Semantic** elements have a meaning:

| Element | For |
|---|---|
| `<header>` | the top of the page: name, logo |
| `<nav>` | the main links |
| `<main>` | the main content, once on each page |
| `<section>` | a part with its own heading |
| `<article>` | something complete on its own: a post, a news story |
| `<footer>` | the bottom: contact, copyright |

Use `<div>` when nothing else fits, for example only to group things for a layout.

Use a `<button>` for something you press and an `<a>` for going to another page. A `<div>` that looks like a button can't be reached with the keyboard.

## Forms

```html
<form action="/join" method="post">
  <label for="name">Your name</label>
  <input id="name" name="name" autocomplete="name" required>

  <label for="email">Email</label>
  <input id="email" name="email" type="email" autocomplete="email" required>

  <label for="class">Class</label>
  <select id="class" name="class">
    <option value="8">Class 8</option>
    <option value="9">Class 9</option>
    <option value="10">Class 10</option>
  </select>

  <label for="message">Why do you want to join?</label>
  <textarea id="message" name="message" rows="4" maxlength="500"></textarea>

  <button>Join the club</button>
</form>
```

- Each `<label for="...">` is tied to the input with the same `id`. Tap the label and the cursor jumps into the box.
- `name` is the word that the server receives together with the value. An input without a `name` isn't sent at all.
- `type="email"` checks the shape of the address and shows a keyboard with @ on phones. Try `tel`, `number`, `date` and `password` too.
- `required` and `maxlength` let the browser check the form before sending it.

**A placeholder isn't a label.** The grey hint disappears as soon as you type, and it is often too pale to read.

This form doesn't send its data anywhere yet, because that needs a server. You'll build one in a later course.

## Never trust the form alone

Anyone can use Inspect to remove `required`. The browser's checks are there to help honest visitors. The server must check everything again.

## Check your page with the keyboard

Put the mouse away. Press **Tab** to move, **Shift + Tab** to go back and **Enter** to press. Can you reach everything? Can you see where you are? Never remove the outline around the focused element unless you replace it with something just as clear:

```css
a:focus-visible, button:focus-visible, input:focus-visible {
  outline: 3px solid #f4a300;
  outline-offset: 2px;
}
```

## Practice

1. Rebuild your page with `<header>`, `<nav>`, `<main>` and `<footer>`.
2. Write a form for ordering books: name, phone number, book (a list) and number of copies from 1 to 5.
3. What is wrong with `<input placeholder="Phone">`?

*Answers: (2) For the copies: `<input type="number" min="1" max="5">` with a label. (3) It has no label and no `name`.*

@lesson Project: your own website | 40
# Project: your own website

Build a one-page site about yourself, a club, or a place you love. Here is a complete starting point that uses everything you've learned.

## index.html

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Green Club: planting trees at our school</title>
    <meta name="description" content="Our school's Green Club plants trees and looks after the garden.">
    <link rel="stylesheet" href="style.css">
  </head>
  <body>
    <header class="top">
      <strong>Green Club</strong>
      <nav aria-label="Main">
        <a href="#about">About</a>
        <a href="#work">Our work</a>
        <a href="#join">Join</a>
      </nav>
    </header>

    <main>
      <section class="hero">
        <h1>We plant trees at our school</h1>
        <p>Every Thursday after class. Everyone is welcome.</p>
        <a class="button" href="#join">Join us</a>
      </section>

      <section id="about">
        <h2>About us</h2>
        <p>We are students who want more shade and cleaner air.</p>
      </section>

      <section id="work">
        <h2>Our work</h2>
        <div class="cards">
          <article class="card"><h3>Trees</h3><p>Mango, neem and krishnachura.</p></article>
          <article class="card"><h3>Garden</h3><p>Vegetables behind the library.</p></article>
          <article class="card"><h3>Clean-up</h3><p>One hour on the first Saturday.</p></article>
        </div>
      </section>

      <section id="join">
        <h2>Join</h2>
        <p>Come to room 12 on Thursday, or talk to any member.</p>
      </section>
    </main>

    <footer><p>Made by the Green Club.</p></footer>
  </body>
</html>
```

## style.css

```css
*, *::before, *::after { box-sizing: border-box; }

:root {
  --green: #006a4e;
  --pale: #eef6f2;
}

body {
  margin: 0;
  font-family: system-ui, sans-serif;
  line-height: 1.6;
  color: #1c1c1c;
}

.top, main, footer { max-width: 60rem; margin: 0 auto; padding: 1rem; }
.top { display: flex; flex-wrap: wrap; gap: 1rem; justify-content: space-between; }
.top nav { display: flex; gap: 1rem; }
a { color: var(--green); }

.hero { background: var(--pale); padding: 2rem 1rem; border-radius: 1rem; }
h1 { font-size: clamp(1.75rem, 5vw, 3rem); line-height: 1.2; }

.button {
  display: inline-block; padding: 0.75rem 1.25rem; border-radius: 0.5rem;
  background: var(--green); color: white; text-decoration: none;
}

.cards { display: grid; gap: 1rem; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); }
.card { border: 1px solid #ccd8d2; border-radius: 0.75rem; padding: 1rem; }
```

`--green` is a **custom property**. Change it once and every place that uses `var(--green)` changes.

## Make it yours

Change the topic, words, colours and sections. Add at least one image with an `alt` text and one table or list. Don't publish your home address, phone number or other private details, or photos of friends without asking them.

## Checklist

1. One `<h1>`, and headings in order.
2. No sideways scrolling at 360 px.
3. You can reach every link with Tab and see where you are.
4. Text is easy to read on its background.
5. Every image has an `alt`.
6. Paste your HTML into the W3C checker at **validator.w3.org** and fix the errors.

## Put it online

**GitHub Pages** hosts simple sites free of charge. Create a GitHub account (you must be at least 13), make a new public repository, upload your files, then open **Settings → Pages** and choose the `main` branch. After a few minutes your site has its own address. The Git & GitHub course explains this in detail.

## Practice

1. Build your site and go through the checklist.
2. Ask two people to use it on their phones. Watch without helping, and write down where they get stuck.
3. Improve one thing they found difficult.

## What's next

Your page looks good but doesn't *do* much yet. Continue with **JavaScript for the Web**.
