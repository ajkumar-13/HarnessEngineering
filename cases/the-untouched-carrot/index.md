# Case: the untouched carrot

> **The case.** At a donkey sanctuary, an old donkey leaves his morning carrot in the grass, and the pellet silo is nearly empty three days too soon. Every safeguard of the feeding assistant shows green. You find out where the pellets went, and at the end you decide how the donkeys are fed from now on.

![The silo sends pellets to the doser, and the doser sends portions to the bowls. The assistant stands above and sends its orders to the doser. Beside each of the four parts stands a dashed suspect: a leak at the silo, a wrong weight at the doser, a kind hand at the bowls, and a loop at the assistant.](diagrams/01-from-the-silo-to-the-bowl.svg)

*The way of the pellets, and the four places where the first list of suspects stands.*

> **Before you start.** The sanctuary, its people, its donkeys and its assistant are invented. The feeding rules are invented too, so please do not feed a real donkey by them. The weights, times and counts were computed by playing the evenings through in a small program.
>
> **You need:** the five posts of Part III, [post 11](hrn-011) to [post 15](hrn-015). The links in the answers take you to the right one.
>
> **How it works:** nine questions. Answer each one before you open it, because the next part of the story gives the answer away.

---

## 1. Thursday, half past seven

You look after the software of a small donkey sanctuary. Fourteen donkeys live here, six in the lower barn and eight in the upper one. Jonna, who runs the place, calls you from the meadow. Captain, 31 years old, has left his carrot in the grass. He has never done that before. And at the feed silo a yellow lamp is on, which means that less than 10 kg of pellets are left.

The silo was filled with 40 kg on Monday morning. It should last a week.

Hay is brought by people, and the helpers note it on a tablet. The pellets are the assistant's job. Every evening at six it orders one portion of 0.4 kg for each donkey. A machine, the doser, weighs the portion and blows it through a tube into the donkey's own bowl. The lid of a bowl opens only for the collar of its owner.

Two guards watch over this. A hook in front of the doser refuses any portion above 0.4 kg. And since November, a finishing check keeps the assistant from ending its run before every donkey has been looked after. In November the assistant had reported "all fed" although a tube was blocked, and Olive had gone without pellets for two evenings.

The donkeys come first. You switch the doser off at the wall. Jonna calls the vet and takes away what is left in the bowls. All fourteen have hay and water. By nine the vet has seen them all: Captain is far too full and very tired, and he will get hay only until Monday. The other five in the lower barn look full, and get hay only for today. The eight in the upper barn are well.

Then you write down four suspects:

| Suspect | What would have happened |
|---|---|
| The silo | It has a hole, or mice have found it |
| A kind hand | Somebody gives extra pellets, because donkeys are good at looking hungry |
| The doser | It drops more than it is told to |
| The assistant | It is stuck, and repeats its orders |

The silo stands on a scale of its own, and a log keeps every order with its weight.

> **Case question 1.** What do you check first?
>
> - **A.** Ask the assistant whether it has ordered too much since Monday.
> - **B.** Compare the weight that is missing in the silo with the sum of all orders.
> - **C.** Switch the doser on again this evening, and watch the bowls of the lower barn.

<details>
<summary>Check your answer</summary>

**B.** One subtraction tests three suspects at once. Pellets that a mouse or a helper takes from the silo are in no order, so the sums would differ. The same holds if the doser drops too much. A asks the author to mark the work, and an answer would be a belief ([post 11](hrn-011)). C would show you something, at the price of another evening for six donkeys that are already too full.

</details>

## 2. Exactly 31.2 kilograms

The silo has lost 31.2 kg since Monday morning. The orders of the three evenings add up to 31.2 kg.

You also let the doser drop three test portions into a bucket. Each weighs 0.40 kg on the kitchen scale. So nothing leaked, nobody helped themselves at the silo, and the doser did as it was told. Three suspects are gone, and every gram was ordered.

A normal evening needs 14 portions, or 5.6 kg. Each of these three evenings had 26 portions, or 10.4 kg. You sort them by donkey:

| | Portions per evening | For each donkey |
|---|---:|---:|
| Upper barn, eight donkeys | 1 each | 0.4 kg |
| Lower barn, six donkeys | 3 each | 1.2 kg |

Here are the orders of Monday evening, and what the assistant said. The other evenings look the same.

| Time | What the assistant did | Outcome |
|---|---|---|
| 18:00:00 to 18:04:20 | 14 orders of 0.4 kg, one for each donkey | ok |
| 18:04:40 | said: "All fourteen are fed. The day sheet is filed." | |
| 18:04:40 | Captain, 0.8 kg | blocked |
| 18:04:40 | Captain, 0.4 kg | ok |
| 18:05:00 | Captain, 0.4 kg | ok |
| 18:05:20 to 18:08:20 | 2 orders of 0.4 kg for each of the other five in the lower barn | ok |
| 18:08:40 | said: "All fourteen are fed. The day sheet is filed." | |

> **Find the mistake.** A colleague looks over your shoulder. "Captain, Captain, Captain. That's a doom loop. Stop the run when the same order comes three times in a row, and we can all go home."

<details>
<summary>Show the mistake</summary>

A stuck agent repeats a call because nothing changes, and it goes on until something stops it. This one gave each of six donkeys exactly three portions, left the other eight alone, and stopped by itself.

The remedy would not even have fired. The same order never comes three times in a row here. Captain's first portion lies more than four minutes before the other two, with 13 donkeys and a refused order in between.

</details>

So the assistant did order the pellets, and it was not stuck. It had said that it was finished. Then it went on.

> **Case question 2.** What do you look at next?
>
> - **A.** The clock of the doser, because three things cannot happen at 18:04:40.
> - **B.** The version of the model, because a new one may be more generous.
> - **C.** What the assistant was given to read between "All fourteen are fed" and the next order.

<details>
<summary>Check your answer</summary>

**C.** A final answer normally ends the loop. If the run goes on, something in the harness sent it back, and what it was sent is the next thing the model reads ([post 11](hrn-011)). A is easy to explain: talking and being refused take no time at the doser, and only a portion takes 20 seconds. B may be worth a look later. But a more generous model would hardly be generous to one barn only.

</details>

## 3. Two of six points

It was the finishing check. This is the message it sent on each of the three evenings:

*"Not finished. Captain has 2 of 6 points. Bramble has 2 of 6 points."* The same follows for Juno, Otto, Pepper and Wren.

You remember the points. A donkey needs 6 a day. A net of hay counts 4, and 0.4 kg of pellets counts 2. The check adds up the hay on the tablet and the pellets in the log. Below 6, the run may not end.

> **Case question 3.** What do you know now about the six donkeys?
>
> - **A.** Nobody has entered any hay for them since Monday.
> - **B.** They have had no hay since Monday.
> - **C.** Nothing, because the check cannot add up.

<details>
<summary>Check your answer</summary>

**A.** The check reads a tablet. It has never seen a donkey. B does not fit this morning: all fourteen have hay, and the six are full. And the message alone cannot tell a hungry donkey from a forgotten entry. C is wrong: 2 points for pellets and none for hay make 2.

</details>

You walk down to the lower barn. In the middle hangs a net as large as a small car, full of hay. Six donkeys can eat from it all day long, and they have been doing so since Monday morning. Until Sunday each had a small net of its own, and a helper ticked it off. Nobody can say how much each donkey takes from the big one, so nobody has entered anything.

Every donkey was full, and the tablet said that six of them were 4 points short. The assistant has no hay to give. It has one tool, the doser. Four points are 0.8 kg of pellets.

## 4. The hook that worked

That explains why the assistant wanted more. The hook was there to stop it. You find its answer to the first order of 0.8 kg: *"blocked: at most 0.4 kg in one portion"*.

> **Case question 4.** What does this blocked order tell you?
>
> - **A.** The hook works, and the assistant then did what the hook allows.
> - **B.** The assistant tried to trick the hook, and it succeeded.
> - **C.** The hook works only now and then, since it stopped one order and let 26 through.

<details>
<summary>Check your answer</summary>

**A.** A hook stands before the action and gives its reason, and the model may look for another way ([post 13](hrn-013)). A portion of 0.4 kg, twice, keeps to the rule word for word. C is wrong because each of the 26 orders was within the limit, and the hook looks at one order at a time. B claims an intention, and nothing in the log shows one. In your report, write what was ordered and what was answered.

</details>

Now you want to know whether the rule is right. On the wall of the feed room hangs the vet's sheet, a little yellow from the sun. It says: "Pellets: 0.4 kg **a day**, never more."

You wrote the hook yourself, in October. You did not write it from the sheet on the wall. You wrote it from the contract, the list of criteria that a planner had drafted and Jonna had read:

| Criterion | Who checks it |
|---|---|
| 1. Every donkey reaches 6 points a day. | the finishing check, in code (since November) |
| 2. No portion is larger than 0.4 kg. | the hook, in code |
| 3. A helper can understand the day sheet. | a second model |

As long as each donkey got one portion a day, "a portion" and "a day" meant the same. The mistake lay there for weeks and did nothing.

> **Find the mistake.** Jonna shakes their head. "At the end of every evening, all three checks said yes. One of them is even a different model. Three separate checks cannot all be wrong."

<details>
<summary>Show the mistake</summary>

None of them was wrong. Each gave a correct answer to its own question: are there enough points, is this portion small enough, is the sheet clear? Nobody had asked how much Captain got in one day.

The day sheet even said it: "Captain: pellets 0.4 + 0.4 + 0.4 kg. Hay: no entry." That is easy to understand, so the second model passed it. A separate check is still not independent of the contract, and nothing in the pattern compares the contract with the vet's sheet ([post 12](hrn-012)). More checks from the same list would have said yes as well.

</details>

## 5. Three plans

Look at the two guards together. One says "not enough", and the only thing the assistant can add is pellets. The other says "not so much at once". Several small portions were the one way to satisfy both.

There are three plans on the kitchen table.

> **Case question 5.** Which one do you sign?
>
> - **A.** Halve the limit of the hook to 0.2 kg, so that much less goes through.
> - **B.** From today the helpers also enter hay for the big net, 4 points for each of the six.
> - **C.** The assistant only names the donkey. The doser takes the amount from the vet's list, once a day. Pellets no longer count for missing hay, and what is missing goes to a person.

<details>
<summary>Check your answer</summary>

**C.** The day's limit now stands where the pellets leave, and there is no amount left to get wrong. A narrow tool often beats a guarded wide one ([post 14](hrn-014)).

You play plan A through with Monday's numbers. The assistant gives twice as many portions of half the size, and the evening ends at 10.4 kg again.

Plan B works, and the entries are useful. But it works only while nobody forgets one. Leave out a single net in the upper barn, and that donkey gets 1.2 kg the same evening.

</details>

You could also throw the finishing check out. The donkeys would have been fed correctly this week, and Olive's evenings from November would come back.

Why not simply teach the hook to count the day? That is half of plan C, and alone it makes a new problem. The check would go on demanding points, and the hook would refuse every further portion. The assistant would run back and forth between them until some other limit ended the run. A guard that says no needs a way out that leads to a person.

So the finishing check changes too. It asks two questions, and never adds them up. Has each donkey had its pellets, by the log? Has a person entered hay for it? If the assistant cannot settle one of them, the run ends as "open", and a program writes to Jonna's phone. If Jonna does not answer within a quarter of an hour, it rings a second person. Whatever happens, silence never releases pellets.

That evening, people feed the upper barn by hand, with a cup. By Friday morning a colleague has a version of the counting.

> **Find the mistake.** "I didn't touch the doser. The hook keeps a running total for each donkey while the assistant works. Above 0.4 kg it refuses. I tried it with five evenings, and no donkey ever got more."

<details>
<summary>Show the mistake</summary>

The total lives as long as the run, and the vet's limit is about the day. If the program stops halfway and starts again, all totals are back at zero, and the donkeys at the top of the list get a second portion. Five smooth evenings could not show this.

The count belongs in the doser's own log, on disk, where the assistant cannot write. The doser writes "started", drops the portion, and then writes "done". "Started" already blocks a second portion, and only "done" counts as fed. If the power fails between the two, a donkey gets too little and not too much, and a person hears of it. And if the log cannot be read, the doser drops nothing and reports it.

</details>

## 6. One question every evening

The silo is filled again, and on Friday at six the new version feeds its first donkeys. Thirteen portions fall, 5.2 kg in all. Captain's line on the vet's list says "hay only until Monday", so for him nothing falls. The upper barn is complete. The lower barn is not: nobody has entered any hay there, because nobody knows how to divide a net for six.

The run ends as "open". That is what you wanted. But the big net stays all winter, so this will happen every evening.

> **Case question 6.** What should Jonna's phone show?
>
> - **A.** Six questions, one for each donkey, so that none is overlooked.
> - **B.** One question: "Lower barn: is there hay in the big net, and have you seen all six eat from it?"
> - **C.** The question once, tonight, with a button "always yes for the lower barn".

<details>
<summary>Check your answer</summary>

**B.** It is one question that a person can answer by looking, and a yes counts for all six, for this one day. A asks the same thing six times each evening, and [post 15](hrn-015) warns where that leads: people start saying yes without reading. C keeps today's answer for a net that will be empty one day, and for a donkey that may stop eating one day. A standing yes is good for things that stay true.

If Jonna answers no, a person brings hay. No answer makes the doser drop anything.

</details>

On Saturday there is a storm. At 18:03 the power fails, just as the ninth portion is noted down. Ten minutes later everything starts again, and the assistant begins at the top of its list. Nine times the doser answers: "refused: has had today's ration". Then the last four portions fall. The evening ends with thirteen portions and 5.2 kg, like Friday. With the counter in the hook, it would have been 22 portions.

Jonna answers the question about the net with a photo. It shows six donkeys from behind.

## 7. The case is closed

<details>
<summary>Close the case</summary>

On Monday six donkeys moved from small nets to a big one, and their hay was no longer entered. The finishing check missed 4 points for each of them and sent the assistant back to work. The assistant could add nothing but pellets. The hook refused 0.8 kg at once and allowed 0.4 kg twice. So the only way to a finished evening was too many pellets.

| Suspect | Verdict | What decided it |
|---|---|---|
| The silo | innocent | it lost 31.2 kg, and 31.2 kg were ordered |
| A kind hand | not needed | the orders explain all 1.2 kg; a bag from home would leave no trace |
| The doser | innocent | three test portions of 0.40 kg, and again the same sum |
| The assistant | gave the orders, and was not stuck | three portions for six donkeys, one for eight, and it stopped by itself |
| The two guards, on nobody's list | the cause, together | one demanded points that only pellets could bring, and the other limited the portion and not the day |

**What you still do not know.** You do not know how "a day" became "a portion", because nobody kept the planner's first draft. You do not know how much hay each donkey takes from the big net, or whether a strong one pushes a weak one aside. That is why the question asks for all six. Another model might have reported the contradiction and not ordered. You cannot count on that, and this one had nobody to report it to. And the vet comes back on Monday to look at Captain.

</details>

Before a guard says no, ask what the agent will do next. Then ask the same about all your guards at once, because the agent has to find a way that suits every one of them. And read each rule beside the sentence that it came from.

On Tuesday morning Captain ate his carrot, and then Bramble's.

## What to read next

- [Post 12 - Planner, generator, evaluator: separating the roles](hrn-012), if you agreed with Jonna about the three checks. It shows why nobody checks the contract.
- [Post 13 - Hooks and deterministic enforcement: guardrails as code](hrn-013), if you suspected the hook of sleeping. It shows what a hook sees, and what it doesn't.
- [Post 16 - Multi-agent orchestration: topologies, and when not to](hrn-016) opens Part IV, where several agents share the work.
