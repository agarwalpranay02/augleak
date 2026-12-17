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

## When does a copy change the winner?

[**Try the interactive comparison**](https://augleak.vercel.app/paper/results#exposure) · [Download the 27 estimates](apps/web/public/exposure.csv) · [Reproduce the network comparison](research/repeat/)

We chose a classifier twice, once on photos from separate sources and once on photos with edited copies in training. Both choices faced the same test set. A positive cost means the choice made with copies performed worse.

| What competed | Dataset | Test accuracy cost |
| --- | --- | ---: |
| Ten prediction rules on frozen DINOv2 and CLIP features | CIFAR-10 | +9.61 points |
| Six convolutional checkpoints on the same panels | CIFAR-10 | −0.94 points |
| Three fine-tuned networks, three paired runs | Flowers | +2.75 points |
| The same three networks, three paired runs | Brinjal | −0.26 points |

The CIFAR-10 comparisons average ten panels. The last two rows reuse archives and reflect controlled edits. The published brinjal split keeps source IDs separate. The full study includes 320 panel training runs and 36 additional network fits.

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

[Download aggregate accuracies](apps/web/public/benchmark-results.csv) · [Verify chart values](research/src/compare_panels.py) · [Local GPU setup](research/EXTERNAL.md)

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
