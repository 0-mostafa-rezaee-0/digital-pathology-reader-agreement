# Status

Last updated: 30 December 2026 (US Eastern)

**State:** version 0.2 is complete and waits for review. Deployed at https://digital-pathology-reader-agreement.vercel.app.

## Done

- Agreement statistics for categories, cut-offs and numbers, with intervals that can keep slides together
- The one-more-reader test, with an interval that allows for other readers having been asked
- Sample-size planner
- Analysis of two open sets of real ratings without an algorithm
- The test on one real algorithm: a published model beside 11 pathologists, on slides of cat intestine
- Web demo that runs in the browser, with six example tables
- Lesson and source list
- Two independent reviews, one of the statistics and code and one of the facts. Their findings were fixed.
  A third review covered the cat study, and its findings were fixed too

## Not done or not tested

- **No algorithm on slides from people.** The one real algorithm was tested on cat intestine. A set with
  breast cancer readers and a model, figshare 23932503, could not be downloaded from the build machine.
- That model passes in one of six main comparisons, and narrowly: without the two pathologists who fit the others
  least, that result is "not settled" too. For counts, a simulated study of that size passes an algorithm with a
  true index of zero only 36% of the time.
- The regions of the cat study were picked with the help of the model's own tissue map, which may favor the model.
- The rules for the cat analysis were written before the test was run, but after the totals per rater had been seen.
  The margins are ours. Many questions were asked, without a correction for that.
- The model's grades of whole slides rest on our way of cutting its density, not on the authors'.
- The interval was simulated for categories and counts, not for F1. Comparing marks works in Python only, not on
  the page.
- The page was used only in a simulated browser (jsdom), and its charts were looked at as drawings. Nobody has
  opened it in Chrome, Safari or on a phone.
- The wide interval is approximate. With readers in two camps it wrongly passed 7% to 8% of algorithms at the
  margin with 10 or 15 readers and 400 cases, not 2.5%.
- The two camps in the HER2 table were found by looking at the data. No other data set confirms them.
- ICC needs cases that every reader scored. Incomplete cases are dropped there, and only there.
- Some printed numbers of the HER2 paper could not be reproduced. See the end of docs/sources.md.
- Intervals for kappa and ICC describe the readers in the table. Only the one-more-reader test allows for other
  readers.
- The page takes tables up to about 24,000 cases with 5 readers. It has not been timed on a phone.

## Ideas for later

- Repeat the test with a real algorithm on slides from people
- Compare with the alternative annotator test
- Agreement over time: does a reader agree with their own earlier scores?
