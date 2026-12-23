@module Module 1 · Inside a computer
@lesson Input, processing, storage, output | 15
# Input, processing, storage, output

A phone, a laptop, a cash machine and the ticket machine at a metro station look very different. Inside, they all do the same four jobs.

| Job | Question | Example on a phone |
|---|---|---|
| **Input** | What goes in? | Your finger on the screen, your voice, the camera |
| **Processing** | What is done with it? | The processor works out what you typed |
| **Storage** | What is kept? | Photos and messages |
| **Output** | What comes out? | Picture, sound, vibration |

## Follow one photo

1. You press the camera button. (input)
2. Light falls on the camera's sensor, which measures it. (input)
3. The processor turns the measurements into a picture and makes it brighter. (processing)
4. The photo appears on the screen. (output)
5. It is saved, so that you still have it tomorrow. (storage)

All this takes less than a second.

## Some devices do two jobs

A **touch screen** shows a picture (output) and feels your finger (input). A memory card is storage. A printer is output, and a scanner is input. A printer that can also scan is both.

## Two kinds of memory

People often mix these up:

- **RAM** is the computer's working table. It holds what you are using right now. When the power goes off, the table is cleared.
- **Storage** (an SSD, a hard disk or the phone's internal storage) is the cupboard. Things stay there without power.

This is why you lose an essay that you didn't save when the electricity goes, and why a phone with little RAM becomes slow when many apps are open.

> The shop says: "8 GB RAM, 256 GB storage." The table is 8 GB large, and the cupboard is 256 GB large.

## A computer does what it is told

The processor is very fast, but it doesn't understand. It follows instructions, one after another. If the instructions are wrong, the result is wrong, only faster. A set of instructions is called a **program**, and an **app** is a program too.

## Practice

1. Sort into input, output, storage or both: keyboard, loudspeaker, USB stick, touch screen, microphone, projector.
2. Describe the four jobs for a calculator that works out 12 × 5.
3. You typed for an hour, didn't save, and the power went off. Where was your text, and why is it gone?

*Answers: 1. Input: keyboard and microphone. Output: loudspeaker and projector. Storage: USB stick. Both input and output: touch screen. 2. Input: you press the keys. Processing: it multiplies. Storage: it remembers 12 while you type 5. Output: it shows 60. 3. In RAM, which is cleared without power.*

@lesson Hardware and software | 15
# Hardware and software

**Hardware** is every part that you can touch. **Software** is the programs that tell the hardware what to do. A phone without software is an expensive piece of glass. Software without hardware can't do anything.

## The main hardware

| Part | Job | Compare it with |
|---|---|---|
| **CPU** (processor) | Carries out the instructions | The cook |
| **RAM** | Holds what is in use now | The kitchen table |
| **SSD or hard disk** | Keeps everything | The store room |
| **GPU** | Draws pictures, and does many small calculations at the same time | A hundred helpers who all chop |
| **Motherboard** | Connects the parts | The kitchen itself |
| **Battery or power supply** | Gives electricity | The gas |

In a phone, most of these parts sit together on one small chip.

## Layers of software

```text
You
Apps              browser, games, camera
Operating system  Android, Windows, iOS, Linux
Hardware          processor, memory, screen
```

The **operating system** is the most important program. It starts first, shares the memory and the processor between the apps, looks after the files, and decides whether an app may use your camera. Apps don't talk to the hardware directly. They ask the operating system.

## Updates

An update repairs mistakes, and many of these mistakes would let criminals in. So:

- Install updates of the operating system and the apps soon.
- Install them only from the settings or the official shop, never from a pop-up that says "Your phone is infected!"
- Use Wi-Fi if your mobile data is expensive, and charge the battery first.

## Free, paid, open

- **Paid software**: you buy it or pay each month.
- **Free of charge**: costs nothing, but may show adverts or collect data about you.
- **Open source**: everyone may read, use and improve the program, for example LibreOffice, Firefox or Linux.

A "cracked" copy of a paid program breaks the law, and it is a common way to catch a virus. Look for a free program that does the same job. LibreOffice can write texts and make tables, and GIMP can edit pictures.

## When something doesn't work

Try the simple things first, in this order:

1. Is it switched on, charged and connected?
2. Close the app and open it again.
3. Restart the device. This clears the RAM and starts everything fresh.
4. Is the storage full? Is an update waiting?
5. Search for the exact error message.

## Practice

1. Hardware or software: Android, mouse, WhatsApp, battery, Excel, RAM?
2. An app can't open the camera. Which layer decides whether it may, and where can you change that?
3. Your friend offers you a "free full version" of an expensive game on a USB stick. What do you say?

*Answers: 1. Hardware: mouse, battery, RAM. Software: Android, WhatsApp, Excel. 2. The operating system. Look in the settings under apps and permissions. 3. No, thank you: it is probably an illegal copy and could contain a virus.*

@lesson Binary: how computers count | 25
# Binary: how computers count

Inside a computer there are billions of tiny switches. Each one is either **off** or **on**. We write this as **0** or **1**. One such digit is a **bit**. With enough bits you can store numbers, texts, photos and songs.

## From ten to two

We count in tens because we have ten fingers. In the number 345, each place is worth ten times the place to its right:

345 = 3 × 100 + 4 × 10 + 5 × 1

In **binary**, each place is worth **two** times the place to its right:

| 16 | 8 | 4 | 2 | 1 | |
|---|---|---|---|---|---|
| 0 | 1 | 1 | 0 | 1 | = 8 + 4 + 1 = **13** |

To read a binary number, add the values of the places that have a 1.

## Counting

| Number | Binary |
|---|---|
| 0 | 0 |
| 1 | 1 |
| 2 | 10 |
| 3 | 11 |
| 4 | 100 |
| 5 | 101 |
| 6 | 110 |
| 7 | 111 |
| 8 | 1000 |

You can count on one hand with this. The thumb is 1, then come 2, 4, 8 and 16. With all five fingers up you reach 31.

## From our numbers to binary

Take away the largest place value that fits, again and again. For 21:

1. 16 fits: 21 − 16 = 5. Write 1 under 16.
2. 8 doesn't fit into 5. Write 0.
3. 4 fits: 5 − 4 = 1. Write 1.
4. 2 doesn't fit. Write 0.
5. 1 fits. Write 1.

21 is **10101**.

If you know some Python, you can check it:

```python
print(bin(21))          # 0b10101
print(int("1101", 2))   # 13
```

`0b` only means "this is binary".

## Bytes

Eight bits are one **byte**. One byte can have 256 different values, from 0 to 255, because each bit doubles the possibilities: 2 × 2 × 2 × 2 × 2 × 2 × 2 × 2 = 256.

| Name | About |
|---|---|
| 1 kilobyte (KB) | 1,000 bytes: a short message |
| 1 megabyte (MB) | 1,000 KB: a photo has a few |
| 1 gigabyte (GB) | 1,000 MB: about an hour of video |
| 1 terabyte (TB) | 1,000 GB |

Some programs count with 1,024 and not with 1,000. That is one reason why a new 256 GB disk seems a little smaller on your screen.

## Everything becomes numbers

- **Text**: each character has a number. A is 65, and অ is 2437.
- **Pictures**: a photo is made of small dots called **pixels**. Each has three numbers, for red, green and blue.
- **Sound**: the position of the sound wave, measured many thousand times each second.

```python
print(ord("A"), ord("অ"))    # 65 2437
```

The computer doesn't know whether a number is a letter or a colour. The program decides how to read it.

## Practice

1. What is 10110 in our numbers?
2. Write 12 and 25 in binary.
3. How many different values can you store with 3 bits?
4. How many photos of 4 MB fit on 1 GB?

*Answers: 1. 16 + 4 + 2 = 22. 2. 1100 and 11001. 3. 8. 4. 250.*

@module Module 2 · Files and the internet
@lesson Files, folders and the cloud | 20
# Files, folders and the cloud

A **file** is a piece of stored information with a name: one photo, one essay, one song. A **folder** holds files and other folders. With a few habits you find everything again, and you never lose your homework.

## The name and the ending

A file name has two parts: `essay-water-cycle.docx`. The ending tells the computer which kind of file it is.

| Ending | Kind |
|---|---|
| .docx, .odt | Text that you can edit |
| .pdf | A finished page that looks the same everywhere |
| .jpg, .png | Pictures |
| .mp3, .mp4 | Sound, video |
| .xlsx, .csv | Tables |
| .zip | Several files packed into one |
| .exe, .apk | Programs. Open these only if you trust the source! |

If you change the ending, you don't change the file. A photo renamed to `.pdf` is still a photo, and it may no longer open.

## Names that help

`final.docx`, `final2.docx`, `final-really.docx`: which one do you hand in? Better:

- say what it is: `science-water-cycle`
- put the date with the year first: `2026-03-14-science-water-cycle`. Then the list sorts itself by date.

A simple tree is enough:

```text
School
├── Bangla
├── English
└── Science
    ├── 2026-03-14-water-cycle.docx
    └── photos
```

## What is the cloud?

The **cloud** is other people's computers, in large buildings far away. Google Drive, OneDrive and Dropbox keep your files there.

| Good | Not so good |
|---|---|
| You can open the file on any device | You need the internet, at least sometimes |
| It survives a broken or stolen phone | The free space is limited |
| Several people can write together | You trust the company with your files |

## Sharing

Before you press "Share", check two settings:

1. **Who?** Only certain people, or everyone with the link?
2. **What may they do?** Only look, comment, or change?

A link "for everyone" can be passed on. Don't use it for private things.

## Two copies are safer than one

Phones fall into water. Disks break without a warning. Keep important files in **at least two places**, for example on the laptop and in the cloud. Also remember: if a folder is **synchronised** and you delete a file on the phone, it disappears from the cloud too. Look in the bin quickly, because it is emptied after some time.

## Practice

1. Which ending would you choose to hand in a finished essay that nobody should change by accident?
2. Give a good name to a photo of your class trip to Sonargaon on 5 February 2026.
3. You want five friends to write on one text. Which sharing settings do you choose?

*Answers: 1. .pdf. 2. For example 2026-02-05-class-trip-sonargaon.jpg. 3. Only these five people, and they may edit.*

@lesson How the internet delivers a web page | 20
# How the internet delivers a web page

You type an address, and a page appears in about a second. In that second, your request may have travelled to another continent and back.

## Internet and web

These aren't the same. The **internet** is the network: cables, radio links and computers all over the world. The **web** is one thing that uses it: the pages that you open in a browser. Email, video calls and online games use the internet too.

Most data between countries travels through cables on the **bottom of the sea**. Bangladesh is connected at Cox's Bazar and Kuakata.

## The journey

Suppose you open `https://en.wikipedia.org`.

1. **Your browser needs a number.** Computers find each other by an **IP address**, such as 192.0.2.10. So it asks a **DNS** server: "Which number belongs to this name?" DNS works like the contacts on your phone: you know the name, and it knows the number.
2. **The browser sends a request** to the computer with that number. This computer is called a **server**: "Please give me the main page."
3. **The request goes through routers.** Each router passes it on to the next one in the right direction, like sorting offices for letters.
4. **The server answers** with the page.
5. **The browser draws it.** The page often needs more files, such as pictures and fonts, so the browser asks again for each of them.

## Packets

Large things aren't sent in one piece. They are cut into small **packets**. Each packet carries the address and a number. They may take different ways, and your device puts them together again in the right order. If one gets lost, only that one is sent again.

## Reading an address

`https://www.example.com/books/science?page=2`

| Part | Meaning |
|---|---|
| `https` | The connection is encrypted |
| `www.example.com` | The name of the server |
| `/books/science` | The page on it |
| `?page=2` | Extra information |

Read the server's name **from the right**, before the first single `/`. `google.com.win-prize.example` belongs to `win-prize.example` and not to Google.

## What the lock means

The lock, or `https`, says: nobody on the way can read or change what you send. It **doesn't** say that the owner of the page is honest. Criminals can have a lock as well.

## Why is it slow?

- The Wi-Fi signal is weak: go closer to the router.
- Many people share one connection.
- The page is large, for example full of videos.
- The server is far away or has too many visitors.

Try another page. If that one is fast, the problem isn't yours.

## Practice

1. Put in order: the server answers, the browser asks DNS, the browser draws the page, the browser sends the request.
2. Who owns `facebook.com.login-check.example`?
3. The lock is there, and the page offers a new phone for ৳500. Is it safe?

*Answers: 1. DNS, request, answer, draw. 2. login-check.example. 3. No. The lock only protects the way. The offer smells like a trick.*

@lesson Searching like a researcher | 20
# Searching like a researcher

A search engine doesn't search the live web at that moment. Its programs visit billions of pages beforehand and build an enormous index, like the one at the end of a textbook. Your words are compared with that index.

## Better words

Use the words that would stand **on the page** that you want.

| Instead of | Try |
|---|---|
| why is my plant sick | tomato leaves yellow brown spots |
| that war in 1971 | Bangladesh Liberation War 1971 timeline |
| phone broken help | the exact error message |

Search in Bangla and in English. The results differ, and one of them may be much better.

## Useful tricks

| You type | You get |
|---|---|
| `"climate change in Bangladesh"` | Pages with exactly these words |
| `mango -recipe` | Mango, but without "recipe" |
| `rainfall site:gov.bd` | Only pages of the government of Bangladesh |
| `photosynthesis filetype:pdf` | Only PDF files |

There is no space after the minus sign or the colon. These work in Google, and most of them in other search engines too.

## Look at the results before you click

- **Adverts** come first and are marked "Sponsored" or "Ad". Somebody paid for that place.
- Read the **address**. Is it a university, a newspaper, a shop, a private blog?
- An answer written by **AI** may stand at the top. It can be wrong. Open the sources below it.
- First place doesn't mean best. Look at three or four results.

## Wikipedia

Wikipedia is a good place to **begin**. You get an overview, the right words for your next search and, at the bottom, a list of sources. Follow these sources, and name them in your homework and not only Wikipedia.

## Write down where you found it

For each fact, note the page, the address and the date:

> Bangladesh Bureau of Statistics, bbs.gov.bd, seen on 14 March 2026.

Then your teacher can check it, and so can you. Write in your **own words**. If you copy a sentence, put it in quotation marks and name the source. Copying without saying so is called **plagiarism**.

For pictures, "I found it on Google" isn't a source and no permission. Look for pictures with a free licence, for example on Wikimedia Commons, and name the person who made them.

## A small research plan

1. Write your question in one sentence.
2. Choose three or four strong words.
3. Compare at least two sources that don't copy from each other.
4. Note facts and sources.
5. Close the pages and explain it in your own words.

## Practice

1. Write a search for official rainfall data in Bangladesh as a PDF.
2. You look for the python (the snake) and find only the programming language. What do you type?
3. Two pages give different heights for the same mountain. What do you do?

*Answers: 1. For example rainfall data site:gov.bd filetype:pdf. 2. For example python snake -programming. 3. Look at who wrote them, when, and which source they name. Then check a third one, such as an encyclopaedia.*

@module Module 3 · Safe and smart online
@lesson Strong passwords and two-step sign-in | 20
# Strong passwords and two-step sign-in

Your email account is the key to nearly everything else, because "Forgot my password" sends a link there. So protect this one first.

## How passwords are stolen

Criminals seldom sit and guess. They use:

- **Lists** of the most common passwords: `123456`, `password`, `bangladesh`
- **Things about you**: your name, birthday, school, favourite team
- **Old leaks**: a small website is hacked, and your password is then tried on Facebook and Gmail too
- **Tricks**: you type it yourself on a false page

## What makes a password strong?

**Length** helps most. Four random words that don't belong together are long and easy to remember:

`river-pencil-thunder-goat`

Choose your own words, by chance and not from a song. (And don't use this one: it is in this lesson now.)

| Password | Verdict |
|---|---|
| `rahim2012` | Name and year: guessed in moments |
| `P@ssw0rd!` | Everyone knows this trick |
| `river-pencil-thunder-goat` | Long and random: good |

How many possibilities are there? If each word is chosen by chance from a list of 7,776 words, then:

```python
print(7776 ** 4)    # 3656158440062976
```

That is more than 3 quadrillion.

## Three rules

1. **A different password for each important account.** Then one leak opens only one door.
2. **Never tell anyone.** Not your friend, not "the support team". Real support never asks for it.
3. **Write them down safely if you must.** A **password manager** is best: an app that remembers all of them behind one strong password. A notebook locked away at home is better than the same password everywhere.

## Two-step sign-in

With **two-step sign-in** (also called 2FA) you need two things: something you **know**, the password, and something you **have**, usually your phone. A thief with your password still stands outside.

Turn it on in the security settings of your email account first. Then:

- An app that shows codes is safer than an SMS, but an SMS is much better than nothing.
- Save the **backup codes** on paper, in case you lose the phone.
- **Never give the code to anyone.** If somebody calls and asks for "the code that you just got", they are in the middle of stealing your account.

A **passkey** is a newer way: you unlock the account with your fingerprint or phone PIN, and there is no password that could be stolen. Use it if it is offered on your own device.

## On a shared computer

In a computer lab or a cyber café: use a private window, don't let the browser save the password, and **sign out** at the end. Closing the window isn't always enough.

## If it happened

1. Change the password at once, from a safe device.
2. Choose "Sign out of all devices" in the settings.
3. Change it everywhere else where you used the same one.
4. Tell your friends, because the thief may write to them in your name.
5. Tell an adult whom you trust. It isn't your fault.

## Practice

1. Which is stronger: `Dhaka@123` or `spoon-violet-ladder-storm`? Why?
2. A "bKash officer" calls and asks for the code in your SMS. What do you do?
3. Turn on two-step sign-in for your email today. Where do you keep the backup codes?

*Answers: 1. The second: it is longer, and the words were chosen at random. The first uses a city and a well-known pattern. 2. End the call and tell nobody the code. If you are worried, call the official number yourself.*

@lesson Phishing and scams | 20
# Phishing and scams

**Phishing** means fishing for your data. Somebody pretends to be your bank, your school or a friend, and wants you to click, pay or tell a secret. It works on clever people too, because it plays with feelings.

## Three feelings to watch

- **Fear**: "Your account will be closed today!"
- **Greed**: "You have won a phone!"
- **Pity or trust**: "Hi, it's me, I have a new number. I need ৳3,000 quickly."

And nearly always there is **hurry**. If a message makes your heart beat faster, that is the sign to stop.

## Look at an example

> **From:** Facebook Security `help@fb-secure-login.example`
> Dear user, your account break our rules. Confirm your password within **2 hours** or it will be deleted:
> `http://facebook.com.verify-user.example/login`

What is wrong here?

1. The sender's address doesn't end in a domain of Facebook.
2. "Dear user": they don't know your name.
3. The mistake in the first sentence. (But careful: with AI, many scams are now written perfectly.)
4. Only two hours.
5. The link belongs to `verify-user.example`.

## Tricks that are common here

| Trick | How it goes |
|---|---|
| **Mobile money** | "I sent you money by mistake, please send it back." The SMS was false. Check your balance in the app first |
| **The code** | Someone "from the company" asks for your PIN or the code from an SMS |
| **The job** | "Earn ৳2,000 a day from home. Just pay the registration first" |
| **The cheap offer** | A phone at half the price, pay before you see it |
| **The new number** | A "relative" writes from an unknown number and needs money |
| **The copied voice** | AI can imitate a voice. Agree on a secret question in your family |

A real company never needs your PIN, your password or your code.

## Stop, check, ask

1. **Stop.** Don't click and don't answer. Nothing bad happens if you wait ten minutes.
2. **Check another way.** Open the app yourself, or call the number that you already know. Never use the number in the message.
3. **Ask** a parent, a teacher or a friend. Scammers like it when you are alone, and often say "Don't tell anyone."

## If you fell for it

It happens to professionals. Act quickly:

- Password given away: change it, and sign out of all devices.
- Money sent: call the official helpline of the bank or the mobile money service immediately. Minutes count.
- Take screenshots before you delete anything, and report it to the police.
- Someone threatens you, for example with a photo: **don't pay, and don't stay alone with it**. Tell an adult whom you trust. In Bangladesh, the child helpline is **1098** and the emergency number is **999**.

## Practice

1. Find three warning signs: "Congratulations!!! Your number won ৳50,000. Send ৳500 tax to 01XXXXXXXXX before 6 pm. Tell nobody."
2. Your aunt writes from a new number and needs money for a hospital. What do you do?
3. Explain to your grandparents in three sentences what they must never say on the phone.

*Answers: 1. For example a prize without a competition, paying first, hurry, and the secret. 2. Call her on the old number, or ask something that only she knows. 3. For example "Never tell your PIN. Never tell a code from an SMS. If someone hurries you, end the call and ring me."*

@lesson Checking facts and spotting fake news | 25
# Checking facts and spotting fake news

False news often travels faster than true news, because it is surprising and makes us angry. Each time someone shares it without checking, it grows. You can be the place where it stops.

## Words to know

- **Misinformation**: it is false, but the person who shares it believes it.
- **Disinformation**: somebody made it false on purpose.
- **Satire**: a joke in the form of news. Without its first page, it can look real.
- **Out of context**: a real photo with a false story. This is very common, because it is so easy.

## Four moves

Researchers studied how professional fact-checkers work. They don't stare at the page. They **leave it** and look what others say. The four moves are called **SIFT**:

1. **Stop.** Do you feel angry or delighted? Then don't share yet.
2. **Investigate the source.** Who is behind this page? Search for its name.
3. **Find better coverage.** Do several serious newspapers report it? If something huge happened, it won't be on one page only.
4. **Trace it back.** Find the original: the complete video, the real study, the first photo.

## Checking a photo

Use a **reverse image search**: upload the picture to Google Lens or TinEye, and you see where else it has appeared. A photo of a "flood in Sylhet yesterday" that was already online in 2017, in another country, isn't from yesterday.

Then look closely: signs in the wrong language, clothes that don't fit the weather, number plates.

## Pictures and videos by AI

AI can now make photos, voices and videos of things that never happened. Strange hands or melted letters may give them away, but the tools improve quickly, so **you can't rely on your eyes**. The question "Who published it first, and who confirms it?" works for old and new tricks alike.

## Numbers can lie as well

> "Crime doubled in our town!"

From 1 case to 2 cases? Ask: how many, compared with what, since when, and who counted?

## Health news

Wrong advice about health can hurt people. "Doctors don't want you to know this" is a warning sign. Look at the World Health Organization (who.int) or the health ministry, and ask a doctor or pharmacist.

## Before you share

Ask yourself three questions:

1. Did I read all of it, or only the headline?
2. Do I know who says it, and does someone else confirm it?
3. Could it hurt somebody if it is wrong?

If one answer worries you, don't share. "I'm not sure" is a good sentence.

If a friend shares something false, write privately and kindly: "I looked it up, and the photo is from 2017. Here is the link." Nobody likes to be laughed at in public.

## Practice

1. Choose a surprising message from your family's group. Do the four moves. What did you find?
2. Upload a photo from the news to a reverse image search. When did it first appear?
3. A page says "Schools closed tomorrow!" Where do you check?

*Answer to 3: on the page of your school or the education ministry, and in at least one serious newspaper. Not only in the comments.*

@lesson Your digital footprint | 20
# Your digital footprint

Everything that you do online leaves traces, like feet in wet sand. Only these feet don't always disappear with the next wave.

## Two kinds of traces

- **Active**: what you post yourself, such as photos, comments and likes.
- **Passive**: what is collected while you do something else, such as pages you visit, your location, and how long you watched a video.

Companies use the second kind to choose adverts and to keep you on the screen. That is how many free apps earn their money.

## Once online, always online?

You can delete a photo. But others may have taken a screenshot, forwarded it or saved it. So ask before you post:

> Would it be all right if my grandmother, my future teacher and a stranger saw this in five years?

## What a photo tells

A happy photo in school uniform in front of your house, with "Alone until Friday!", tells a stranger your school, your home, and that nobody is there.

Don't put these online: your address, phone number, birth certificate or identity card, tickets with codes, and where you are **right now**. Post the trip when you are back.

## Settings that take five minutes

1. Make your profiles **private**, so that only people you know can see them.
2. Look at **who can write to you**.
3. Open the permissions on your phone. Does a torch app need your contacts and your location? No.
4. Turn off the location in the camera if you share many photos.
5. Delete old accounts and apps that you no longer use.

Many services have a minimum age, often 13. The rules protect you, so don't cheat about it.

## Other people's footprints

A photo of your friend belongs to your friend's footprint too. **Ask first.** If someone wants a picture removed, remove it. Never forward an embarrassing or private photo of anybody, not even "as a joke". It can hurt a person badly and may also be against the law.

## When people are cruel

If somebody insults or threatens you online:

1. Don't answer. It is what they want.
2. Keep proof: take screenshots.
3. Block and report.
4. Tell someone you trust: a parent, a teacher, an older friend. You don't have to solve it alone.

If you see it happening to someone else, write to that person. "I saw that. It wasn't okay. Are you all right?" can change a day.

## A good footprint

Traces can also help you. A small project, a drawing, a helpful answer or a blog about birds in your village shows what you can do. The projects in your Skill Passport are part of this too.

And sometimes the best thing is to leave no trace at all: put the phone away one hour before you sleep.

## Practice

1. Search for your own name in quotation marks. What does a stranger find?
2. Open the app permissions on your phone and remove two that make no sense.
3. A classmate posts a funny photo of you without asking. What do you write?

*Answer to 3: friendly and clear, for example "Please take this photo down. I don't want it online. Next time, ask me first."*

## What's next

You now know how a computer works and how to move safely online. Continue with **Coding with Scratch & Python** to tell the computer what to do, or with **AI & Machine Learning Basics** to see how machines learn from examples.
