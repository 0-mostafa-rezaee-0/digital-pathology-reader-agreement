# Lesson: is the algorithm one more reader?

This lesson stands alone. You need no pathology, no code and no pictures. Every term is explained
when it first appears. Numbers in brackets, like [3], point to the sources file. Results without a
bracket come from this project.

## 1. The problem

A company shows you software that scores tumor slides. "It agrees with the pathologist 93% of the
time," they say. Should you be impressed?

You cannot know yet. You need to ask three things. Which pathologist? How often do two pathologists
agree with each other? And what would the number have been for a program that knows nothing?

A **pathologist** is a doctor who studies tissue under a microscope or on a screen. Many tumor
scores are still made by eye. A person looks at a stained slide and says "2+" or "about 30%". The
score can decide who gets a drug. A **digital score** is the same kind of judgment made by software.

The usual way to test a measuring tool is to compare it with the truth. A new scale is tested with a
known weight. But a slide has no known weight inside it. The only thing to compare with is other
people, and people differ. So before anyone trusts a digital score, somebody has to run an
**agreement study**: several readers and the software score the same cases, and the disagreement is
measured in every direction.

If you have worked with perceptual ratings of voice, you know this problem well. Nobody can hold a
ruler to "breathiness". A 1993 review of 57 papers on rating voice quality found agreement between
listeners from very low to very high. The authors' own ratings of roughness varied far more in the
middle of the scale than at its ends [20]. Pathology has the same problem, with a treatment on one
side of the line.

## 2. Three real tables

This project uses three open sets of ratings from real readers.

**Table A: HER2 in stomach cancer.** HER2 is a protein on the surface of some tumor cells. A brown
stain makes it visible. A reader gives each tumor 0, 1+, 2+ or 3+. A score of 3+ can lead to a drug
that blocks HER2. A score of 2+ is called equivocal. It sends the tumor to a second test, which
counts copies of the HER2 gene. If there are extra copies, the same drug becomes an option [6]. In
this table, 15 pathologists scored the same 460 tumors [1, 2]. Nobody skipped a case. That is 6,900
judgments.

**Table B: immune cells in breast cancer.** Some tumors are full of **lymphocytes**, a kind of
immune cell. In early triple-negative breast cancer treated with chemotherapy, patients with more of
them live longer on average [7]. Readers estimate how much of the **stroma**, the supporting tissue
around the tumor cells, is covered by them, from 0% to 100%. The US Food and Drug Administration
(FDA) collected such estimates in a pilot study, to learn how to build a fair test for software [3].
Here we use five readers who covered most of 564 small regions, from 64 slides. Two are
pathologists, one is a trainee, and the profession of two is not recorded. We also use six experts
who scored 63 of the same regions, many of them chosen because earlier readers had disagreed about
them [4]. One person probably sits in both groups.

**Table C: immune cells in cat intestine, with a real algorithm.** These slides come from **cats, not
people**. Older cats can get a chronic bowel disease that is hard to tell from a slow lymphoma, a
cancer of lymphocytes. The number of lymphocytes helps to tell them apart. On each of 105 slides, one
small round region was picked at random, as long as the model's own map showed enough of both layers of
tissue in it. Eleven veterinary pathologists marked every lymphocyte they
saw in it, without seeing each other's marks or the computer's. A published model marked them too
[27, 28].

Tables A and B contain no algorithm. That turns out to be useful, as section 8 will show. Table C
comes in section 10.

## 3. First tool: percent agreement, and why it is not enough

The simplest measure is **percent agreement**. Take two readers. On what share of cases do they give
the same score?

In Table A, two readers give a tumor the same score 59% of the time. All fifteen agree on 14% of
tumors.

Percent agreement is honest and easy to explain. It has one weakness. When one answer is very
common, two people agree often without trying. Suppose that 95 of 100 slides are negative, and two
bored readers write "negative" on everything. They agree 100% of the time and have looked at
nothing.

## 4. Second tool: kappa, worked by hand

**Kappa** subtracts the agreement that chance would give:

kappa = (observed agreement - agreement expected by chance) / (1 - agreement expected by chance)

One means perfect agreement. Zero means no better than chance.

**First example.** Two readers score 100 cases as positive or negative [8].

- Both say positive: 40.
- Both say negative: 45.
- Only the first says positive: 9. Only the second says positive: 6.

Observed agreement is 40 + 45 = 85 of 100, so 0.85.

Now chance. The first reader says positive on 49 cases, the second on 46. If they answered without
looking, both would say positive on 0.49 x 0.46 = 0.225 of cases. Both would say negative on 0.51 x
0.54 = 0.275. Chance agreement is 0.225 + 0.275 = 0.50.

Kappa = (0.85 - 0.50) / (1 - 0.50) = 0.70.

**Second example.** Again 100 cases, but now most are positive: 80 both positive, 5 both negative,
10 only the first, 5 only the second. Observed agreement is 85 of 100, the same as before. Chance
agreement is now 0.90 x 0.85 + 0.10 x 0.15 = 0.78. Kappa = (0.85 - 0.78) / (1 - 0.78) = 0.32.

The readers agree exactly as often, and kappa fell from 0.70 to 0.32. This is the **prevalence
effect**, also called the kappa paradox. **Prevalence** is the share of positive cases. Nothing is
broken. Kappa answers "how much better than guessing?", and when nearly everything is positive,
guessing is already good.

So a low kappa can mean poor readers or lopsided cases. A single kappa cannot tell you which. The
standard advice is to report two more numbers beside it [9]:

- **Positive agreement:** when one reader says yes, how often does another say yes too?
- **Negative agreement:** the same for no.

In the second example they are 91% and 40%. Now you can see where the trouble is.

**Relatives of kappa you will meet.** *Cohen's kappa* is for two readers. *Fleiss' kappa* is for
many. *Weighted kappa* is for ordered categories: calling a 3+ a 0 costs far more than calling it a
2+. It is read like kappa, from 0 for chance to 1 for perfect. *Gwet's AC1* uses another idea of
chance and is steadier when one answer dominates [25].

**In the real tables.** In Table B, ask "is it more than 40% lymphocytes?" The five readers give the
same answer 94% of the time. Kappa is only 0.54, because only 6% of the answers are yes. AC1 is
0.94. All three numbers are correct. A brochure would print the 94%.

## 5. Third tool: numbers on a scale

### Correlation is not agreement

Two readers of Table B, called pathologist3254 and pathologist5857, have a **correlation** of 0.72
on 510 regions. That sounds decent. But on average the first one scores 16 points higher. Ask
whether a region is "more than 10%", and the first says yes on 75% of them. The second says yes on
13%.

Correlation asks whether two people *rank* cases alike. It does not ask whether they give the same
number. If I add 20 to all your scores, our correlation is a perfect 1.

This argument was made famous by Bland and Altman in 1986 [13]. They measured how fast 17 people
could blow out air, with two instruments. The correlation was 0.94. Yet for about 95% of people, one
instrument could read anywhere from 80 below to 76 above the other, on a scale where the average
person in the study blew about 450. Their instruction was simple: look at the differences.

**The Bland-Altman method.** For each case, take the difference between the two scores. Find the
mean difference, called the **bias**. Then find the range that holds about 95% of differences: the
bias plus or minus about 2 standard deviations. (A **standard deviation** is the usual measure of
how widely numbers spread around their mean. This project uses 1.96, the 1986 paper 2.) These are
the **limits of agreement**. For our two pathologists the bias is 16 points and the limits run from
-8 to 40. Now a doctor can judge whether that is good enough. No correlation can tell them that.

### The ICC, a number with six faces

With many readers, people report the **intraclass correlation coefficient**, or **ICC**. The idea is
a share: of all the variation in the table, how much comes from real differences between the cases,
and how much from the readers?

There are six forms, and they can differ wildly on the same data. The classic example has six people
scored by four judges [11]. The six forms give 0.17, 0.29, 0.71, 0.44, 0.62 and 0.91. Someone who
writes "the ICC was 0.91" and someone who writes "the ICC was 0.17" may hold the same table.

The forms are written like ICC(2,1). The first number names the model. The second says whether the
result describes one reader, written 1, or the average of all readers, written k.

Three questions pick the form.

1. **Did the same readers score the cases?** If every case had different people, use the forms that
   start with 1. If the same people scored them all, use 2 or 3.
2. **Does the actual number matter, or only the ranking?** ICC(2,1) counts a constant shift between
   readers as disagreement. ICC(3,1) forgives it. For a score with a cut-off, the number matters.
3. **Will one reader make the decision, or the average of all?** Forms that end in 1 describe one
   reader. Forms that end in k describe the average of k readers, and are always higher when
   readers agree at all.

In Table A, ICC(2,1) is 0.62 and ICC(3,1) is 0.65. The average of all 15 readers has an ICC of 0.96.
If a clinic has one pathologist on duty, only the first number describes the clinic.

**A small detective story.** The paper behind Table A says that it used the form for absolute
agreement, the one that counts shifts. It prints 0.65, with an interval from 0.62 to 0.68 [2]. From
the public table we get 0.62 for that form. The printed number is exactly what the other form gives.
The paper's twelve other ICCs fit the form it names. Only the first two rows of its table fit the
other form. We cannot tell why. The difference is small and changes no conclusion. It shows why
guidelines ask authors to name the software, the model and the type [12], and why open data are
valuable: a stranger can check.

### The same ICC, twice the disagreement

Take the five readers of Table B and compute the ICC twice: once on all their regions, and once on
the 63 regions that were later given to the experts. Those regions are more varied. Some are nearly
empty and some are full of immune cells.

| | All regions | The experts' regions |
|---|---|---|
| ICC(2,1) | 0.60 | 0.63 |
| Spread between regions (standard deviation) | 12 points | 24 points |
| Gap between two readers, 95% limit | 27 points | 51 points |

The ICC hardly moved. The disagreement almost doubled. These are the same people and the same score.
(The **95% limit** is the size that about 95% of gaps should stay below, by the usual formula. Here
93% and 95% of the real gaps do.)

The reason is that an ICC is a share. When the regions differ more, the same share leaves room for
bigger errors. So **an ICC belongs to a set of cases, not to a group of readers.** Always ask for
the disagreement in the units of the score as well.

This also tells you how to compare two groups of readers fairly: on the same cases. The six experts
reach 0.90 on their 63 regions, against 0.60 for the five readers on all of theirs. That is no
contest, because the regions differ. On the 30 regions that all eleven scored, it is 0.86 against
0.62, and 34 points against 51. So the experts were closer to each other. Even that is not a clean
win. Many regions were chosen because earlier readers had disagreed, and the experts scored some of
theirs after a group discussion [4].

It is the same in voice research. Rate 60 voices from perfectly clear to barely audible, and your
listeners will have a lovely ICC. Rate 60 voices that are all slightly breathy, and it will
collapse, with the same listeners.

## 6. Slides are not cases

Table B has 564 regions but only 64 slides. Regions from one slide look alike. So they are not 564
separate pieces of evidence.

A **confidence interval** says how far a number might move if the study were repeated. This project
finds it by **bootstrapping**: draw cases at random from the table, with repeats, compute the
number, and do that thousands of times. If regions are drawn one by one, ICC(3,1) for the five
readers seems to lie between 0.65 and 0.77. If whole slides are drawn, it lies between 0.55 and
0.80. The honest interval is about twice as wide.

For voices, it is the same with several recordings of one speaker.

## 7. The main question: is the algorithm one more reader?

Many studies compare the software with one pathologist, or with a **consensus**, a single answer
that several readers settle on together. That is unfair in both directions. If the readers disagree
among themselves, the software *cannot* agree with all of them. And if you may choose the reader,
you may choose your result.

Table A shows how large that freedom is. Imagine that Pathologist 10 is the algorithm. Compare "it"
with one other reader at a time. Weighted kappa is 0.35 with one of them and 0.86 with another. Same
scores, same tumors. One brochure could say "poor", another "excellent".

A better question is this one: **if one reader were swapped for the algorithm, would anyone
notice?** The idea is called **interchangeability** [14]. It needs no truth. It needs two rates:

- how often the algorithm agrees with a reader, averaged over the readers;
- how often two readers agree with each other.

Their difference is the **index**. Zero means that the swap changes nothing. Minus 5 points means
that the swap would add 5 disagreements in every 100 comparisons. (Papers differ in the sign and the
name. Here, higher is better.)

**By hand.** Four cases, three readers, yes or no.

| Case | Readers | Algorithm | Algorithm agrees with | Reader pairs that agree |
|---|---|---|---|---|
| A | yes, yes, no | yes | 2 of 3 | 1 of 3 |
| B | yes, yes, yes | yes | 3 of 3 | 3 of 3 |
| C | no, no, no | no | 3 of 3 | 3 of 3 |
| D | no, no, yes | yes | 1 of 3 | 1 of 3 |

In case A, for example, two of three readers say yes, as the algorithm does, and only one of the
three pairs of readers agrees. Now average over the cases.

The algorithm agrees with a reader on (0.67 + 1 + 1 + 0.33) / 4 = 75%. Readers agree with each other
on (0.33 + 1 + 1 + 0.33) / 4 = 67%. The index is +8 points. This algorithm sides with the crowd a
bit more often than a reader does.

**The margin.** Before the study, someone has to say how much extra disagreement is acceptable. That
is the **margin**. Published studies in radiology have used 5% [15] and 8% [16]. The algorithm
passes only if the whole confidence interval is better than minus the margin. A good single number
is not enough.

## 8. Fifteen real people take the test

Table A has no algorithm, so we did something more revealing. We put each real pathologist in
the algorithm's seat and tested them against the other fourteen. The question was "2+ or more?", and
the margin was 5 points.

Nine of fifteen pass. Six do not get a clear result. Four of those six have an index near or below
minus 5.

Why? Look at how often each person says "2+ or more" about the same 460 tumors. Ten pathologists say
it for 58% to 70% of them. Five say it for 27% to 40%. Nobody is in between. Inside each group, two
people agree 89% or 86% of the time. Across the groups, 63%.

So there is no single "pathologist" to agree with. There are two camps. Notice who passes the test:
nobody from the smaller camp. **The test rewards joining the majority.** It does not say which camp
is right. That would take the gene test, or what happened to the patients, and neither is in the
table.

The camps do not explain everything. Pathologist 8 belongs to the larger camp by numbers, with 68%,
but says it about different tumors than the others do. That person's index is minus 6.6.

(We found the two groups after looking at the data. So treat them as a clear pattern in this table,
not as a law about pathologists.)

## 9. The luck of the panel

Few studies can afford fifteen readers. Many have about three. What if this one had had three?

We took Pathologist 10 and tried all 364 possible panels of three from the other fourteen. The index
ran from -33 to +12 points. With 67% of the panels it was better than minus 5. The person did not
change. The tumors did not change. Only the judges did.

This has a sharp consequence. There are two ways to compute the confidence interval.

- **These readers only.** Resample the cases and treat the readers as fixed. Many studies do this.
- **Other readers too.** Also allow for the fact that other readers might have been asked.

To see which one keeps its promise, we simulated thousands of studies with an algorithm that sits
exactly on the margin. Such an algorithm should pass in about 2.5% of studies.

| Simulated study | Wrongly passed, these readers only | Wrongly passed, other readers too |
|---|---|---|
| 3 readers, 100 cases | 16% | 1% |
| 3 readers, 400 cases | 32% | 2% |
| 5 readers, 400 cases | 30% | 3% |
| 10 readers, 400 cases | 25% | 3% |

In words: with three readers and 100 cases, the narrow interval wrongly passed 16% of algorithms.
With three readers and 400 cases it wrongly passed 32%. *Adding cases made the narrow interval
worse.* More cases make you surer about these three people. They tell you nothing about the next
three.

The wide interval is not perfect. When we simulated readers who fall into two camps, as in Table A,
it wrongly passed 7% to 8% of algorithms with 10 or 15 readers and 400 cases. Better than 19% to
22%, but not 2.5%.

So the nine passes in section 8 deserve some caution too.

The wide interval also has a price. We drew a candidate and a panel of three at random from the 15
pathologists, 100 times, and asked how many cases would give a typical reader an 80% chance of
passing at a margin of 5 points. In 93 of 100 draws, no number of cases was enough. With panels of
14 it was still 55 of 100. That is not a flaw of the formula. It is what happens when experts split
into two camps. The remedy is more readers, better training, or an honest, wider margin.

Voice scientists will recognize the choice. It is "listeners as a fixed effect" against "listeners
as a random effect".

## 10. A real algorithm takes the test

Now Table C. The model was built by other people, and we only judge it. Remember that the slides are
from cats. This section shows how such a test goes. It says nothing about software for human cancer.

The lining of the intestine has two layers that matter here. The **epithelium** is the thin sheet of
cells on the surface. The **lamina propria** is the looser tissue under it. The model and the
pathologists marked lymphocytes in both, and we test the layers apart.

**Question 1: does the model count as many cells?** Here "agreement" is the gap between two counts.

| | Lamina propria | Epithelium |
|---|---|---|
| Two pathologists differ, on average, by | 5.3 cells | 2.3 cells |
| The model differs from a pathologist by | 5.3 cells | 2.9 cells |
| Index, in cells | 0.00 | -0.60 |
| Interval, other readers too | -1.04 to 1.04 | -1.19 to -0.01 |
| Margin | 0.93 | 0.59 |
| Result | not settled | not settled |

(The margin is a tenth of the spread, the standard deviation, of the pathologists' counts. That rule was
fixed before the test, but the size comes from these data. In a real study it should come from what a
wrong count does to the animal.)

In the lamina propria, the model fits in as well as an average pathologist does. The index is zero. And
still it does not pass, because the interval reaches a little past the margin. "Looks the same" and
"shown to be the same" are two different statements.

It would be easy to hide this. The narrow interval, for these eleven readers only, runs from -0.46 to
0.44. With that interval we could have announced a pass.

Is the study too small, then? We simulated counts like those in the lamina propria, with 11 readers, 105
regions and a margin of one cell. An algorithm with a true index of zero passed only 36% of the time. An
algorithm exactly at the margin passed 3% of the time with the wide interval, close to the promised 2.5%,
and 21% with the narrow one.

In the epithelium, the model is a little worse than an average pathologist. The interval lies just below
zero, and our best guess is already at the margin. A larger study would probably not turn that into a pass.

**Question 2: does it mark the same cells?** Two people can both count 12 cells and mean 24 different
ones. So we also asked whether the marks sit on the same spots. The measure is the **F1 score**: of
all the marks that two raters made, the share that has a partner within 3.5 thousandths of a
millimeter. That is less than the width of a lymphocyte.

| | Lamina propria | Epithelium |
|---|---|---|
| Regions used | 105 | 100 |
| Two pathologists mark the same cells | 65% | 56% |
| The model and a pathologist | 64% | 51% |
| Index, in points | -0.9 | -5.5 |
| Interval, other readers too | -4.0 to 2.1 | -10.0 to -1.0 |
| Result at a margin of 5 points | passes | not settled |

(If two raters both mark nothing in a region, that pair says nothing about marks and is left out. Counting
it as agreement instead gives the same two results.)

**Look at the human row first.** Two trained people look at the same tiny circle. In the lamina propria
they share about two thirds of their marks, in the epithelium just over half. This row is the yardstick.
Without it, "the model reaches 51%" means nothing.

**What the pass means.** The model matches a pathologist about as *often* as two pathologists match each
other, and a drop of more than 5 points is unlikely. It does not mean that the marks are right. About a
third of them still have no partner. It is also a narrow pass. Two of the eleven pathologists fit the
others badly, and they lower the yardstick. Without them the index is -2.5, the interval starts at -5.1,
and the result is "not settled". This is section 9 again: the panel decides.

**The epithelium** went worse. The authors report that the model takes some nuclei of ordinary surface cells
for lymphocytes [27]. We also checked another idea, that the model finds the right cells but assigns them to
the wrong layer. It hardly matters: when a partner in either layer counts, the index is still -5.3.

**A different yardstick, a different impression.** The authors compared the model with the majority opinion of
the eleven, and found a typical F1 of 67% in the epithelium and 70% in the lamina propria [27]. How would a
person do on that test? We compared each pathologist with the majority of the other ten. They reached 75% in
both layers, on average. So against the majority, the model is behind most people in both layers. Agreement
with a majority is higher than agreement with one person, because a majority has fewer odd marks. Never
compare a number of one kind with a number of the other.

**Question 3: does it grade the whole slide the same way?** The pathologists also graded each slide:
normal, mild, moderate or marked. All eleven agreed on 3 of 105 slides for the epithelium, and on 1 of
105 for the lamina propria. For the epithelium, one pathologist called 21% of the slides moderate or
marked, and another 80%. The model gives no grade, only a density. We cut its density so that its grades
are about as common as the pathologists'. Nothing was settled: the index was -1.6 points in the lamina
propria and -8.0 in the epithelium. The comparison is also not quite fair. In the lamina propria the
pathologists graded two kinds of cells together, lymphocytes and plasma cells. The model counts only the first.

**One more trap, now with real data.** The model's count in the lamina propria has a correlation of 0.90
with the middle pathologist's count. That sounds like a finished product. But the model counts more
cells than the middle pathologist in 69% of the regions. Correlation does not see that.

What would we tell the people who made this model? "In the lamina propria your model matches a pathologist
about as often as two pathologists match each other, though that depends on who is on the panel. In the
epithelium it does worse than an average pathologist. The counts and the grades settled nothing."

## 11. A voice example (simulated)

To make the bridge concrete, the web page has an invented table. Eight listeners and a program rate
60 voices for breathiness from 0 to 100. The program ranks voices very well, but squeezes the scale:
it never goes below 26 or above 82.

- Its correlation with the listeners is 0.91 to 0.95. On a poster this would look like a triumph.
- Two listeners differ by 9.5 points on average. The program differs from a listener by 15.
- In the seat test, all eight listeners pass and the program fails.

The invented listeners also disagree more in the middle of the scale, because real ones do [20, 21].
Table B shows the same thing: the five readers' scores spread by about 6 points where the average is
below 10%, and by about 20 where it is above 40%.

What helps in voice research may help here too. In one study, 12 clinicians rated the roughness of
22 synthetic voices, with and without fixed reference sounds, called **anchors**. With anchors,
exact agreement rose from 50% to 68% [22]. The ICC rose only from 0.90 to 0.95. If the authors had
reported the ICC alone, the gain would have looked small. For slides, an anchor is a sheet of
reference pictures.

## 12. What regulators and guidelines say

- The FDA's 2007 guidance covers studies without a perfect reference. It asks for positive and
  negative percent agreement, and warns that agreement does not mean correct [18].
- The College of American Pathologists has a guideline for software that scores HER2 in breast cancer.
  The laboratory should check the software against another method before use, and a pathologist should
  still verify each result [19].

## 13. What this project does not show

- It is a research demo. It is not a diagnosis and must not guide treatment.
- The one real algorithm was tested on cat intestine. No algorithm was tested on slides from people.
- All questions about that model reuse the same 11 people and the same 105 slides, so the answers are not
  independent. We did not correct for asking many questions, and the one kind of pass could be luck. The
  margins are ours, not the authors'. The totals of each rater had been seen before the rules were fixed.
- The regions had to show both layers on the model's own map. Places where that map failed could not be
  picked, which may help the model.
- The wide interval was checked by simulation for categories and counts, but not for F1.
- Agreement is not truth. Fifteen readers can share one mistake.
- The three tables come from one study each. Other readers, stains and tumors will differ.
- The margin of 5 points is an example, not a recommendation.
- The web page's look has not been checked in a real browser yet.

## 14. Check yourself

**1. A program agrees with a pathologist on 95% of slides, and 95% of slides are negative. What do you
ask next?**
How often two pathologists agree on the same slides, and the positive agreement. A program that always
says "negative" could also reach about 95%.

**2. Two readers have a correlation of 0.95. Can they disagree on most cases about a cut-off?**
Yes. If one always scores 20 points higher, the correlation can stay perfect while they land on
different sides of the cut-off again and again.

**3. Study X reports an ICC of 0.90 and study Y 0.60. Were the readers in X better?**
You cannot tell. X may have had more varied cases. It may also have used another form, for example the
average of many readers. Ask for the form, and for the disagreement in points.

**4. A company tested its software on 5,000 cases with two pathologists. What is missing?**
Readers. More cases make the result precise for those two people only. With two readers you cannot tell
one person's habits from the way pathologists in general differ.

**5. An algorithm passes the one-more-reader test. Is it accurate?**
Not necessarily. It agrees with readers as often as they agree with each other. If most of them make
the same mistake, a copy of that mistake passes.

**6. A model finds cells with an F1 of 70%. Is that good?**
Ask what a person reaches on the same test. In Table C, two pathologists reach 65% with each other in one
layer and 56% in the other. Against the majority of their colleagues they reach about 75%.

**7. A model's index is exactly zero, and the study says "not settled". Is that a contradiction?**
No. Zero is the best guess. The interval says how wrong the guess may be. If it crosses the margin, the
study was too small to rule out a difference that matters.

## 16. Words to keep

- **Percent agreement:** the share of cases on which two readers give the same score.
- **Kappa:** agreement beyond chance. Falls when one answer dominates.
- **Positive and negative agreement:** agreement on yes, and agreement on no.
- **Bias:** the mean difference between two readers.
- **Limits of agreement:** the range that holds about 95% of the differences.
- **ICC:** the share of variation that comes from the cases. Six forms. Depends on how varied the
  cases are.
- **Bootstrap:** estimating uncertainty by drawing from the table again and again.
- **Cluster:** cases that belong together, such as regions of one slide.
- **Interchangeability:** whether a reader could be swapped for the algorithm without more
  disagreement.
- **Index:** algorithm-to-reader agreement minus reader-to-reader agreement.
- **F1 score:** of all marks that two raters made, the share that has a partner in the other's marks.
- **Epithelium and lamina propria:** the surface layer of the intestine and the tissue under it.
- **Margin:** the extra disagreement that was declared acceptable before the study.
- **Fixed or random readers:** whether the conclusion is about these people or about people like them.
