import type { Metadata } from "next";
import Link from "next/link";
import { PAPER, SITE } from "@/lib/site";

export const metadata: Metadata = { title: "Research", description: "Explore image leakage, compare split strategies and inspect the public evaluation code.", alternates: { canonical: "/paper" } };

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
          <p className="lede mt-5">Keep the test photos fixed and change which copies the classifier sees during training. Compare the results across datasets and prediction rules.</p>

          <h2 className="head head-m mt-12">Can a tie rule save a check?</h2>
          <p className="mt-4 measure">Try two eight-record audits. In one, keeping the pooled winner breaks a saving. In the other, it creates one. Both rules must answer exactly the same cases.</p>
          <Link className="btn btn-primary mt-5" href="/paper/verification">Try adaptive verification</Link>
          <h2 className="head head-m mt-12">New camera, new test</h2>
          <p className="mt-4 measure">On iWildCam, overlapping bursts lifted the best validation score by 10.73 points. The model choice cost just 0.21 points on new events. We then balanced species at 60 Serengeti sites and held out half the sites.</p>
          <Link className="btn btn-line mt-5" href="/paper/results#cameras">Compare both camera studies</Link>
          <h2 className="head head-m mt-12">Does a higher validation score lead to a better choice?</h2>
          <p className="mt-4 measure">We trained 75 ResNet-18 models on different views of 80 objects. In the first comparison, overlap raised validation scores by 13.22 points, while the chosen models lost 0.55 points on new objects.</p>
          <Link className="btn btn-line mt-5" href="/paper/results#objects">Compare all five folds</Link>
          <h2 className="head head-m mt-12">What happens when only training changes?</h2>
          <p className="mt-4 measure">A replication used 18,000 additional CIFAR files, including 3,000 fixed queries. When every query had an edited sibling in training, SSCD overtook DINOv2 in all ten panels with one neighbour. With five neighbours, DINOv2 kept its lead.</p>
          <p className="mt-4 measure"><Link className="underline" href="/paper/results#selection">Test the cost of choosing the wrong classifier</Link> on separate photographs, with and without copy filtering.</p>
          <p className="mt-4 measure">We also tested 3,000 EuroSAT satellite tiles under the same one-neighbour intervention. Without copies, SSCD led by 9.43 points. With an edited copy for every query, SSCD led by 18.57 points.</p>
          <Link className="btn btn-line mt-5" href="/paper/results#replication">Compare both datasets</Link>
          <Link className="btn btn-line mt-5" href="/paper/results#crossover">Compare model choices</Link>
          <p className="mt-6 measure"><Link className="underline" href="/paper/results#exposure">Vary the share of validation copies</Link> to see how model selection changes on CIFAR-10. We tested five more datasets and fine-tuned all 12 blocks of DINOv2 ViT-S/14 on Flowers and SVHN. <Link className="underline" href="/paper/results#transfer">Compare all three model families</Link>.</p>
          <h2 className="head head-m mt-12">Explore the evidence</h2>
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

          <h2 className="head head-m mt-12">Reading the results</h2>
          <p className="small mt-4 measure">The browser auditor uses pixels. The Python comparisons also use learned features. A flag is a reason to inspect an image. It cannot establish that two patients, plants or acquisition sessions are the same.</p>
        </div>
        <aside className="grid min-w-0 grid-cols-[minmax(0,1fr)] content-start gap-5">
          <div className="sheet p-5">
            <h2 className="text-[16px] font-semibold">Try it locally</h2>
            <p className="small mt-2">Open the sample split and inspect the matches.</p>
            <Link className="btn btn-line btn-sm mt-4" href="/audit?demo=1">Open sample audit</Link>
          </div>
          <div className="sheet p-5">
            <h2 className="text-[16px] font-semibold">Code and data</h2>
            <p className="small mt-2">Reproduce the benchmark tables from saved measurements or run the experiments locally.</p>
            <a className="btn btn-line btn-sm mt-4" href={`${SITE.github}/tree/main/research`} target="_blank" rel="noreferrer">Research code on GitHub</a>
          </div>
        </aside>
      </div>
    </article>
  );
}
