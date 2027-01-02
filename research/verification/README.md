# Can the next check depend on the last reply?

[Explore the two directions in the browser](https://augleak.vercel.app/paper/verification)

Each row records which of three models was correct. One source lookup reveals whether to count the row. An extra neutral row keeps the eligible set nonempty. An auditor can query each informative row once. At most one reply can be wrong. The auditor can abstain, but any answer must agree with the first eligible-score maximiser under the declared priority for every compatible truth.

## Reproduce the exact comparisons

Run from this directory using Python 3.12 with assertions enabled. These three programs use only the standard library.

~~~sh
python profiles12.py results
python matched12.py results
python play12.py results/audit-trees.json
~~~

Compare results/profiles.csv with [profiles.csv](profiles.csv), results/matched.json with [matched.json](matched.json) and the tutorial JSON with the web app's src/lib/audit-trees.json. The solver saves the seven changed two-label trees in results/trees.json. Row zero is the low bit. Child zero excludes a row and child one includes it. Unlisted nodes are terminal. An ambiguous terminal admits no case requiring a decision.

**Reading the columns.** C uses ABC. H moves the first pooled maximiser to the front. CF and HF count records ordered together. CT and HT give the optimal adaptive worst case. Both must finish on all one-error reports of every common recoverable assignment. They must be sound even outside that intersection. Each eligible assignment contributes one to common regardless of the number of allowable errors. Model identities are labelled and row permutations count once.

Among 1,287 score patterns, 1,164 have a nonempty intersection. Of those, 675 change priority, 211 require multiple winners and 94 meet both conditions. Under the last restriction, 87 show no saving, three lose a one-check saving and four gain one. Counting ordered strings gives 16,240 changes in 156,814. These are combinatorial counts, not an estimate of how often this happens in practice.

## What can be checked from archived predictions?

[Summary by archive](summary.csv) covers 222 choices evaluated twice. With a 10% budget and at most one bad reply, row-order greedy completed 38 and 41. Allowing a different tree tailored to each recorded truth gives an upper limit of 66 and 77, reached separately by hindsight witnesses. Outside the first camera archive those limits fall to 11 and 22 of 162. Success counts are paired and dependent. They do not imply a gain in test accuracy or time saved over an available bulk join.

The columns census_fail, price_fail and tree_fail are successive exclusions by a complete audit, an integer weighted capacity bound and a critical key. Prices are mathematical weights. Batch and branch count sufficient constructions, not necessarily optimal ones. The code uses the original archive format. The full historical input bundle is separate from this public repository. No restricted archive, raw image, personal record or manuscript is included. To check local copies, pass the artifact root as the first argument. Run limits12.py, refine12.py and target12.py in order, then verify12.py with the generated output/v12/checked.json as its second argument. The verifier checks the actual integer inequalities and all policy branches. Use NumPy 2.2.6 and SciPy 1.15.3. Only the mathematical examples above require no external data.

## A check on class imbalance

[bike12.csv](bike12.csv) and [audit12.csv](audit12.csv) describe a secondary reanalysis of [UCI Bike Sharing, Hadi Fanaee-T](https://doi.org/10.24432/C5W894), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We derived quarterly labels, simulated overlap and fit four ridge models per quarter. With a threshold from all earlier hours, 617 of 640 validation days were positive. Calendar features alone predicted positive on every day. Restricting the historical threshold to 17:00 reduced the count to 498. Both schedules then completed four of seven quarters under each tie rule. The first analysis gave four and five. Neither demonstrated a scheduling gain. The second target was chosen retrospectively. The refit in bike12.py expects v11/bike.zip and original output/v11 tables for comparison.

The additional check in family12.py requires the historical v10 engine and its v9 dependencies from the separate artifact. Run python family12.py ARTIFACT_ROOT and compare output/v12/family12.csv with [the recorded counts](family12.csv).
