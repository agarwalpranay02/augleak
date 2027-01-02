<p align="center">
  <img src="docs/logo.svg" width="76" alt="" />
</p>

<h1 align="center">AugLeak</h1>

<p align="center">
  <b>Find the copies hiding in your test set.</b><br />
  AugLeak checks an image dataset for flipped, rotated, cropped and filtered copies that ended up on both sides of a train/test split. The browser checks pixels and class labels on your device, then shows likely matches for review.
</p>

<p align="center">
  <a href="https://augleak.vercel.app"><b>Open AugLeak</b></a>
  &nbsp;·&nbsp; <a href="https://augleak.vercel.app/audit?demo=1">Run the demo</a>
  &nbsp;·&nbsp; <a href="https://augleak.vercel.app/paper">Interactive comparisons</a>
  &nbsp;·&nbsp; <a href="https://augleak.vercel.app/datasets">Dataset audits</a>
  &nbsp;·&nbsp; <a href="https://augleak.vercel.app/install">Install</a>
  &nbsp;·&nbsp; <a href="https://augleak.vercel.app/docs">CLI and API</a>
</p>

<p align="center">
  <a href="https://github.com/agarwalpranay02/augleak/actions/workflows/ci.yml"><img src="https://github.com/agarwalpranay02/augleak/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="https://github.com/agarwalpranay02/augleak/actions/workflows/security.yml"><img src="https://github.com/agarwalpranay02/augleak/actions/workflows/security.yml/badge.svg" alt="Security" /></a>

</p>

[![AugLeak browser audit](docs/screenshots/audit.jpg)](https://augleak.vercel.app/audit?demo=1)

## Can a tie rule change how many records you need to check?

[Try a verification audit](https://augleak.vercel.app/paper/verification) · [Run the Python solver](research/verification) · [Download all 1,287 score patterns](research/verification/profiles.csv)

Suppose one source record can be wrong. You may decide which record to check next. In one eight-record example, moving the pooled winner to the front of the tie order raises the optimal worst case from seven checks to eight. In another, it reduces eight to seven. Both rules must answer the same cases with the same winners in each comparison.

We enumerated 1,287 three-model score patterns. In 94, promotion changed the order and at least two models won across the mandatory cases. It removed a saving in three, created one in four and left 87 without savings.

| One-error verification at a 10% budget | Original order | Pooled winner first |
| --- | ---: | ---: |
| Greedy search, 222 archived choices | 38 | 41 |
| Best possible with a separate tree tailored to each truth | 66 | 77 |
| Greedy search outside the first camera archive, 162 choices | 0 | 3 |

The second row requires hindsight. The first camera archive accounts for 38 successes under each rule. Prefer a full metadata join when one is cheap. Image similarity can suggest a match but cannot certify training membership.

## Does the choice hold up at a new camera?

[Compare both studies](https://augleak.vercel.app/paper/results#cameras) · [Inspect the 54 Serengeti runs](research/balanced) · [Download the decisions](apps/web/public/camera-decisions.csv)

Across 270 iWildCam fits, sharing a capture event between training and validation raised the best validation score by 10.73 percentage points. The chosen network lost 0.21 points on held-out events. A location-only rule scored 82.50%, so we ran a second study with equal species counts at each site.

On Snapshot Serengeti we trained at 30 sites and evaluated on 360 events from 30 different sites. In the first three seeds, the clean and exposed choices scored 68.98% and 66.20%. These are paired averages over six decisions with shared test events and a fixed tie order. One training seed accounts for 90% of the initial gap. Three follow-up seeds gave a cost of +3.15 points, with +2.96 points across all six seeds. The split covers three common species. The browser tool flags possible copies and cannot establish training membership from similarity alone.

## When does overlap change the winner?

[**Compare the five ETH-80 folds**](https://augleak.vercel.app/paper/results#objects) · [Download measurements](apps/web/public/object-folds.csv) · [Replay the experiments](research/README.md)

Choose twice from the same fitted models. The clean choice uses validation sources absent from training. The exposed choice uses sources also seen during training. Test both choices on the same held-out sources. Positive cost means that the exposed choice scored lower.

| Candidates | Dataset | Mean test cost in percentage points |
| --- | --- | ---: |
| Ten classifiers on frozen DINOv2 and CLIP features | CIFAR-10 | +9.61 |
| Six convolutional checkpoints on the same panels | CIFAR-10 | −0.94 |
| Three fine-tuned networks | Flowers | +2.75 |
| The same networks | Brinjal | −0.26 |
| Three ResNet-18 recipes, 30 fits | ETH-80 | +0.55 |
| Same recipes with a separate clean control, 45 fits | ETH-80 | +0.57 |
| Three fine-tuned networks | iWildCam | +0.21 |
| Six checkpoints, new locations | Snapshot Serengeti | +2.78 |

The first ETH-80 study found a 13.22-point increase in validation accuracy. In the follow-up, two clean choices differed by 0.49 points on average in absolute terms. Both experiments reuse the same 80 physical objects. These comparisons measure sensitivity to model choice and split design.

### Which records need checking?

When one source report could be wrong, even inspecting every report guaranteed all tied winners in only 58 of 140 simulated comparisons. A single defensible winner was possible in 107. Explore [trusted counts and audit costs](research/quota/) or [random verification of a proposed winner](research/risk/). These guarantees concern validation results and depend on the stated assumptions.

~~~bash
cd research
python -m pip install -r requirements.txt
python replay.py quick
~~~

## Check a split

1. Open the [interactive demo](https://augleak.vercel.app/audit?demo=1) or select your training and test folders. Keep one subfolder per class.
2. Review the flagged pairs side by side. Check the original files and source IDs before deciding whether to move anything.
3. If you can identify the original photographs, split by source before generating edited copies. A similarity check can miss related images.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/inspect.jpg" alt="Inspecting flagged images" /></td>
<td width="50%"><img src="docs/screenshots/pair.jpg" alt="Comparing two images" /></td>
</tr>
</table>

## Explore the app

| Tool | What you can do |
| --- | --- |
| [Compare datasets](https://augleak.vercel.app/paper/results#replication) | Switch between CIFAR-10 and EuroSAT, adjust the fraction of images with copies and compare one or five neighbours. |
| [Compare model choices](https://augleak.vercel.app/paper/results#crossover) | Switch between trained CNNs and fixed features. [Run the experiment locally](research/CROSSOVER.md) or [download the six aggregate comparisons](apps/web/public/validation-comparison.csv). |
| [Fine-tune a 22M-parameter transformer](research/large/) | [Compare three model families](https://augleak.vercel.app/paper/results#transfer) across the transfer study. Forty DINOv2 runs on Flowers and SVHN are part of the 320 panel runs across seven datasets. [Download results](apps/web/public/transfer-results.csv). |
| [Test five new image datasets](research/transfer/) | Check 200 new training runs and the effect of validation copies. Recalculate the costs from [aggregate counts](research/transfer/summary/counts.csv) without a GPU. |
| [Model selection](https://augleak.vercel.app/paper/results#selection) | Compare the cost of different filtering options on a separate test set. |
| [Install AugLeak](https://augleak.vercel.app/install) | Add the app to your phone or desktop. |
| [CLI and API](https://augleak.vercel.app/docs) | Integrate a check into your data pipeline. |

[Download aggregate accuracies](apps/web/public/benchmark-results.csv) · [Earlier benchmark code](https://github.com/agarwalpranay02/augleak/tree/16390c40cf42df3b431e6ede772bf0281dd4eee1/research) · [Current research guide](research/README.md)

## Run an audit locally

~~~bash
cd research
python -m pip install -r requirements.txt
python augleak_cli.py test path/to/train path/to/test --out report/
~~~

Use `scan` to inspect one collection or `split` to propose a split by detected groups. Keep the original files and review proposed groups before training.

## Develop the web app

The [Next.js app](apps/web) uses TypeScript and Web Workers for the browser audit. The [Python implementation](research) provides the command line tools.

~~~bash
cd apps/web
npm ci
npm run dev
~~~

Visit [localhost:3000](http://localhost:3000). Run `npm test` to check the browser engine against the reference fixtures.

## Licence

See [LICENSE](LICENSE) for use and redistribution terms and [NOTICE](NOTICE) for third-party credits.
