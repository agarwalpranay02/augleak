<p align="center">
  <img src="docs/logo.svg" width="76" alt="" />
</p>

<h1 align="center">AugLeak</h1>

<p align="center">
  <b>Find the test images your model has already seen.</b><br />
  AugLeak checks an image dataset for flipped, rotated, cropped and filtered copies that ended up on both sides of a train/test split. The browser checks pixels and class labels on your device, then shows likely matches for review.
</p>

<p align="center">
  <a href="https://augleak.vercel.app"><b>Open AugLeak</b></a>
  &nbsp;·&nbsp; <a href="https://augleak.vercel.app/audit?demo=1">Run the demo</a>
  &nbsp;·&nbsp; <a href="https://augleak.vercel.app/paper">The research</a>
  &nbsp;·&nbsp; <a href="https://augleak.vercel.app/datasets">Dataset audits</a>
  &nbsp;·&nbsp; <a href="https://augleak.vercel.app/install">Install</a>
  &nbsp;·&nbsp; <a href="https://augleak.vercel.app/docs">CLI and API</a>
</p>

<p align="center">
  <a href="https://github.com/agarwalpranay02/augleak/actions/workflows/ci.yml"><img src="https://github.com/agarwalpranay02/augleak/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="https://github.com/agarwalpranay02/augleak/actions/workflows/security.yml"><img src="https://github.com/agarwalpranay02/augleak/actions/workflows/security.yml/badge.svg" alt="Security" /></a>
  <img src="https://img.shields.io/badge/Lighthouse-99%E2%80%93100-0c6a5f" alt="Lighthouse 99 to 100" />
  <img src="https://img.shields.io/badge/WCAG-AA-0c6a5f" alt="WCAG AA" />
  <img src="https://img.shields.io/badge/runs%20on-phones%2C%20tablets%2C%20computers-6d48d0" alt="Runs on phones, tablets and computers" />
</p>

<p align="center">
  <img src="docs/screenshots/home.jpg" alt="AugLeak home page: three photographs with six files each; the test files and their training copies are circled" width="880" />
</p>

## The problem

Many public image datasets are released already augmented. Each photograph comes with rotated, flipped, recoloured and filtered copies, and nothing in the file list says which files belong together. Split such a release at random and almost every test image has a copy in training: with 4 versions per photograph and a 20% test set, **99.2%** of test images do. The test score then gives little weight to photographs from unseen sources.

We evaluated each CIFAR-Aug model on its random test split and on 3,000 held-out CIFAR-10 images.

| CIFAR-Aug model (medium edits) | Reported on a random split | On fresh photographs |
|---|---|---|
| MobileNetV3, fine-tuned (8 versions per photo) | **98.2%** | **73.6%** |
| EfficientNet-B0, fine-tuned | 98.8% | 75.0% |
| CLIP ViT-B/32, fine-tuned (three seeds) | **98.85%** | **87.03%** |

With weak or medium edits the reported number is up to 38 points too high. With strong edits it can be too low, because the test images are distorted. A frozen CLIP ViT-B/32 shows the same pattern.

## What changes when the test photos stay fixed?

We replaced 400 training images with edited versions of the test photographs, keeping the training size and class counts fixed. With medium edits, the ranking of two nearest-neighbour classifiers reversed.

| CIFAR-Aug · 10 randomisations | Unseen sources | Siblings in training | Change |
|---|---:|---:|---:|
| SSCD | 42.9% | **98.3%** | +55.45 points |
| DINOv2 | **72.9%** | 93.3% | +20.40 points |

[Explore the paired experiment](https://augleak.vercel.app/paper/results#paired) · [Reproduce it](research/README_GPU.md)

## Does the reversal replicate?

We used 18,000 additional CIFAR-10 files in ten disjoint panels. Each panel included 300 queries and 1,500 gallery images. We replaced same-class examples with edited siblings using identical edit parameters. The table reports mean accuracy on 3,000 fixed queries.

| Decision rule | Encoder | No exposure | 80% exposure | Full exposure |
|---|---|---:|---:|---:|
| 1 neighbour | SSCD | 42.17% | 87.67% | **98.50%** |
| 1 neighbour | DINOv2 | **71.17%** | **89.30%** | 93.00% |
| 5 neighbours | SSCD | 47.53% | 70.73% | 75.33% |
| 5 neighbours | DINOv2 | **75.23%** | **84.10%** | **85.80%** |

The one-neighbour ranking reversed in all ten panels at full exposure. With five neighbours DINOv2 kept its lead. On the 850 brinjal originals, the two one-neighbour methods nearly tied at full exposure. [Explore all six exposure levels and CLIP](https://augleak.vercel.app/paper/results#replication).

We also fit ridge classifiers on the same panels at three regularisation strengths. DINOv2 led SSCD at both exposure endpoints under every penalty. [Linear sensitivity results](research/results/ridge_panels.json)

## Can filtering recover the better classifier?

We reused each CIFAR panel for an exploratory follow-up. Half of its queries selected a one-neighbour classifier from SSCD, DINOv2 and CLIP. The other half measured the choice on 150 separate photographs. With one training copy per validation image, the unfiltered split chose SSCD every time. DINOv2 scored higher on the separate test in all ten panels.

| Validation procedure | Mean test accuracy lost to model choice | Panels with zero loss |
| --- | ---: | ---: |
| No filtering | 29.20 points | 0/10 |
| Pixel filtering | 17.47 points | 4/10 |
| SSCD filtering | 0.00 points | 10/10 |
| Random, matched to SSCD by class and count | 22.73 points | 2/10 |

Both detectors used a nominal threshold of 0.001. SSCD missed 356 of 1,500 copies despite restoring the winner. At 0% and 50% exposure, unfiltered selection already had zero loss. On ridge gourd, pixel filtering at full exposure increased loss from 0.58 to 1.42 points. The public browser tool uses pixels. SSCD is a separate Python baseline.

[Explore all three datasets and the controls](https://augleak.vercel.app/paper/results#selection) · [Check the arithmetic](research/src/selection_summary.py)

## Copy detection on matched images

| Evaluation | Pixel views | SSCD cosine | DINOv2 cosine |
|---|---:|---:|---:|
| CIFAR-Aug, medium edits · 8,000 images | 0.420 | **0.914** | 0.587 |
| Ridge gourd · 9,000 images | **0.568** | 0.262 | 0.056 |
| Brinjal · 12,750 variants | **0.732** | 0.683 | 0.598 |

Values are binned pairwise average precision. On medium CIFAR edits, fusing SSCD with pixel views scores 0.913 AP and recovers 41.2% of sources exactly at α = 0.001. The experimental descriptors run in Python. The browser auditor uses pixel views.

The brinjal v2 release contains 850 original photographs in addition to the variants. Its published split keeps each source together. With the originals as queries, both descriptors rank a correct variant first for 849 of 850 photographs. [Research code](research) · [Ridge gourd dataset](https://doi.org/10.21227/469z-vm04) · [Brinjal dataset](https://doi.org/10.17632/c39p3k87g2.2)

## What AugLeak does

<table>
<tr>
<td width="50%"><img src="docs/screenshots/audit.jpg" alt="Audit result: 29 of 75 test images have a potential training match" /></td>
<td width="50%"><img src="docs/screenshots/pair.jpg" alt="A test image next to its training copy, with p-value and the matching transform" /></td>
</tr>
</table>

- **Check a split.** Drop a training folder and a test folder (one sub-folder per class), or ZIP files of them. AugLeak lists flagged test images. Each one is shown next to its closest training match, with a blend slider, the matching transform and a p-value. You can switch the link threshold (α = 10⁻², 10⁻³, 10⁻⁴) and the list updates instantly.
- **Find copy groups before you split.** Give it one folder and it links the copies into groups. It then downloads a train/test split with a fixed seed that keeps every detected group on one side.
- **Score a model.** Upload your model's predictions as a CSV. AugLeak shows the model's accuracy on the whole test set, on the test images that have a copy in training and on the rest.
- **Export reports.** Download the flagged pairs as CSV, the unflagged test list, a JSON report or a Markdown report, or print a PDF.
- **Catch labelling errors.** Byte-identical files are always linked, so the same file filed under two class labels shows up.
- **Inspect a pair.** Compare any two images and see all 28 transformed views, their correlations and both 64-bit hashes.

Your images never leave your device. They are decoded and compared in Web Workers in your browser, one per CPU core, and once the page has loaded the audit needs no network.

## The research in the app

The app also presents the research behind it, with interactive figures:

- **Theory:** the three results as calculators. You can work out how many test images a split exposes, what the reported accuracy is made of, and why a group that is split into pieces still leaks.
- **Results:** every experiment as a chart. You can switch the backbone (MobileNetV3, EfficientNet-B0, CLIP ViT-B/32), the edit strength and the classifier.
- **Detector:** precision–recall curves against perceptual hashing and ImageNet embeddings. On the Leaf-B release, AugLeak's average precision is 0.76 against 0.20 for the embedding baseline. Splitting by its groups cuts the leftover accuracy overstatement from +7.7 to +1.1 points.
- **Dataset audits:** seven public collections, evaluated with official splits or constructed splits as documented. The 147 top-ranked PlantDoc, brain-MRI, CIFAR-10 and COVID-CXR pairs were judged by eye, blind and shuffled with 42 lower-ranked controls; the leaf releases are checked against their own file numbering. The audits found:
  - 88 of 394 MRI test images match training files byte for byte. One reviewer marked 40 additional matches as the same slice
  - 10.6% of PlantDoc's test set is compromised, some of it filed under another label
  - an image-level split of a COVID-19 chest X-ray collection overstates accuracy by 5.6 points, and five radiographs are filed under two patient identifiers
  - 8% of Fruits-360 test images are nearby frames of a training video
  - 2.7% of the CIFAR-10 test set is flagged, and 52 of the 60 top-ranked pairs are the same photograph
  - two leaf-disease releases show close matches between nearby source numbers (56 and 55 of the top 60 cross-source pairs join source numbers at most 5 apart)
- **Field-photo check:** on PlantDoc-Aug, the same edits applied to 2,342 PlantDoc field photographs at 160 pixels, a random split reports 97.9% (1-NN) where fresh photographs give 39.2%.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/theory.jpg" alt="Exposure calculator in dark mode" /></td>
<td width="50%"><img src="docs/screenshots/results.jpg" alt="Reported against true accuracy by backbone and edit strength" /></td>
</tr>
<tr>
<td width="50%"><img src="docs/screenshots/datasets.jpg" alt="Audits of seven public datasets" /></td>
<td width="50%"><img src="docs/screenshots/inspect.jpg" alt="Pair inspector with the 28 transformed views" /></td>
</tr>
</table>

The paper describing this work will be linked here once it is public. The charts on the site are generated from the files in [`research/results`](research/results) by [`research/src/export_web.py`](research/src/export_web.py), so they always match the experiments.

## Use it on any device

<p align="center">
  <img src="docs/screenshots/mobile-home.jpg" alt="AugLeak on a phone" width="260" />
  &nbsp;&nbsp;
  <img src="docs/screenshots/mobile-audit.jpg" alt="Audit result on a phone" width="260" />
</p>

AugLeak works in any modern browser and installs as an app:

| Device | How to install |
|---|---|
| Android, Windows, Linux, ChromeOS (Chrome or Edge) | **Install** button on the [install page](https://augleak.vercel.app/install), or the install icon in the address bar |
| iPhone and iPad (Safari) | Share → **Add to Home Screen** |
| Mac (Safari) | File → **Add to Dock** |
| Mac (Chrome or Edge) | Install icon in the address bar |

The installed app opens in its own window, works offline and updates itself. It has light and dark themes, a tab bar on phones, full keyboard support, and respects reduced-motion settings.

## How the detector works

1. **Two views of every image.** The *structure* view is a blurred grey 32 × 32 thumbnail inside a centred disc: 732 numbers that survive colour changes, CLAHE, thresholding and gamma. The *hash* view is a 64-bit DCT perceptual hash.
2. **Transform search.** Each test image is tried in 28 versions (flips, quarter-turns, rotations up to 45° and crops) against every training image of its class, and the best correlation counts. The hash is searched over the 8 flips and quarter-turns.
3. **Calibrated p-values.** Scores are corrected for hubness: two images only match if each singles out the other. An edited copy never changes class, so an image's best match in another class must be an unrelated image. Those best matches form the null distribution. A Gumbel fit to them gives every pair a p-value, and the two views are combined by Bonferroni. Pairs below α are linked, and byte-identical files are always linked.
4. **The same answer everywhere.** The browser engine is a line-by-line port of the Python reference. It reproduces Pillow's bilinear resampling, SciPy's Gaussian filter and rotation, Python's round-half-even crops and float16 rounding. On the demo split, both flag the same 29 of 75 test images, and [`apps/web/tests/parity.test.ts`](apps/web/tests/parity.test.ts) checks features, scores and p-values against the Python output.

AugLeak can miss copies and link unrelated images. The threshold is nominal. Check flagged pairs before excluding files and retain source IDs whenever available.

## Command line and API

For datasets too large for a browser tab:

```bash
cd research
pip install -r requirements.txt
python augleak_cli.py test path/to/train path/to/test --out report/   # which test images have a potential training match?
python augleak_cli.py scan path/to/data --out report/                 # copy groups inside one release
python augleak_cli.py split path/to/data --test-frac 0.2 --out split/ # a group-aware split
```

A free HTTP API is available for pipelines. Sign in on the site, create a key, then call `POST /api/v1/compare`, `POST /api/v1/features` or `GET /api/v1/exposure`. Keys are stored hashed and peppered, with per-minute limits and monthly quotas. See the [docs](https://augleak.vercel.app/docs).

## Tech stack

| Area | What's used |
|---|---|
| **Frontend** | Next.js 16 (App Router, React Server Components, Turbopack), React 19, TypeScript, Tailwind CSS 4, SVG charts with d3-scale and d3-shape, Instrument Sans and JetBrains Mono variable fonts |
| **In-browser engine** | Module Web Workers (one per core) for decoding, features and scoring, plus a separate statistics worker; createImageBitmap and OffscreenCanvas; SHA-256 via Web Crypto; JSZip; folder picker and drag-and-drop; IndexedDB history |
| **App platform** | Installable PWA: web app manifest with shortcuts, offline service worker, native install prompt on Chromium, guided install on Safari. Open Graph images, sitemap and structured data |
| **Backend** | Next.js route handlers, sharp, better-auth (Google and email sign-in), Drizzle ORM, PostgreSQL (Neon in production, PGlite locally), Zod, rate limiting in memory or on Upstash |
| **Security** | Nonce-based Content-Security-Policy with `strict-dynamic`, HSTS, Permissions-Policy, frame-ancestors none, same-origin CSRF guard, CSP violation reporting, upload size and type checks |
| **Quality** | Vitest parity tests against the Python reference; 50 Playwright tests on desktop and mobile (every page for errors and overflow, the demo audit, the calculators, installability, the API); axe accessibility checks (WCAG 2 AA, light and dark); Lighthouse 99–100 |
| **CI and supply chain** | GitHub Actions (lint, type-check, unit, build, end-to-end, Python parity), CodeQL, gitleaks, npm audit, pip-audit, Dependabot |
| **Hosting and analytics** | Vercel; Vercel Web Analytics and Speed Insights (no cookies, no personal data, never touches audited images) |
| **Research code** | Python, NumPy, SciPy, Pillow, PyTorch, timm, OpenCLIP, scikit-learn, Matplotlib; runs on a CPU |

## Repository

```
apps/web/              The web app: pages, components, API routes
  src/lib/engine/      The detector in TypeScript: features, scores, statistics, Web Workers
  src/data/            Experiment results shown on the site (generated)
  public/demo/         Fruits-360 demo split and its reference result
  tests/  e2e/         Parity tests and end-to-end tests
research/              Python detector, command-line tool, experiments and their results
docs/                  Logo and screenshots
.github/               CI, security scanning, Dependabot
```

## Run it locally

```bash
cd apps/web
npm install
cp .env.example .env.local    # works as is: embedded Postgres, sign-in links printed to the console
npm run dev                   # http://localhost:3000
```

Tests:
- **Parity tests:** run `npm test`. Generate their fixtures first with `pip install -r ../../research/requirements.txt && python scripts/make_fixtures.py`.
- **End-to-end tests:** run `npm run build && npm start`, then `npx playwright test`.

To reproduce the experiments, see [research/README.md](research/README.md). To host your own copy for free, see [FREE_HOSTING.md](FREE_HOSTING.md). Security design and reporting are in [SECURITY.md](SECURITY.md).

## Licence

Copyright © 2026 Pranay Agarwal, Department of Computer Science and Engineering, Birla Institute of Technology Mesra, Ranchi. All rights reserved; free for research and education, see [LICENSE](LICENSE). Third-party components and datasets are credited in [NOTICE](NOTICE).
