# Case: the onions at Crow Hut

> **The case.** Two mules arrive at a mountain hut with firewood and eighty kilos of onions. The warden had cancelled them the evening before and asked for blankets instead. In the yard, the job is marked as done. You find out where the blankets got lost, and you decide how load sheets are written from now on.

![A mountain with a yard at its foot and nine huts on its slopes, joined to the yard by paths. Beside each hut stands the number of mules planned for Wednesday: Marmot 1, Bell 1, Larch 2, Sorrel 2, Fog 1, Crow 2, Tarn 3, Kettle 3, Ridge 3. A footbridge lies on the path to Kettle Hut.](diagrams/01-nine-huts.svg)

*Wednesday's plan. No road leads to any of these huts, so everything travels on a mule.*

> **Before you start.** The yard, its huts and all numbers are invented. The times in the tables, and the thousand evenings in Section 6, come from a small simulation of this yard. No model took part in it.
>
> **You need:** the five posts of Part IV, [post 16](hrn-016) to [post 20](hrn-020). The links in the answers take you to the right one.
>
> **How it works:** nine questions. Answer each one before you open it, because the next part of the story gives the answer away.

---

## 1. Wednesday, half past ten

You look after the software of a mule yard. Its 24 mules carry food, gas and firewood up to nine huts, and 18 of them are out today. The wardens send their orders by message, and they may change them until eight in the evening. During the evening, two agents write the load sheets for the next day:

1. Each order is a task on a shared board. An agent claims a task, reads the order and divides the goods among the mules. That takes about twenty minutes.
2. A program, the gate, checks the weights. No mule carries more than 90 kilos. Then it puts the sheet into the sheet book.
3. At five in the morning the book is printed, and the packers load what the paper says.

Now the warden of Crow Hut is on the radio. A school class of 24 is on its way up, and the hut is short of blankets. "I wrote to you yesterday: no onions, please, but blankets and bread. I have two mules here, and I can smell them from the kitchen."

You don't start with the computer. If one order went wrong, others may have too, and most of the mules are still climbing. So you call all nine wardens and ask each what they asked for last. Six are content. Sorrel Hut is getting firewood that it had cancelled. And the warden of Kettle Hut had sent a warning: the footbridge is loose, no more than 50 kilos on a mule. Three mules are on their way there with 80 kilos each.

You reach their driver ten minutes before the bridge. The mules are unloaded, and they will cross twice, with 40 kilos each time. Two rested mules leave the yard at noon with blankets and bread, and will be at Crow Hut before the class goes to bed. Until the case is solved, no mule leaves before somebody has read its sheet aloud to the warden.

Then you write down four suspects:

| Suspect | What would have happened |
|---|---|
| The packers | They loaded something other than the sheet said |
| The messages | The changes came too late, or never arrived |
| A second agent | Two agents worked on one task and got in each other's way, as once in June |
| The new kit | Since 1 July the agents run on another agent SDK, and it does something differently |

## 2. Six changes

The first two suspects do not last long. The three printed sheets say onions, firewood and 80 kilos, so the packers did as they were told. And the order book, where every message is filed, has all three changes, on Tuesday, before eight.

Six wardens changed their orders on Tuesday evening. You put the times side by side:

| Hut | The change arrived | An agent began the hut's sheet | The sheet was in the book | What went up |
|---|---:|---:|---:|---|
| Crow | 18:07 | 18:00 | 18:19 | the old order |
| Larch | 18:12 | 18:35 | 18:57 | the changed order |
| Bell | 18:16 | 18:19 | 18:41 | the changed order |
| Fog | 18:31 | 19:02 | 19:20 | the changed order |
| Kettle | 19:06 | 18:18 | 18:35 | the old order |
| Sorrel | 19:38 | 18:41 | 19:02 | the old order |

> **Case question 1.** Which rule fits all six rows?
>
> - **A.** A change is lost if it comes late in the evening.
> - **B.** A change is lost if an agent has already begun the hut's sheet.
> - **C.** A change is lost if the hut's sheet is already in the book.

<details>
<summary>Check your answer</summary>

**B.** Crow Hut decides it. Its change was the earliest of all, so A falls. It came twelve minutes before the sheet was in the book, so C falls too. But an agent had begun at 18:00, and an agent reads the order once, at the start. The other three changes were already in the order when somebody opened it.

</details>

That explains the first sheet, and it is no mistake. For whatever comes later, the yard has a second way: every change also puts a new task on the board, such as "Kettle Hut, change". You look for the six change tasks. All six are there, in the folder `done`.

## 3. The first of July

By now the owner of the yard has joined you, with a sheet of numbers and a firm opinion.

> **Find the mistake.** "I have compared the order book with the old sheets. From 12 to 30 June, on the old kit, 23 changes came after six o'clock, and not one was lost. From 1 to 13 July, on the new kit, there were 19, and we lost eight. That can't be chance. So it is the new kit."

<details>
<summary>Show the mistake</summary>

The owner is right that it is hardly chance. But the numbers compare June with July, and not one kit with another. The conclusion holds only if nothing else changed on 1 July. A comparison of two harnesses keeps everything else fixed ([post 20](hrn-020)), and nobody has checked that here.

</details>

You ask what else was new in July. "Nothing," says the owner. "Well, we start the agents at six now. In June they started at eight. The drivers want to know before dark how many mules to fetch from the pasture."

And the eight lost changes? You ring the huts again. Most had been small, two loaves more or a crate of apples less. The wardens thought that they had written too late, and one has started to bake.

The tools, the gate and the board are the yard's own programs, and they work with either kit. So you can replay Tuesday evening on copies, with the same messages at the same times.

> **Case question 2.** Which replays tell the two explanations apart?
>
> - **A.** The old kit with a start at six, and the new kit with a start at eight
> - **B.** The old kit with a start at eight, and the new kit with a start at six
> - **C.** The new kit with a start at six, five times, to see whether it happens again

<details>
<summary>Check your answer</summary>

**A.** These are the two combinations that nobody has seen yet. If the kit is to blame, the changes get lost in the second replay. If the hour is to blame, they get lost in the first. B repeats June and July, where both things change together. C shows that the fault is reliable, and both explanations already say so.

</details>

You run each replay five times, side by side. On the old kit, with a start at six, the changes of Crow, Kettle and Sorrel are lost, all five times. On the new kit, with a start at eight, nothing is lost.

The kit is out. But the hour is no culprit either. It decides *how many* changes arrive after a sheet was begun. Those changes had a task of their own, and somebody marked it as done.

## 4. Two agents at Kettle Hut

One suspect is left. On 11 June, Bell Hut had the accident that you know from [post 17](hrn-017): an agent fell silent, a second one took the task over, and in the end both finished. Two sheets were printed, and two mules carried the same load up the same mountain.

Now you open Tuesday's log for Kettle Hut:

| Time | Agent | Entry |
|---:|---:|---|
| 18:18 | 1 | claims "Kettle Hut", attempt 1 |
| 18:35 | 1 | reports "Kettle Hut is in the book." Task done |
| 20:03 | 2 | claims "Kettle Hut, change", attempt 1 |
| 20:24 | 2 | reports "Kettle Hut is in the book." Task done |

> **Case question 3.** Is this the accident of June again?
>
> - **A.** Yes. A slow agent finished late, and its old sheet replaced the newer one.
> - **B.** It may be. Without the agents' reasoning, nobody can tell.
> - **C.** No. These are two different tasks, one after the other.

<details>
<summary>Check your answer</summary>

**C.** In June, one task ran twice. That is at-least-once execution ([post 17](hrn-017)), and you would see it here: the same task a second time, with attempt 2. Here each task has one attempt, and the first was finished long before the second began. A does not fit the times either. Agent 2 came last, so a late sheet that replaced an earlier one would have been the right one.

</details>

Every agent works in a folder of its own, and agent 2's folder is still there. In it lies a finished sheet for Kettle Hut: five mules with 48 kilos each. The arithmetic is right, the bridge is mentioned, and nobody in the yard has ever seen it.

> **Find the mistake.** The owner reads the last line of the log again. "It wrote the right sheet, and it says that the sheet is in the book. It isn't. So the agent lied, and we need a better model."

<details>
<summary>Show the mistake</summary>

Read the sentence slowly: "Kettle Hut is in the book." That is true. *A* sheet for Kettle Hut has been in the book since 18:35. The agent does not say that *its* sheet is there. An empty answer can pass for a result ([post 16](hrn-016)), and so can a true sentence about something else.

</details>

The gate keeps a log of its own, which nobody has opened since June:

*20:24, agent 2: refused. Kettle Hut, 15 July, is already in the book.*

After the accident with Bell Hut, the yard had done what a careful yard does. Since 12 June, the gate accepts only one sheet for each hut and day. And the agents' instructions got a new sentence: "If the gate says that a hut is already in the book, somebody else was faster. Then the task is finished."

But a changed order also brings a second sheet for the same hut and the same day, and the gate cannot tell the two apart. It threw away the right sheet because it came second. The agent did as it was told, and wrote "done".

On Tuesday the gate refused all six change sheets. For Larch, Bell and Fog that was harmless, because the first sheet already contained the change. In June it was *always* harmless: planning began when the last change was in. The guard waited nineteen evenings for its first mistake.

## 5. Tonight

It is four in the afternoon, and at six the agents start again. The forecast says storm, so the wardens will change their minds.

> **Case question 4.** What do you do for tonight?
>
> - **A.** Go back to the old kit, which lost nothing in June.
> - **B.** Start the agents at eight, as in June.
> - **C.** Switch off the rule of 12 June, so that no sheet is refused.

<details>
<summary>Check your answer</summary>

**B.** Orders close at eight, so every agent reads an order that no longer changes. A brings back the wrong half of June: from six o'clock on, the old kit lost the same three changes. With C, the book holds two sheets for each hut that sent a change, and the packers load both.

</details>

So tonight and on Thursday the agents start at eight. Tonight they finish at twenty to eleven. The drivers fetch the mules from the pasture with torches, and say what they think of it. It holds, but nobody wants it for the rest of the summer. The drivers need their number at dusk, and the wardens need their two hours.

## 6. What a sheet has to say

On Thursday three plans are on the table. In all of them the agents start at six again. The order book numbers what it receives. A hut's first order for a day is number 1, and each change adds one.

> **Case question 5.** Which plan do you sign?
>
> - **A.** The gate accepts every sheet, and the newest arrival replaces the one in the book.
> - **B.** The gate stays as it is, and the agents report every refusal to the office.
> - **C.** Each sheet carries the number of the order that it was written from, and the gate compares it with the order book.

<details>
<summary>Check your answer</summary>

**C.** With the number, the gate can tell three cases apart. Lower than the newest order: refused, out of date. Nothing is lost, because the change has a task of its own on the board. The same number as the sheet in the book: refused, a double. Otherwise the sheet is accepted, and it replaces the older one. The harness writes the number on the sheet when the agent reads the order, so no agent can mistype it.

A nearly works, which makes it dangerous. You play 1,000 invented evenings with two to six changes each, and let one task in twenty fall silent. With plan A, a slow agent puts an old order on top of a new one on 9 evenings. With plan C there is none. The arrival says when a sheet was *finished*, and not which order it knows.

B is safe if somebody sits there all evening. On Tuesday they would have had six reports, and three of them needed no action.

</details>

[Post 17](hrn-017) had a number with the same job, the fencing token. The owner has read the post, and sees a shortcut.

> **Find the mistake.** "We have a number already. The board counts the attempts of each task, 1, 2, 3. Let the gate compare those, and refuse the lower one."

<details>
<summary>Show the mistake</summary>

An attempt number counts how often *one task* was started. A change is a new task, and its count begins at 1 again. Suppose that an agent falls silent over the first order, and the second attempt puts the sheet into the book. Then the change arrives, on attempt 1. The gate sees 1 after 2 and refuses the newer order. In your thousand evenings, this rule leaves an old load in the book on 22.

The number has to count the thing that can go out of date. In the post, that was who holds the task. Here it is the order.

</details>

The sentence in the instructions goes as well. The gate now says *why* it refuses, "a double" or "out of date", and that answer goes into the log word for word.

## 7. Friday, ten in the evening

Friday is the first evening with the new gate. Seven changes come in, and by ten the board is quiet: no task is open, and none is claimed. Every sheet in the book was accepted by the gate, and the owner wants to go to bed.

> **Case question 6.** What do you want to see before the book is printed?
>
> - **A.** That each sheet has the number and the goods of the hut's newest order
> - **B.** That the board stays empty for another half hour, so that no agent is still at work
> - **C.** That each agent confirms once more that its huts are in the book

<details>
<summary>Check your answer</summary>

**A.** An empty board says that the agents have nothing left to do. The gate says that each sheet was right when it came in. Neither says that the book is right *now*. So a program compares the result with the order itself, as the driver of [post 18](hrn-018) runs its checks and does not ask the agent. C asks for the sentence that sent you round in circles on Wednesday. [Post 19](hrn-019) says it for loops: read outcomes, and not activity.

</details>

The program finds one line that does not agree. Marmot Hut: sheet number 1, newest order number 2. At nine minutes to eight, the warden had asked for a ladder, four metres long. No agent found a way to load it on a mule. After three attempts the board had put the task into quarantine, and there it was neither open nor claimed.

This one is for a person, so you ring the hut. A goat is on the roof, says the warden, and it is not even their goat. You promise that two people will carry the ladder up at first light, and take it off the order, which makes it number 3. Twenty minutes later there is a sheet with number 3, and the program finds nothing more. Now the book is ready for the printer.

## 8. The case is closed

<details>
<summary>Close the case</summary>

In June a slow agent caused a double load. The yard protected itself with a rule: one sheet for each hut and day. The rule could not tell a second copy from a second order. On 1 July the start moved from eight to six. From then on, any change that came after a sheet had been begun was planned correctly, refused at the gate and reported as done.

| Suspect | Verdict | What decided it |
|---|---|---|
| The packers | innocent | the printed sheets said onions, firewood and 80 kilos |
| The messages | innocent | all three were in the order book before eight |
| A second agent | innocent this time | two tasks, one after the other, each on its first attempt |
| The new kit | innocent of this | the old kit lost the same three changes with a start at six |
| The guard against doubles | the cause, together with the new hour | the gate's log: refused, already in the book |

A change that comes after the book is printed goes to the yard's telephone, and to a person. The sheets are no longer read aloud, except for Kettle Hut, until the bridge is repaired.

**What you still do not know.** You do not know whether the new kit writes better sheets than the old one, because the replays asked another question. And the new check compares sheets with orders. If a warden writes the wrong thing, it will travel up the mountain, correctly numbered.

</details>

When you add a guard against doing something twice, ask what counts as "the same". A refusal that is filed as a success is the quietest fault that a team of agents can have.

The class at Crow Hut slept warm on Wednesday, after a very large pot of onion soup.

## What to read next

- [Post 17 - Parallel agents on a shared repo: worktrees and task-claiming](hrn-017), if you took the log of Kettle Hut for the accident of June. Its Section 9 has both the task that runs twice and the number that sorts it out.
- [Post 20 - The SDK and framework landscape: Agent SDK, LangGraph, and peers](hrn-020), if you were ready to go back to the old kit. Section 7 shows how to compare two harnesses.
- [Post 21 - Observability and trace-driven repair: seeing what the harness did](hrn-021) opens Part V. It is about logs that somebody does read.
