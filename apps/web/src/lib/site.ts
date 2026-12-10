/** Single source of truth for brand, links and the paper facts quoted on the site. */
export const SITE = {
  name: "AugLeak",
  tagline: "Find the test images your model has already seen",
  description:
    "AugLeak audits image datasets for augmented copies that cross the train/test split: flips, rotations, crops, filters, repeat shots and exact duplicates, found from the pixels alone at a false-link rate you choose. It runs on your device; your images are never uploaded.",
  url: process.env.NEXT_PUBLIC_SITE_URL ?? "https://augleak.vercel.app",
  github: "https://github.com/agarwalpranay02/augleak",
  issues: "https://github.com/agarwalpranay02/augleak/issues",
  founder: "Pranay Agarwal",
  founderUrl: "https://pranay-agarwal.vercel.app",
  founderGithub: "https://github.com/agarwalpranay02",
  email: process.env.NEXT_PUBLIC_CONTACT_EMAIL ?? "",
  version: "1.0",
} as const;

/** Primary navigation. `tab` marks the four entries of the phone tab bar. */
export const NAV = [
  { href: "/audit", label: "Audit", tab: true },
  { href: "/inspect", label: "Inspect", tab: true },
  { href: "/paper", label: "Paper", tab: true },
  { href: "/datasets", label: "Datasets", tab: false },
  { href: "/docs", label: "Docs", tab: false },
  { href: "/install", label: "Install", tab: true },
] as const;

export const PAPER_NAV = [
  { href: "/paper", label: "Overview" },
  { href: "/paper/theory", label: "Theory" },
  { href: "/paper/results", label: "Results" },
  { href: "/paper/detector", label: "Detector" },
  { href: "/datasets", label: "Dataset audits" },
] as const;

export const PAPER = {
  title: "Copies Across the Split: Pre-Augmented Datasets Silently Corrupt Test Accuracy, and How to Audit Them Without Metadata",
  author: "Pranay Agarwal",
  affiliation: "Department of Computer Science and Engineering, Birla Institute of Technology Mesra, Ranchi, India",
  year: 2026,
  status: "Manuscript under submission. A preprint link will be added here.",
  abstract:
    "Many public image datasets are released already augmented: each photograph is shipped together with rotated, flipped, recoloured and filtered copies, and nothing records which files belong together. We study what a random train/test split of such a release measures. If each photograph appears in k versions and a fraction ρ of the images is held out, a test image has a version in training with probability ≈ 1 − ρ^(k−1) (99.2% at k = 4), so the reported accuracy is almost entirely an accuracy on photographs the model has seen. On a controlled release built from CIFAR-10, where fresh photographs give the truth, a random split overstates accuracy by up to 38 points, and with strong edits it understates it, because the test images are distorted; a frozen CLIP ViT-B/32 trained on 400 million images shows the same pattern. We prove that splitting by detected near-duplicate groups leaves test images exposed unless groups are recovered completely, since a group cut into m pieces still leaks with probability 1 − ρ^(m−1); yet inflation is concentrated on test images whose closest training copy is close in the model's own representation, so incomplete groups can still remove most of it. We introduce AugLeak, a metadata-free detector of hidden copies with an approximately calibrated error rate, built from a filter-robust structure view, transform search, hubness correction and an extreme-value null derived from class labels. On two real releases with known groups it has the highest average precision of the methods we tested, and splitting by its groups removes most of the inflation when its views match the edits. An audit of seven public collections finds repeat shots filed as independent photographs, test images duplicated in training (some under another label), radiographs filed under two patient identifiers, and a brain-MRI benchmark in which at least 32% of test images are copies of training images.",
} as const;

export interface Audit {
  id: string; name: string; short: string; source: string; url: string; licence: string; split: string; size: string;
  headline: string; headlineText: string; findings: string[]; verified: string; note?: string; examples: boolean;
}

/** Findings of the public-dataset audits (Section 8 of the paper), worded as in the paper. */
export const AUDITS: Audit[] = [
  {
    id: "brain-mri", name: "Brain Tumor Classification (MRI)", short: "Brain MRI",
    source: "Bhuvaji et al., Kaggle 2020", url: "https://github.com/SartajBhuvaji/Brain-Tumor-Classification-DataSet",
    licence: "CC0 (Kaggle) / MIT", split: "Official Training / Testing folders", size: "2,870 train · 394 test · 4 classes",
    headline: "32%", headlineText: "of the official test set is confirmed to be copies of training images",
    findings: [
      "88 of the 394 test images (22%), all labelled no tumour, are byte-identical to training images.",
      "AugLeak flags 200 test images (51%) at α = 10⁻²; the judging author found that all 40 top-ranked non-identical pairs show the same MRI slice. Flagged is not the same as confirmed: the confirmed share is at least 32%.",
      "A linear probe scores 99% on flagged test images and 60% on the rest (CLIP ViT-B/32: 99% and 57%).",
    ],
    verified: "Byte identity, plus 40 top-ranked pairs inspected blind",
    note: "A concurrent audit (Vangala et al., 2026) reports the same 22.3% byte-identical share. Hubness correction buried three quarters of the verbatim copies inside the near-blank no-tumour class, which is why AugLeak links byte-identical files unconditionally.",
    examples: true,
  },
  {
    id: "plantdoc", name: "PlantDoc", short: "PlantDoc",
    source: "Singh et al., CoDS-COMAD 2020", url: "https://github.com/pratikkayal/PlantDoc-Dataset",
    licence: "CC BY 4.0", split: "Official train / test", size: "2,342 train · 236 test · 28 classes",
    headline: "10.6%", headlineText: "of the official test set is compromised",
    findings: [
      "8 test images (3.4%) are byte-identical to a training image filed under a different label.",
      "Among the 40 top-ranked same-class pairs, 17 more test photographs (7.2%) also appear in training, often re-cropped or re-watermarked.",
      "A linear probe on MobileNetV3 features scores 88% on these 17 and 48% on the rest of the test set (CLIP ViT-B/32: 82% and 55%).",
    ],
    verified: "Byte identity, plus 40 top-ranked pairs inspected blind",
    examples: true,
  },
  {
    id: "covid-cxr", name: "COVID-19 image data collection", short: "COVID-CXR",
    source: "Cohen et al., MELBA 2020", url: "https://github.com/ieee8023/covid-chestxray-dataset",
    licence: "Per image (mostly CC BY, CC BY-NC-SA, CC BY-NC-ND)", split: "Image-level vs. patient-level split", size: "699 frontal radiographs · 424 patients",
    headline: "+5.6", headlineText: "points of accuracy from an image-level split",
    findings: [
      "62.5% of frontal radiographs share a patient with another image.",
      "An image-level split overstates patient-level accuracy by 5.6 points (linear probe, EfficientNet-B0) and 6.2 points with CLIP.",
      "Patient identifiers are not complete groups either: of the 7 top-ranked cross-patient pairs, 5 are one radiograph filed under two patient identifiers (4 pairs of identifiers); for two of these pairs the collection\u2019s own metadata names the same source case.",
    ],
    verified: "Metadata, plus 7 top-ranked cross-patient pairs inspected blind",
    examples: true,
  },
  {
    id: "fruits-360", name: "Fruits-360", short: "Fruits-360",
    source: "Mureșan & Oltean, 2018", url: "https://github.com/Horea94/Fruit-Images-Dataset",
    licence: "MIT", split: "Official Training / Test (15 classes)", size: "7,759 train · 2,600 test",
    headline: "8%", headlineText: "of test images are nearby frames of a training video",
    findings: [
      "AugLeak flags 219 of 2,600 test images at α = 10⁻³.",
      "Every flagged pair comes from the same capture sequence of one rotating fruit, a median of six frames apart.",
      "Here the leak does not change the score: the task is saturated, and a linear probe exceeds 99.9% on flagged and unflagged images alike.",
    ],
    verified: "File names: every flagged pair is the same capture sequence",
    examples: true,
  },
  {
    id: "cifar-10", name: "CIFAR-10", short: "CIFAR-10",
    source: "Krizhevsky, 2009", url: "https://www.cs.toronto.edu/~kriz/cifar.html",
    licence: "No licence stated; research use", split: "Official 50,000 / 10,000", size: "60,000 images · 10 classes",
    headline: "2.7%", headlineText: "of test images flagged at α = 10⁻²",
    findings: [
      "AugLeak flags 274 test images at α = 10⁻² and 118 at α = 10⁻³, against the 3.3% that Barz and Denzler (2020) found with learned retrieval and manual inspection.",
      "52 of the 60 top-ranked pairs are the same photograph: re-crops, recolourings and grayscale copies.",
      "1-NN scores 94.9% on images flagged at α = 10⁻³ and 73.2% on the rest.",
    ],
    verified: "60 top-ranked pairs inspected blind",
    examples: true,
  },
  {
    id: "leaf", name: "Two public leaf-disease releases", short: "Leaf-A, Leaf-B",
    source: "Unnamed during review", url: "",
    licence: "As stated by their creators", split: "Released with 15–16 versions per photograph", size: "9,000 and 13,600 images · 3 classes each",
    headline: "56/60", headlineText: "top cross-source pairs join neighbouring source numbers: repeat shots of one leaf",
    findings: [
      "Distinct source photographs are often the same physical leaf shot again moments later, so even a split by file-name group leaks.",
      "AugLeak links 113 of Leaf-A's 600 and 117 of Leaf-B's 850 sources to another source at α = 10⁻².",
      "In each release one source photograph appears, with all its copies, under two different classes.",
    ],
    verified: "The releases\u2019 own file numbering (56/60 and 55/60 pairs at most 5 numbers apart)",
    examples: false,
  },
];
