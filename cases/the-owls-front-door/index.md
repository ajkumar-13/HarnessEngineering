# Case: the owl's front door

> **The case.** A workshop builds nest boxes, and an owl has been sent one with a door the size of a coin. The workshop's new harness had won its test, 37 to 30. You find out why it works so much worse than its test, and at the end you decide who writes the cutting plans from tomorrow on.

![Five cards in a row, joined by arrows: the letter, the agent, the plan, the saw and the parcel. Under four of them stands a dashed suspect: difficult letters, a changed model, a test with kind marks, and a wrong cut.](diagrams/01-from-the-letter-to-the-parcel.svg)

*The way of an order, and the four places where the first list of suspects stands.*

> **Before you start.** The workshop, its people and its two harnesses are invented, and nobody should build a nest box from this page. The counts were computed: we chose how often each harness gets a letter right, and a small program played the tests. We kept a run with clear numbers. The token counts follow from sizes that we chose as well.
>
> **You need:** the six posts of Part V, above all [post 21](hrn-021), [post 22](hrn-022) and [post 23](hrn-023). The links in the answers take you to the right one.
>
> **How it works:** nine questions. Answer each one before you open it, because the next part of the story gives the answer away.

---

## 1. Thursday, nine parcels

You look after the software of a small workshop that builds nest boxes to order. People write letters: which bird, which wall, how much room there is under the roof. An agent reads the letter and writes a cutting plan, and the saw cuts what the plan says. The agent works in a harness that your colleague built.

This morning nine parcels came back. In the first is a splendid box for a tawny owl. Its door is three centimetres wide. "He has looked at it," writes the customer, "and then he looked at me."

The birds come first. It is February, and the first pairs are choosing their homes. The saw stops, and no parcel leaves the house. For the last eight working days, all plans came from a new harness, 100 of them. You write to everybody who got one of these boxes: please don't hang it up yet. If it hangs and is empty, take it down. If a bird has moved in, leave it in peace and write to us.

Then you talk to Runa, who has built nest boxes for thirty years. With the old harness, Runa compared every plan with its letter before the saw started. Now it is only every fifth plan, because the new harness did so well in its test. Eight of the 20 that Runa looked at were wrong and were put right. "I thought it was the letters," says Runa. "In February people measure in gloves."

You write down four suspects:

| Suspect | What would have happened |
|---|---|
| The saw | It cuts something else than the plan says |
| The letters | February brings harder orders than those in the test |
| The model | The provider has changed it since the test |
| The test | It gives good marks too easily |

The first one is quickly done. You lay the nine boxes beside their plans, and every board and every door is as the plan says. Then you lay the plans beside the letters. The owl's letter asked for two boxes, one for the owl and one for the blue tits in the garden, and the plan had mixed up their doors. All nine plans are wrong, and the saw is innocent.

## 2. The test

Your colleague brings the report. The old harness stopped the agent before it wrote a plan, and demanded a list of all measurements in centimetres. The new one, called "the light harness", leaves that out and is quicker. Everything else is the same.

The test has 40 letters from past years. For each letter, a program makes a new folder and puts the workshop's pattern sheet into it. It lets both harnesses work, and compares each plan with the one that Runa made for this letter at the time.

| 40 letters | Right |
|---|---:|
| Old harness | 30 |
| Light harness | 37 |

And yet eight of Runa's 20 were wrong.

> **Case question 1.** What do you do next?
>
> - **A.** Repeat the test five times, to see whether 37 was luck.
> - **B.** Collect the hardest letters of this February, and add them to the test.
> - **C.** Send the 40 test letters through the live line, as if they had come in today.

<details>
<summary>Check your answer</summary>

**C.** Test and live line disagree, and they differ in their letters, in their dates, and perhaps in something that nobody has thought of. With the same letters, one of these differences is gone. If the gap stays, repeat the test on the same morning, and the date is gone too. A alone repeats the test with everything that may be wrong in it. B is good care for a test set ([post 22](hrn-022)), but it takes for granted that the letters are to blame.

</details>

## 3. The same letters, twice

You do it before the first coffee. The plans go to you, and not to the saw. Of the 40 test letters, the live line gets 23 right.

Your colleague does not believe it and starts the test twice more. The light harness gets 36 right, and 36 again. The old one gets 30 both times, though not always on the same letters. The traces of all these runs name the same version of the light harness and the same exact version of the model. Several letters run at once, and by noon all is done.

> **Case question 2.** Who can leave the list of suspects?
>
> - **A.** The letters and the model.
> - **B.** Only the letters, because models give a different answer each time.
> - **C.** Nobody, because 23 and 36 can both be chance.

<details>
<summary>Check your answer</summary>

**A.** The letters were the same 40, and the model was the same on both sides, on one morning. Neither can explain a gap of 13. A model does vary from run to run, but the three tests lie between 36 and 37, and chance does not open such a gap. February's letters may be hard as well. We no longer need that to explain anything.

</details>

That leaves the test and its marks. The same program compared the plans on both sides, and here it said 23, so it does not pass everything. Runa also reads the 37 plans that were marked right in the first test, one by one. All 37 are right.

So the marks are honest. The light harness does write 37 good plans in the test, and 23 in the workshop. Your list is empty.

You go back to the rows of the test, letter by letter.

| Letters in the first test | Number |
|---|---:|
| Both harnesses right | 30 |
| Only the light harness right | 7 |
| Only the old harness right | 0 |
| Both wrong | 3 |

In the two tests of today, the third row is 0 as well. For comparison, your colleague has let the old harness work twice on its own. The first time it got five letters right that it got wrong the second time, and six the other way round.

> **Case question 3.** What do you make of this table?
>
> - **A.** Nothing is odd. Seven to none is what a clear winner looks like.
> - **B.** The zero is odd. Even a better harness should lose a letter now and then.
> - **C.** The three are odd. A good harness should not fail where the old one fails.

<details>
<summary>Check your answer</summary>

**B.** Two runs that know nothing of each other have their bad moments on different letters. The old harness does not even agree with itself. We computed it for a harness that is right 37 times in 40 and works by itself: it would lose about two letters in each test. One test without a loss is nothing special. Three in a row happen about once in 400 times.

A is what the sign test says: seven to none has $p = 0.016$. That test asks whether the lead is luck. Probably not. But it cannot tell you what caused the lead. C is no surprise, because some letters are hard for everybody.

</details>

It is a hint, and no proof. It says that the light harness's plans depend on those of the old one.

## 4. Letter 17

You need to see what the light harness does. The workshop's traces keep the skeleton of each run and leave out the texts, because the letters contain addresses. So you have names, outcomes and tokens. You choose letter 17, which went well in the first test, weeks ago, and badly this morning on the live line.

These are the sizes: the fixed head of every request, with tools and system prompt, has 5,200 tokens. Letter 17 has 1,400, the pattern sheet 2,300, and a finished cutting plan about 900. The request for a tool adds about 80.

| Call | Test: sent | from the cache | then | Live: sent | from the cache | then |
|---:|---:|---:|---|---:|---:|---|
| 1 | 6,600 | 6,600 | `list_files`, ok | 6,600 | 5,200 | `list_files`, ok |
| 2 | 6,750 | 6,600 | `read_file`, ok | 6,720 | 6,600 | `read_file`, ok |
| 3 | 9,130 | 6,750 | `read_file`, ok | 9,100 | 6,720 | `write_file`, ok |
| 4 | 10,110 | 9,130 | `write_file`, ok | 10,100 | 9,100 | final answer |
| 5 | 11,110 | 10,110 | final answer | | | |

An entry in the cache lives for five minutes, and a run takes about two.

> **Case question 4.** In the test, the very first call reads all its 6,600 tokens from the cache. What does that tell you?
>
> - **A.** Somebody sent letter 17, behind the same head, a few minutes before.
> - **B.** The run of letter 16 had left the 6,600 tokens there.
> - **C.** The cache of the test keeps its entries longer than the live one.

<details>
<summary>Check your answer</summary>

**A.** A cache stores the front of a request, and it is found again only if that front is the same ([post 23](hrn-023)). The run of letter 16 shares the head and not the letter. It leaves 5,200 tokens, and that is what you see on the live line. The other 1,400 are letter 17 itself. A longer life would not help C: an entry for letter 17 has to be made by somebody who sends letter 17.

</details>

Who sent it? In the test there is only one candidate. The old harness has the same head, gets the same letter, and starts with the same request.

> **Find the mistake.** "There we have it," says your colleague. "The light harness got the old one's plan out of the cache. I'll switch the cache off in the test, and then the number will be honest."

<details>
<summary>Show the mistake</summary>

A cache makes a request cheaper. It adds nothing to it. The model reads the same 6,600 tokens, whether they are charged in full or at the price of a cache read, and there is no plan among them. Without the cache, the test would cost more and say 36 or 37 again.

The cache read is a footprint. It shows that somebody was here, and not what they left behind.

</details>

So what did they leave? Look at the table once more. In the test there is one `read_file` more.

> **Case question 5.** What did the second `read_file` in the test bring back?
>
> - **A.** Letter 17 once more, because the agent wanted to be sure.
> - **B.** An error, because the file was not there.
> - **C.** A text about as long as a finished cutting plan.

<details>
<summary>Check your answer</summary>

**C.** From call 3 to call 4 the request grows by 980 tokens. Take away 80 for asking, and 900 are left. The letter would have been 1,400, and an error message is a line. The word `ok` does not help you here. It says that nobody stopped the call, and not what came back ([post 25](hrn-025)). The size does.

</details>

A size is still no name. You run letter 17 through the test again, this time with the texts switched on, and read the list of files that the light harness gets at its first step: "pattern sheet, cutting plan". It has not written a word yet.

## 5. One folder for each letter

You open the test program. For each letter it makes a new folder. Then it starts the old harness in this folder, and then the light one, in the same folder.

The old harness ends its run, and nobody clears up after it. No exit takes a file back ([post 24](hrn-024), [post 26](hrn-026)). So the light harness opens the folder and finds the pattern sheet and a finished plan. It does what a sensible worker would do. It compares the plan with the letter, leaves the good ones alone, and mends most of the bad ones. In the workshop, each order gets a new folder too, and there only the light harness works. It starts with an empty sheet of paper.

That is why it never lost a letter. It had the old one's right answers on the table.

> **Case question 6.** How should the test run, so that it shows what each harness can do alone?
>
> - **A.** The light harness starts, and the old one follows.
> - **B.** Every run of either harness gets a new folder of its own.
> - **C.** They take turns: the old one starts with half of the letters, the light one with the other half.

<details>
<summary>Check your answer</summary>

**B.** [Post 22](hrn-022) asks for runs that cannot touch each other. "One folder for each letter" sounds like that, and it is one folder for two.

You try the others as well. In A the old harness is now the one that finds a plan, and it gets about 33 right instead of 30. It wins, as it should, with a number that does not belong to it. C looks fair, because each gets the same help. But then you compare two mixtures. The gap between the harnesses shrinks to less than half of its true size, and neither number tells you what happens in the workshop.

</details>

With a folder for each run, you repeat the test three times:

| Three times 40 letters | Right |
|---|---:|
| Old harness, alone | 90 of 120 |
| Light harness, alone | 69 of 120 |

Compared letter by letter, the light harness is 17.5 points behind, with a 95% interval from 6.7 to 28.3. And 69 of 120 fits this morning's 23 of 40.

## 6. Who writes the plans?

Your colleague is ready to go back to the old harness. But Runa has been looking at the first test. "Those 37 plans were right," Runa says. "I've read them. Who wrote them?"

Nobody wrote them alone. The old harness wrote a plan, and the light one looked it over. The test measured the two in a row, and it did so three times: 37, 36 and 36, together 109 of 120.

So there are three ways to go on. In each of them, Runa compares every plan with its letter again. That takes 6 minutes, and putting a wrong plan right takes another 20. The tokens of one more run cost less than a minute of Runa's time.

> **Case question 7.** Which one do you choose?
>
> - **A.** The old harness, and then the light one in the same folder.
> - **B.** The old harness alone, as before.
> - **C.** The light harness alone, because its runs are the shortest.

<details>
<summary>Check your answer</summary>

**A.** Count the time of the person, and not only the length of a run ([post 23](hrn-023)). With both in a row, 11 of 120 plans are wrong, and an order takes $6 + 20 \times 11/120 = 7.8$ minutes of Runa's time. For the old harness alone it is $6 + 20 \times 30/120 = 11$ minutes, and for the light one 14.5.

B is safe, and nobody would blame you. It gives away an improvement that has already been measured. But keep the pair as it was in the test. If you change the order or the text of the task, it is a new harness, and it needs a new test.

</details>

Your colleague cheers up, and at once has another idea.

> **Find the mistake.** "More than nine plans in ten are right, and this time the number is real. So Runa can go back to every fifth plan. That saves five hours a week."

<details>
<summary>Show the mistake</summary>

The number is real, and the sum leaves something out. The workshop gets about 60 orders a week. With 11 wrong plans in 120, that makes five or six wrong ones, and four or five of them would be among those that nobody looks at. Each is a box to be built again, which takes two and a half hours. So the five hours saved cost about eleven, and somewhere a bird has the wrong door.

The same thought stood at the start of this case. When the light harness came, the check became smaller on the same day. Two things changed at once, and even the smaller check found eight wrong in 20, but nobody counted. From now on, Runa's corrections are counted.

</details>

## 7. The case is closed

<details>
<summary>Close the case</summary>

The test gave both harnesses the same folder, and the old one always worked first. The light harness found a finished plan and improved it. So the 37 belonged to two harnesses in a row, and the light one got the credit. In the workshop it worked alone, and more than a third of its plans were wrong. Because of the 37, Runa looked only at every fifth.

| Suspect | Verdict | What decided it |
|---|---|---|
| The saw | innocent | every board and every door was as its plan said |
| The letters | not needed | the live line failed on the old test letters too |
| The model | innocent | the same version gave 23 and 36 on one morning |
| The test's marks | honest | Runa read all 37 plans, and they were right |
| The plan left in the folder, on nobody's list | the cause | letter 17 had been sent just before, and a file of 900 tokens was waiting |

Runa and you compare all 100 plans with their letters. 38 were wrong. Runa had caught eight, so 30 wrong boxes were built and sent. Nine of them are back.

**What you still do not know.** You do not know whether birds have moved into any of the other 21. You do not know why the light harness reads letters less well when it is alone. The missing list of measurements is a good guess, and nobody has tested it. And perhaps any second look would help, because the old harness gained in second place too.

</details>

Before you believe a comparison, ask what the second one could see of the first. A new folder, a true mark and a small $p$ do not answer that. And when a new part comes in, leave the old check where it is until the part has shown in real work what it can do.

In the first week the pair writes 60 plans, and Runa finds five wrong ones before the saw starts. The customer with the owl gets a new box. The old one hangs on the wall of the workshop, with its small door. In April a pair of blue tits moves in. It is the largest flat in the village.

## What to read next

- [Post 22 - Evaluating harnesses: Terminal-Bench, SWE-bench, harness A/B](hrn-022), if seven to none convinced you. It shows what a paired comparison can tell you, and what it needs.
- [Post 21 - Observability and trace-driven repair: seeing what the harness did](hrn-021), if you would have liked to read the texts in the trace. It weighs what they explain against what they give away.
- [Post 23 - The economics of a harness and Harness-as-a-Service](hrn-023), if you chose the shortest run. It counts the person who checks the work.
