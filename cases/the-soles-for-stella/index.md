# Case: the soles for Stella

> **The case.** A shoemaker makes ten pairs of shoes for a dance group, and an agent writes the slips for the cutter. The soles for Stella are 37 millimetres too long, and no step reports an error. You find the place where the length changed, and you decide what has to happen before the agent writes another slip.

![Four cards in a row, joined by arrows: the foot books, the harness that saves a copy of a long book, the agent that searches the books and writes the slips, and the cutter. Below them stand four suspects in dashed outlines: the saved copies, which point to the harness; the new line and the names, which point to the agent; and the cutter.](diagrams/01-from-the-foot-book-to-the-sole.svg)

*The way of a length, from the foot book to the knife. Each suspect points to the step where it could have spoiled it.*

> **Before you start.** The workshop, its people and all lengths are invented. What each evening's run does with these ten books was played through by a small program, for the old way of working, the new one and every repair. The results of the ten repeats in Section 2 are invented to match.
>
> **You need:** [post 06](hrn-006), [post 08](hrn-008), [post 09](hrn-009) and [post 10](hrn-010). [Post 07](hrn-007) belongs to the same part, and this case does without it.
>
> **How it works:** nine questions. Answer each one before you open it, because the next part of the story gives the answer away.

---

## 1. Friday, ten o'clock

You look after the software of a shoemaker in a small Greek mountain town. The workshop keeps a foot book for each customer: orders first, then the measurements, then twenty years of repairs. Since April an agent reads these books in the evening and writes the slips for the next morning. The cutter cuts by the slips.

This week's order comes from a folk-dance group. It dances in the square on Saturday of next week, in new shoes. Each evening the agent wrote slips for one part of the shoe: the heels on Monday, the linings on Tuesday, the uppers on Wednesday, the soles on Thursday.

This morning Roza and Stella came to try on theirs. Roza's soles are a finger's width too long. Stella can stand on hers with room for a sandwich.

Somebody who jumps in shoes like these can break an ankle, so the dancers come first. Nothing cut today is sewn, and nobody takes a new shoe home. The group practises in its old ones. Until you know more, the shoemaker writes the slips by hand, from the books.

You note four suspects:

| Suspect | What would have happened |
|---|---|
| The cutter | The cutter mixed up two slips, or misread one |
| The names | The model took one dancer for another |
| The new line | On Thursday the agent got a new instruction, and it upset the work |
| The saved copies | The harness saves a copy of each long book, and something broke on the way |

You lay a ruler on the soles, and then you open Thursday's log:

| | Roza | Stella |
|---|---|---|
| Length of the cut sole | 247 mm | 279 mm |
| The agent asked for | Ρόζα, "sole length" | Στέλλα, "sole length" |
| The reply | 247 mm | 279 mm |
| The slip | Roza, 247 mm | Stella, 279 mm |

> **Case question 1.** Whom may you cross out?
>
> - **A.** Only the cutter. A model can still mix up ten dancers without leaving a trace.
> - **B.** The cutter and the names.
> - **C.** Nobody, until you have asked the agent why it wrote 279.

<details>
<summary>Check your answer</summary>

**B.** The soles are as long as the slips say. And the model asked for the right dancer, received a number and copied it. If it had confused two people, you would see it in the request or on the slip. The two messages of a tool call ([post 06](hrn-006)) are good witnesses: they show what was asked and what came back. The agent's own explanation would be a guess, because it keeps nothing of Thursday.

</details>

So the reply was already wrong. The foot books themselves are right: Roza's says 236, and Stella's says 242.

## 2. One new line

Your colleague already has a favourite. On Thursday afternoon a line was added to the agent's memory file:

*"First fetch the books of all customers on the list, then write the slips. [two slips missing, Wednesday]"*

The note in brackets has a story. The harness stops every run after 25 turns. A long book takes the agent three turns: it fetches the book, searches it and writes the slip. A short book needs no search, so it takes two. One last turn says that the work is done. On Monday and Tuesday the group had eight dancers, all with long books. On Wednesday two more joined, Maria and Liza, with short ones, and in the evening their slips were missing, so the shoemaker wrote them by hand. With the new line, the agent asks for all ten books in one turn. Thursday's run took four turns.

You repeat Thursday's job ten times with the line and ten times without it. For this test the harness allows 40 turns. Without the line, the agent takes one customer after another, as before. Then you compare all slips with the books:

| | Wrong slips in each run |
|---|---|
| With the line | Roza, Markos and Stella, ten times out of ten |
| Without the line | none, ten times out of ten |

Markos had not come to try on anything yet. The soles go into the box with the others.

> **Case question 2.** What may you write in the report?
>
> - **A.** "The line is the cause. We delete it, and the matter is closed."
> - **B.** "The line has confused the model, because it now reads too much at once."
> - **C.** "The error appears with the line. Why a search for Stella then returns 279 is still open."

<details>
<summary>Check your answer</summary>

**C.** The line changes the *order* of the work, and an order contains no millimetres. Something else must turn "all books first" into a wrong length. A treats a trigger as a cause. If the real fault stays, another trigger can find it. B does not fit the log: the model did not misread anything, it was given 279.

</details>

## 3. Four files

One suspect is left. The model does not get a long book as a whole, because it would carry the pages through the entire run. This is the offloading of [post 09](hrn-009): if a book has more than 4,000 characters, the harness saves it in a file. The agent receives a note with the name of the customer, the first and the last lines, and the advice to search for the rest. The measurements stand in the middle, so the agent has to search. It passes a name and a word, and gets the lines that contain the word.

You look into the folder where Thursday's copies lie. Every file is whole, from the first line of a book to the last. No write has failed. And there are four files.

> **Case question 3.** On Thursday eight books were longer than the limit. What fits best?
>
> - **A.** Some books were saved over others, and nothing complained.
> - **B.** The harness saved four and left the other four in the window.
> - **C.** The files are whole and there was no error, so the copies are innocent.

<details>
<summary>Check your answer</summary>

**A.** Eight were written, four are there, and each is whole. That is what remains when a new book takes the place of an old one. B breaks the harness's own rule: every book over the limit is saved, and the log shows a note for each of the eight. C proves too little. A careful write gives you the whole old file or the whole new one, and that protects you from a crash ([post 08](hrn-008)). It does not say *whose* book you are holding.

</details>

## 4. Who shares with whom

Now you open the four files and read the first line of each. Then you write down which dancers' searches went there:

| The file now holds the book of | It answered the searches for |
|---|---|
| Anna | Roza, Anna |
| Nikos | Ilias, Nikos |
| Kostas | Markos, Stella, Kostas |
| Tom | Tom |

Here is the whole group in the order of the list, which is also the order in which the books were saved. The column "Book" gives the length in the foot book, in millimetres.

| | Name in the book | Read as | Book | Slip |
|---:|---|---|---:|---:|
| 1 | Ρόζα | Roza | 236 | 247 |
| 2 | Μάρκος | Markos | 271 | 279 |
| 3 | Ηλίας | Ilias | 264 | 264 |
| 4 | Tom | Tom, who teaches English | 281 | 281 |
| 5 | Άννα | Anna | 247 | 247 |
| 6 | Στέλλα | Stella | 242 | 279 |
| 7 | Νίκος | Nikos | 264 | 264 |
| 8 | Κώστας | Kostas | 279 | 279 |
| 9 | Μαρία | Maria, short book | 240 | 240 |
| 10 | Λίζα | Liza, short book | 252 | 252 |

One more fact is in the program. The harness names each file after the customer. Before it does, it cleans the name, so that nobody can lead it out of its folder with slashes. The letters from A to Z, digits, dots and hyphens stay. Every other character becomes an underscore.

> **Case question 4.** What do dancers who share a file have in common?
>
> - **A.** They stand next to each other on the list.
> - **B.** Their names sound alike when you read them aloud.
> - **C.** Their Greek names have the same number of letters.

<details>
<summary>Check your answer</summary>

**C.** To this program, every Greek letter is "another character". Roza and Anna both become four underscores, Ilias and Nikos five, and Markos, Stella and Kostas six. Whoever comes last keeps the file. Only Tom has a name that survives the cleaning. Between Roza and Anna stand three others, so A fails, and Markos does not sound like Stella.

The cleaning is the good idea of post 09, a guard against names that climb out of the folder. It was tried with Tom, Bob and Daisy.

</details>

> **Case question 5.** Three slips are wrong. Which other slip was also written from a stranger's book?
>
> - **A.** The one for Liza, whose name has four letters like Roza's
> - **B.** The one for Ilias
> - **C.** The one for Nikos, who shares a file

<details>
<summary>Check your answer</summary>

**B.** The search for Ilias read the book of Nikos, and both have soles of 264 millimetres. The slip is right by luck. Next week, with another measurement, it might not be. Nikos came later on the list, so that file really holds the book of Nikos. Liza's book is short. It stayed in the window and was never saved.

</details>

This is why comparing slips with books was not enough. It found three wrong numbers, and there were four wrong readings.

## 5. Tuesday's question

You now know why the order matters. Until Wednesday the agent fetched one book, searched it and wrote the slip, and only then fetched the next. A book was replaced as well, but nobody needed it any more.

> **Find the mistake.** Your colleague is relieved. "So it takes the new line to do any harm. Before Thursday the agent always searched a book before it fetched the next one. Everything older than that is fine."

<details>
<summary>Show the mistake</summary>

"Always" is true for writing slips. But a person can ask something when the slips are done. The agent then goes back to a book that it fetched long ago, and in its place may lie another one. The new line is one way to come back late to a book. A question is a second way.

So look for every search that came after a later book with a name of the same length.

</details>

The workshop keeps its logs for thirty days. Before Thursday they show one such search. On Tuesday evening, when all eight slips for the linings were written, the shoemaker typed: "Does Markos still need the insert?" The agent searched the book of Markos and answered: "No insert."

In the foot book it says: "Insert, left heel, 6 mm." Kostas is the one who needs none.

On Wednesday the lining was sewn without it. The shoemaker takes the shoe apart again before lunch, and rings Markos.

## 6. Plans for the next slip

In the afternoon three plans lie on the workbench.

> **Case question 6.** Which plan do you sign?
>
> - **A.** Delete the new line and allow 40 turns, so that each book is searched before the next one arrives.
> - **B.** Add a line to the memory file: "Before you write a slip, make sure that the reply comes from the right book."
> - **C.** Each saved book gets a file of its own, with a name that is never used twice, and each reply says whose book it is.

<details>
<summary>Check your answer</summary>

**C.** It repairs the place where one book took the place of another. The file is now named with the customer's number and the number of the call, and the agent searches by that file name. If the name exists already, the harness refuses to write and says so.

A gives ten right slips tonight. You have tried it. Then you ask Tuesday's question again, and the answer is again "No insert". B is a request ([post 10](hrn-010)), and a hard one to follow. The reply was a bare line, "Sole length: 279 mm", and nothing in it said Kostas. The agent could only fetch each book again, just before each search, and it would have to remember that every time.

</details>

You also want something that notices the next fault, the one that nobody has thought of. So a small program compares the length on each slip with the foot book itself, and not with a copy. If they differ, no slip is printed. It cannot do that for a sentence such as "wants a loose heel". So the shoemaker goes on holding each sole against the dancer's outline on paper before anything is sewn.

> **Find the mistake.** "Too much effort," says your colleague. "Write the names in English letters before you clean them. Then Στέλλα becomes Stella, every dancer has a file, and we are done."

<details>
<summary>Show the mistake</summary>

For these ten it works, and you can check that: the eight long books get eight different files. But a name is not made to tell people apart. If a second Maria joins the group, and both have long books by then, one of them gets the other's shoes. The customer's number exists for exactly this purpose. The error would only have become rarer, and a rare error is harder to find.

</details>

Before the agent may work again, you play four evenings with it: Thursday with the new line, Thursday without it, Tuesday's question at the end, and an invented group with two Marias. Each time you look at the slips, and also at whose book each reply came from. All of them are right.

## 7. The line stays, or goes

Your colleague still has the memory file open, and the cursor stands behind Thursday's line.

> **Case question 7.** The files are repaired, and the limit is 25 turns again. What do you do with the line?
>
> - **A.** Keep it, because ten dancers would still not fit into 25 turns.
> - **B.** Delete it, because the error only appeared with it.
> - **C.** Keep it, and add in capitals that no book may ever be mixed up.

<details>
<summary>Check your answer</summary>

**A.** Count the turns without it: eight long books take 24, two short ones take 4, and the last word takes 1. That is 29, and the harness stops at 25. The slips for Maria and Liza would be missing again. The note tells you what the line is for, and that problem is still there. The line only brought the fault in the files to light. C adds a request about something that the harness now guarantees.

</details>

## 8. The case is closed

<details>
<summary>Close the case</summary>

The harness named its copies after the customers and replaced every Greek letter by an underscore. So names of equal length shared a file, and the last book won. As long as the agent used each book at once, this did no harm. On Tuesday a late question found the wrong book. On Thursday a sensible new line made it fetch all books first, and four searches read a stranger's book. Nobody noticed: the files were whole, the replies had no name on them, and the program had been tried with English names.

| Suspect | Verdict | What decided it |
|---|---|---|
| The cutter | innocent | the soles are as long as the slips say |
| The names | the model did not mix them up | the right name in the request, the reply copied correctly |
| The new line | the trigger, not the cause | wrong slips only with it, but Tuesday's answer was wrong without it |
| The saved copies | the cause | four files for eight long books |

**What you still do not know.** The logs of the spring are gone. Nobody can say whether somebody asked a late question then and got an answer about another foot. And you do not know whether other programs in the workshop clean names in the same way. Somebody has to look.

</details>

On Monday the cutter makes three new pairs of soles, for Roza, Markos and Stella. Stella keeps the long ones and says that they are for a taller sister.

When something is saved and fetched again, "it is complete" and "it is the right one" are two questions. Ask the second one out loud, and let what comes back carry its name. And when a new rule seems to break something, find out what it touched before you take it away.

## What to read next

- [Post 09 - Context management inside the loop: compaction, offloading, resets](hrn-009), if you called the whole files innocent. Its Section 3 has the note, the folder and the cleaned name.
- [Post 10 - Continual learning and the ratchet: every mistake becomes a rule](hrn-010), if you deleted the line. Its Section 10 asks what you must know before a rule may go.
- [Post 11 - Verification loops: tests, self-critique, fail-fast](hrn-011) opens Part III, where checks like the one against the foot book get a place in the loop.
