# Case: the salt in pan seven

> **The case.** On Friday evening, a white crust of salt lies in pan 7 of a small saltworks by the sea. On Saturday morning the salt is gone, and ten centimetres of brine stand in the pan. An agent looks after the gates, and its log says that all went well. You find out what happened between 19:42 and sunrise, and at the end you decide how a gate is closed from now on.

![A cross-section. At the left stands the channel, filled high with strong brine. Then comes the gate with its motor, and then the flat pan 7, with a thin layer of brine over a crust of salt and a gauge in it. The agent in the office sends orders to the gate and gets readings from the gauge. Below are four dashed cards with the suspects: a passer-by, the motor, the model and the gauge.](diagrams/01-the-pan-and-its-gate.svg)

*Pan 7 on Friday evening, and four suspects. The drawing is not to scale.*

> **Before you start.** The saltworks, its people and its logs are invented, and so are the results of the tests. The turns, tokens, times and depths of the agent's evenings come from a small program that plays them. A run's first request has 5,000 tokens here, and each turn adds 300.
>
> **You need:** the five posts of Part I, [post 01](hrn-001) to [post 05](hrn-005). The links in the answers take you to the right one.
>
> **How it works:** seven questions. Answer each one before you open it, because the next part of the story gives the answer away.

---

## 1. Saturday, half past six

Strong brine stands in twelve flat pans of clay. The water evaporates, and the salt stays behind as a white crust. Every second or third evening a pan gets a little fresh brine from the channel, so that it does not dry out. Eight millimetres are enough. More than ten in one evening, and the brine begins to eat the salt again.

You look after the software here. Since 1 May, an agent has done the evening work. It reads the gauges, opens the gate of a pan that needs brine, watches the gauge, and closes the gate.

On Friday, only pan 7 needed brine. At half past six this morning, the salt worker finds its gate wide open. The brine in the pan stands as high as the brine in the channel, and 90 kilograms of salt have dissolved.

Nobody has seen it earlier. At about half past nine, the salt worker usually walks round the pans with a lamp. On Friday the walk was cancelled, because the whole village was at the midsummer feast.

One thing cannot wait. On a hump of mud in pan 7, a pair of stilts has a nest with four eggs, and the brine is a finger below it. The salt worker turns the crank and closes the gate at 06:35. Then they pump the pan down, slowly, back into the channel. The salt is not lost, but the sun will need weeks to bring it out again. Nobody steps on the soaked dyke until it is dry. From now on the agent may not move any gate. People do that by hand, and all twelve gates are checked at once.

Then you write down the suspects:

| Suspect | What would have happened |
|---|---|
| A passer-by | Somebody on the way to the feast turned the crank |
| The motor | The gate got a new one on Wednesday, and it did not close |
| The model | The agent has run on a new model since Thursday, and it made a mistake |
| The gauge | It showed a wrong depth. That has happened before: on 23 May, weed was stuck on the gauge of pan 2 |

## 2. What the gate wrote down

The gate keeps a record of its own. It notes every order, every turn of the crank and every fault, whether the motor obeys or not. From Friday evening to Saturday morning it has two lines:

| Time | Entry for gate 7 |
|---|---|
| 19:42 | Order from the agent: open. Done |
| 06:35 | Crank: closed by hand |

The gauge wrote as well, all night: 12 millimetres at 19:42, then 20 at 19:58, 68 at ten o'clock, 95 at midnight and 102 at three. After that nothing changed. You hold a ruler into the pan before it is pumped down, and it says 102 too.

> **Case question 1.** What do you conclude?
>
> - **A.** The motor jammed when it had to close, so the gate stayed open.
> - **B.** No order to close reached the gate, so the motor had nothing to do.
> - **C.** The gauge was stuck at first, so the agent waited too long.

<details>
<summary>Check your answer</summary>

**B.** A jam would have left two entries, an order and a fault. Here the order itself is missing. The gauge had 20 millimetres at 19:58, exactly as planned, so it is innocent, and so is a passer-by: the crank did not move until 06:35. To be sure, you send the motor an order, and the gate closes in four seconds.

</details>

Three suspects are gone. The model is left, and the owner of the saltworks is not surprised.

## 3. "I will read the gauge again at 19:58"

The harness has kept the whole run. It began at 19:40.

| Turn | What the model asked for or said | What came back |
|---:|---|---|
| 1 | Read all gauges | Pan 7 has 12 mm and needs 8 more. The others need nothing |
| 2 | Read the forecast | Dry, light wind |
| 3 | Open gate 7 | Open |
| 4 | "Gate 7 is open. The pan needs about 16 minutes. I will read the gauge again at 19:58 and close the gate then." | |

The fourth response contains no order. Its `stop_reason` is `end_turn`. It is 19:42.

> **Case question 2.** What did the model do at 19:58?
>
> - **A.** It ordered the gate to close, and the order got lost on the way.
> - **B.** It forgot its promise, because the history had become too long.
> - **C.** Nothing, because nobody called it.

<details>
<summary>Check your answer</summary>

**C.** A model works only while it answers a call ([post 03](hrn-003)). It has no clock and cannot come back by itself. The response had a terminal stop reason and no tool call, so the loop took exit (1), the final answer, and the run was over at 19:42. A does not fit the run: turn 4 contains no order that could get lost. B needs a model that is asked and has lost something. Here there was no later request at all.

</details>

The office's run sheet has one line for the evening: "19 June, `completed`, 4 turns."

> **Find the mistake.** A colleague has read [post 05](hrn-005): "Victory declaration. The model said that it was done, and it wasn't."

<details>
<summary>Show the mistake</summary>

Read turn 4 again. The model said that it was *not* done. It named what was missing, and even the time. The word `completed` comes from the loop, which writes it whenever a run leaves by exit (1).

Post 05 warns that its list of six does not cover everything.

</details>

## 4. Three changes in one week

The agent has done this work for seven weeks. Why did it stop waiting on Friday? You open the history of the settings:

| Day | Change |
|---|---|
| Wednesday | A new motor at gate 7 |
| Thursday | A new model, from the same provider |
| Friday, noon | A new sentence in the system prompt: "Do not read the gauge again and again while a pan is filling. It wastes tokens." |

Your colleague wrote the sentence, and had a reason. On Thursday the agent filled four pans, one after the other. A reading takes two minutes, because the gauge waits for the ripples to settle. So 32 of the 43 turns did nothing but read a gauge, and each of them sent the whole history again. That made 485,900 input tokens for four pans. Nobody tested the new line, because it was only a sentence.

The owner has another idea. "The new model tells fairy tales. Go back to the old one."

You have a practice stand, where a program plays the gates and the gauges. There you play Friday evening 80 times, with both models, with the sentence and without it. You count how often the run ends while the gate is open:

| | Without the sentence | With the sentence |
|---|---:|---:|
| Old model | 0 of 20 | 18 of 20 |
| New model | 0 of 20 | 11 of 20 |

> **Case question 3.** What may you write in the report?
>
> - **A.** The sentence brought it about, and the old model would not have protected us.
> - **B.** The new model brought it about, because it left the gate open 11 times.
> - **C.** The sentence brought it about, and without it no gate will stay open.

<details>
<summary>Check your answer</summary>

**A.** Follow a row, and only the sentence changes: from 0 to 18, and from 0 to 11. Follow a column, and only the model changes. The new one even did better with the sentence. This is the comparison of [post 04](hrn-004), one thing at a time. B looks at one cell and forgets the one above it.

C is tempting. But you have tested one kind of evening, with one pan and a clean gauge.

</details>

Both models took the sentence seriously, and they had no tool for waiting. So they often did what a polite person does, and promised to come back.

## 5. Fifty evenings

You take the sentence out. Your colleague would like to finish here. You would like to know whether Friday was the first time. For each of the 50 evenings since 1 May, you have the run sheet, the full run and the records of the gates.

> **Case question 4.** What do you search for?
>
> - **A.** Runs that did not end as `completed`
> - **B.** Gates that were opened by an order and not closed by one
> - **C.** Runs whose last message promises to do something later

<details>
<summary>Check your answer</summary>

**B.** It asks for the damage itself and does not care how it came about. And the record comes from outside the agent, as a check should ([post 05](hrn-005)). A would miss Friday, which says `completed`. C would find Friday. But a run that is cut off writes no farewell.

</details>

The search finds three evenings:

| Evening | How the run ended | Gate left open | Closed by hand | Brine that came in |
|---|---|---|---|---:|
| 23 May | `no_progress`, turn 36 | pan 2, opened 20:30 | 21:30 | almost 30 mm |
| 10 June | `max_iters`, turn 60 | pan 12, opened 21:12 | 21:35 | 11 mm |
| 19 June | `completed`, turn 4 | pan 7, opened 19:42 | 06:35 | 90 mm |

You know the first date. On 23 May there was weed on the gauge of pan 2. Three readings in a row were the same, so the loop stopped the run. That is what exit (4) is for. The salt worker found the gate open, closed it, cleaned the gauge, and wrote "gauge" into the notebook.

10 June was hot, and six pans needed 9 millimetres each. That takes 69 turns, and the cap is 60. The salt worker closed gate 12 on the walk, thought that the agent was a little late, and told nobody.

So three different exits have left a gate open. Twice, a person with a lamp came by. On Friday that person was dancing. And on the first two evenings the model promised nothing and forgot nothing. It got no further turn.

## 6. Who closes the gate?

It is noon. Three plans lie on the table, for the rest of the summer.

> **Case question 5.** Which one do you sign?
>
> - **A.** Leave the sentence out, and raise the cap from 60 to 120 turns.
> - **B.** Add a check to exit (1): a run may not end as `completed` while a gate is open. The loop then sends the model back to work.
> - **C.** Give the agent one order in place of two: "fill pan 7 by 8 mm". The gate then closes by itself, at the right depth, or once it has been open for 20 minutes that evening.

<details>
<summary>Check your answer</summary>

**C.** Try each plan on the three evenings. A repairs 19 June and 10 June. On 23 May the run would still stop at turn 36, with gate 2 open. B repairs 19 June only. On the other two evenings the run did not leave by exit (1), so nobody would ask the check.

A and B make it rarer that a run ends between two orders. With C there is no "between". The rule holds whatever the model does, as [post 02](hrn-002) asks of the governing side, and also when the run has ended. In 20 minutes, at most 10 millimetres come in, even with weed on the gauge.

</details>

The small controller in each motor can do this. It adds up the minutes of the whole evening, so a second order does not start them again. If the 20 minutes run out before the right depth is reached, the gate stays shut until somebody has looked at the gauge. If the power fails, a spring closes it. And the old orders "open" and "close" disappear from the agent's tools, or it could go on using them.

> **Find the mistake.** Your colleague has a cheaper idea. "We leave the gates alone. Whatever exit a run takes, the last line of the loop closes every gate that is still open. That covers all three evenings."

<details>
<summary>Show the mistake</summary>

It does cover them. But the last line runs only if the loop gets that far. If the office computer restarts at 19:50 to install an update, there is no exit and no last line. And if a tool never answers, the loop waits for ever, because the exits are checked between tool calls ([post 03](hrn-003)). The gate would stand open, as on Friday. A limit at the gate still works when the whole office is dark.

</details>

In the afternoon you play the three evenings on the practice stand, with the new gate. On 23 May, pan 2 gets 10 millimetres in place of almost 30, and the gate reports a fault. On 10 June all six pans get their brine, and the agent needs 9 turns in place of 60. Then you pull the plug of the practice computer in the middle of a filling. The gate closes on time.

Your colleague is happy too. Thursday's four pans now need 7 turns and 41,300 input tokens, less than a tenth of the old number. The mechanic needs until Tuesday for all twelve gates. Until then, people move them by hand.

## 7. The case is closed

<details>
<summary>Close the case</summary>

On Friday at noon the agent was told not to read the gauge again and again. In the evening it opened gate 7, promised to come back, and ended its turn. The loop took that for a final answer, as it should, and stopped. Nobody called the model again, so nobody closed the gate. The same gap had opened twice before, behind two other exits, and the walk with the lamp had covered it up.

| Suspect | Verdict | What decided it |
|---|---|---|
| A passer-by | innocent | the crank did not move before 06:35 |
| The motor | innocent | it never got an order to close, and it obeys one in four seconds |
| The model | it broke off, and going back would not help | 11 of 20 with the sentence, and 18 of 20 with the old model |
| The gauge | innocent on Friday | 102 millimetres on the gauge and on the ruler |
| The sentence, on nobody's list | what set it off on Friday | 0 of 40 without it, 29 of 40 with it |
| Two orders with a run between them | the cause behind all three evenings | three exits, and each time an open gate |

The agent had one more pair of orders, to start and to stop the pump. The pump gets a time limit too, and until it has one, people switch it. The walk with the lamp stays. The salt worker takes along a list of all gates that are still open and all fillings that failed. It comes from the gates' own records. When there is a feast, somebody else walks.

**What you still do not know.** You do not know why the model promised to come back in some runs and went on reading in others. The practice stand played one evening many times, and it is not the sea. A gate can also be blocked by a piece of wood, and then no rule closes it. The gate would report that, and somebody has to come. And you do not know whether the four eggs have suffered. The stilt has been sitting on them again since nine o'clock, and nobody goes near.

</details>

When an agent opens, starts, borrows or switches something on, ask who undoes it if the run ends right there. An exit stops the loop. It does not stop the water.

## What to read next

- [Post 03 - The agent loop: ReAct, control loops, and stopping](hrn-003), if you expected the model to do something at 19:58. Its Section 5 shows what the model has between two calls, and Section 7 what each exit leaves open.
- [Post 05 - Agent failure modes: victory declaration, context anxiety, doom loops](hrn-005), if you agreed with the colleague in Section 3. Its Section 7 is about pairs that look alike.
- [Post 06 - Tools as the agent's hands: bash, code, and schemas](hrn-006) opens Part II, and asks what a good tool looks like.
