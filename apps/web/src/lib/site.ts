/** Single source of truth for brand, links and the paper facts quoted on the site. */
export const SITE = {
  name: "AugLeak",
  tagline: "Find the test images your model has already seen",
  description:
    "AugLeak audits image datasets for augmented copies that cross the train/test split: flips, rotations, crops, filters, repeat shots and exact duplicates, found using pixels and class labels at a threshold you choose. It runs on your device; your images are never uploaded.",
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
  title: "Copies Across the Split: Measuring Exposure and Accuracy on Pre-Augmented Image Datasets",
  author: "Pranay Agarwal",
  affiliation: "Department of Computer Science and Engineering, Birla Institute of Technology Mesra, Ranchi, India",
  year: 2026,
  status: "Research manuscript · experimental results and code available",
  abstract:
    "On a random split of CIFAR photographs released in eight versions, a fully fine-tuned CLIP ViT-B/32 scores 98.85%. The same models average 87.03% on 3,000 held-out photographs. AugLeak measures how well pixel and learned descriptors recover the original photographs from their copies. On medium edits, SSCD reaches 0.914 average precision using cosine similarity. Combining it with pixel views gives 0.913, but only 41.2% of source groups are recovered exactly at a nominal threshold of 0.001. On 12,750 brinjal variants, the pixel detector reaches 0.732 average precision. The study reports which files were evaluated, whether an entire source stayed together and how far the reported accuracy moved.",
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
    headline: "32%", headlineText: "of test images match training files when single-rater judgements are included",
    findings: [
      "88 of the 394 test images (22%), all labelled no tumour, are byte-identical to training images.",
      "AugLeak flags 200 test images (51%) at α = 10⁻²; the judging author found that all 40 top-ranked non-identical pairs show the same MRI slice. The 32% figure includes these visual judgements. Byte identity alone accounts for 22.3%.",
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
    source: "IEEE DataPort (ridge gourd) and Mendeley Data v2 (brinjal)", url: "https://doi.org/10.17632/c39p3k87g2.2",
    licence: "CC BY 4.0 (both releases)", split: "Released with 15–16 versions per photograph", size: "9,000 and 13,600 images · 3 classes each",
    headline: "56/60", headlineText: "top ridge-gourd cross-source pairs join nearby source numbers",
    findings: [
      "Pranay Agarwal contributed to both datasets. Nearby source numbers may indicate repeat photography. Brinjal v2 keeps all versions of each source in its published split. The random splits here are experimental.",
      "AugLeak links 113 of Leaf-A's 600 and 117 of Leaf-B's 850 sources to another source at α = 10⁻².",
      "In each release one source photograph appears, with all its copies, under two different classes.",
    ],
    verified: "The releases\u2019 own file numbering (56/60 and 55/60 pairs at most 5 numbers apart)",
    examples: false,
  },
];
