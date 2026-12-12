import type { Metadata } from "next";
import Link from "next/link";
import { CopyButton } from "@/components/paper/CopyButton";
import { PAPER, SITE } from "@/lib/site";

export const metadata: Metadata = { title: "Paper", description: "Copies Across the Split: what a random split of a pre-augmented dataset measures, and how to audit one without metadata.", alternates: { canonical: "/paper" } };

const BIB = `@misc{agarwal2026augleak,
  author = {Agarwal, Pranay},
  title  = {Copies Across the Split: When Augmented Images Change Which Classifier Wins},
  year   = {2026},
  note   = {Manuscript. Code: ${SITE.github}}
}`;

const PARTS = [
  { href: "/paper/theory", title: "Theory", text: "Why a random split of a pre-augmented release is almost all exposure, why pairwise de-duplication cannot remove it, and what the reported number really weighs. Three propositions, each with a calculator." },
  { href: "/paper/results", title: "Results", text: "How far the reported accuracy moves, in both directions, across edit strength, copies per photograph, data size, classifier and backbone, including a CLIP foundation model and fine-tuning." },
  { href: "/paper/detector", title: "Detector", text: "AugLeak against perceptual hashing, ImageNet, CLIP, SSCD and DINOv2 descriptors on releases with known groups, its calibration, and which evaluation protocol to use without metadata." },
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

          <h2 className="head head-m mt-12">What happens when only training changes?</h2>
          <p className="mt-4 measure">A replication used 18,000 additional CIFAR files, including 3,000 fixed queries. When every query had an edited sibling in training, SSCD overtook DINOv2 in all ten panels with one neighbour. With five neighbours, DINOv2 kept its lead.</p>
          <p className="mt-4 measure"><a className="underline" href="/paper/results#selection">Test the cost of choosing the wrong classifier</a> on separate photographs, with and without copy filtering.</p>
          <Link className="btn btn-line mt-5" href="/paper/results#replication">Explore the replication</Link>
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
            <p>That augmenting a dataset before splitting it inflates scores is known, and exact duplicates in public brain-MRI benchmarks were reported concurrently by Vangala et al. (2026), with the same 22.3% byte-identical share this study measures. The paper&apos;s contributions are the exposure and fragmentation results, the measurement of an error that can take either sign, the finding that inflation is carried by close copies, and a comparison of pair rankings with whole-source recovery at a specified threshold.</p>
            <p><strong>Limits.</strong> The three transformer seeds share a fixed external test set. Group recovery depends on the edits: pixel views fused with SSCD recover every source exactly under weak CIFAR edits at α = 0.0001, and none under strong edits. Visual audit counts come from one recorded rater.</p>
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
            <p className="small mt-2">Every experiment, result file and inspected pair is in the repository. The research package includes the RTX 3050 runs, a matched pixel baseline and scripts to regenerate the numerical tables.</p>
            <a className="btn btn-line btn-sm mt-4" href={`${SITE.github}/tree/main/research`} target="_blank" rel="noreferrer">Research code on GitHub</a>
          </div>
        </aside>
      </div>
    </article>
  );
}
