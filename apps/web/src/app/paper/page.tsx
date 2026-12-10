import type { Metadata } from "next";
import Link from "next/link";
import { CopyButton } from "@/components/paper/CopyButton";
import { PAPER, SITE } from "@/lib/site";

export const metadata: Metadata = { title: "Paper", description: "Copies Across the Split: what a random split of a pre-augmented dataset measures, and how to audit one without metadata.", alternates: { canonical: "/paper" } };

const BIB = `@misc{agarwal2026augleak,
  author = {Agarwal, Pranay},
  title  = {Copies Across the Split: Pre-Augmented Datasets Silently Corrupt Test Accuracy, and How to Audit Them Without Metadata},
  year   = {2026},
  note   = {Manuscript. Code: ${SITE.github}}
}`;

const PARTS = [
  { href: "/paper/theory", title: "Theory", text: "Why a random split of a pre-augmented release is almost all exposure, why pairwise de-duplication cannot remove it, and what the reported number really weighs. Three propositions, each with a calculator." },
  { href: "/paper/results", title: "Results", text: "How far the reported accuracy moves, in both directions, across edit strength, copies per photograph, data size, classifier and backbone, including a CLIP foundation model and fine-tuning." },
  { href: "/paper/detector", title: "Detector", text: "AugLeak against perceptual hashing, ImageNet, invariant and CLIP embeddings on releases with known groups, its calibration, and which evaluation protocol to use without metadata." },
  { href: "/datasets", title: "Dataset audits", text: "Seven public collections: brain MRI, PlantDoc, COVID-19 radiographs, Fruits-360, CIFAR-10 and two leaf-disease releases, with example pairs and how each finding was checked." },
];

export default function PaperPage() {
  return (
    <article className="wrap pt-10 pb-6 sm:pt-14">
      <div className="grid gap-12 lg:grid-cols-[minmax(0,1fr)_320px]">
        <div className="min-w-0">
          <h1 className="head head-l">{PAPER.title}</h1>
          <p className="mt-5 text-[17px] font-semibold">{PAPER.author}</p>
          <p className="small">{PAPER.affiliation}</p>
          <p className="tiny mt-2">{PAPER.status}</p>

          <h2 className="head head-m mt-12">Abstract</h2>
          <p className="mt-4 text-[17.5px] leading-[1.7] measure">{PAPER.abstract}</p>

          <h2 className="head head-m mt-12">The paper in four parts</h2>
          <ul className="mt-5 grid gap-px overflow-hidden rounded-md border border-[var(--line)] bg-[var(--line)] sm:grid-cols-2">
            {PARTS.map((p) => (
              <li key={p.href} className="bg-[var(--sheet)]">
                <Link href={p.href} className="block h-full p-5 hover:bg-[var(--table)]">
                  <h3 className="head head-s">{p.title}</h3>
                  <p className="small mt-2">{p.text}</p>
                </Link>
              </li>
            ))}
          </ul>

          <h2 className="head head-m mt-12">What is new, and what is not</h2>
          <div className="prose-site mt-4 measure">
            <p>That augmenting a dataset before splitting it inflates scores is known, and exact duplicates in public brain-MRI benchmarks were reported concurrently by Vangala et al. (2026), with the same 22.3% byte-identical share this study measures. The paper&apos;s contributions are the exposure and fragmentation results, the measurement of an error that can take either sign, the finding that inflation is carried by close copies, and a detector whose operating point is an error rate rather than a threshold.</p>
            <p><strong>Limits.</strong> Heads are mostly linear probes and nearest neighbours on frozen backbones, including a CLIP ViT-B/32, plus a fine-tuning study of convolutional networks; the controlled benchmarks use 32-pixel (CIFAR-Aug) and 160-pixel (PlantDoc-Aug) images. The detector&apos;s false-link rate is approximate and depends on its views and on the number of classes. No detector tested recovers complete groups, and Corollary 1 shows why that matters: the inflation a detected-group split leaves grows with the share of test images in fragmented groups. Audit pairs were judged blind by one author, and only top-ranked candidates were inspected, so confirmed counts are lower bounds.</p>
          </div>
        </div>

        <aside className="grid min-w-0 grid-cols-[minmax(0,1fr)] content-start gap-5">
          <div className="sheet p-5">
            <h2 className="text-[16px] font-semibold">Cite</h2>
            <pre className="code mt-3 text-[12px] whitespace-pre-wrap [overflow-wrap:anywhere]">{BIB}</pre>
            <div className="mt-3"><CopyButton text={BIB} label="Copy BibTeX" /></div>
          </div>
          <div className="sheet p-5">
            <h2 className="text-[16px] font-semibold">Code and data</h2>
            <p className="small mt-2">Every experiment, result file and inspected pair is in the repository. All experiments run on two CPU cores; the code regenerates every number in the paper.</p>
            <a className="btn btn-line btn-sm mt-4" href={`${SITE.github}/tree/main/research`} target="_blank" rel="noreferrer">Research code on GitHub</a>
          </div>
        </aside>
      </div>
    </article>
  );
}
