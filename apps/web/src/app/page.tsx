import Link from "next/link";
import { ContactSheet } from "@/components/home/ContactSheet";
import { PairedExposure } from "@/components/paper/PairedExposure";
import { HomeInflation } from "@/components/home/HomeInflation";
import { AUDITS, PAPER } from "@/lib/site";

const STEPS = [
  ["Structure view", "A blurred grey thumbnail inside a centred disc. It survives recolouring, CLAHE, thresholding and gamma, which fool ImageNet and CLIP embeddings."],
  ["Transform search", "Each image is matched against flips, quarter-turns, rotations up to 45° and crops of the other, so geometric copies line up."],
  ["Hubness correction", "Dark or low-texture images resemble everything. A pair only counts if each image singles out the other."],
  ["A null built from labels", "The best matches across classes give a reference for unusually similar images. Label errors or repeated backgrounds can make this reference unreliable."],
] as const;

export default function Home() {
  return (
    <>
      <section className="wrap grid gap-10 pt-10 pb-16 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)] lg:items-center lg:gap-14 lg:pt-16">
        <div>
          <h1 className="head head-xl">Your test set has seen training before.</h1>
          <p className="lede mt-6">
            Many public image datasets ship every photograph with flipped, rotated and filtered copies. Split one at random and copies land on both sides, and the model may recognise the photograph. AugLeak uses pixels and class labels to find likely matches on your device.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link href="/audit" className="btn btn-ink">Audit your dataset</Link>
            <Link href="/audit?demo=1" className="btn btn-line">Run the demo on Fruits-360</Link>
          </div>
          <p className="tiny mt-5">No upload, no account. Works on phones and computers, and installs like an app.</p>
        </div>
        <ContactSheet />
      </section>

      <section className="border-y border-[var(--line)] bg-[var(--sheet)]">
        <div className="wrap grid gap-10 py-16 lg:grid-cols-[minmax(0,0.75fr)_minmax(0,1.25fr)] lg:gap-14">
          <div>
            <h2 className="head head-l">The reported number can be wrong in either direction.</h2>
            <p className="lede mt-5">
              On CIFAR-Aug with medium edits, a fully fine-tuned CLIP ViT-B/32 averaged 98.85% on a random image split and 87.03% on held-out photographs. With heavy edits, distorted test copies can be harder to classify than the original photos.
            </p>
            <Link href="/paper/results" className="btn btn-line mt-7">Explore every result</Link>
            <p className="small mt-5"><Link href="/paper/results#transfer" className="underline underline-offset-4">Compare five new datasets</Link> and see what changed when we fine-tuned a 22-million-parameter transformer.</p>
          </div>
          <HomeInflation />
        </div>
      </section>

      <PairedExposure />

      <section className="wrap py-16">
        <div className="grid gap-10 lg:grid-cols-[minmax(0,0.75fr)_minmax(0,1.25fr)] lg:gap-14">
          <div>
            <h2 className="head head-l">How AugLeak finds a copy</h2>
            <p className="lede mt-5">Four steps run on every pair of same-class images. A fitted reference distribution turns similarity scores into candidate links. Review the pairs before using the groups.</p>
            <Link href="/paper/detector" className="btn btn-line mt-7">How the detector is tested</Link>
          </div>
          <ol className="grid gap-px overflow-hidden rounded-md border border-[var(--line)] bg-[var(--line)] sm:grid-cols-2">
            {STEPS.map(([t, d], i) => (
              <li key={t} className="bg-[var(--sheet)] p-5">
                <p className="head text-[40px] leading-none text-[var(--ink-3)] num">{i + 1}</p>
                <h3 className="head head-s mt-3">{t}</h3>
                <p className="small mt-2">{d}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="border-y border-[var(--line)] bg-[var(--sheet)]">
        <div className="wrap py-16">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <h2 className="head head-l max-w-[18ch]">What it found in public datasets</h2>
            <Link href="/datasets" className="btn btn-line">All dataset audits</Link>
          </div>
          <ul className="mt-10 divide-y divide-[var(--line)] border-y border-[var(--line)]">
            {AUDITS.map((a) => (
              <li key={a.id}>
                <Link href={`/datasets#${a.id}`} className="group grid gap-x-8 gap-y-1 py-5 md:grid-cols-[180px_150px_minmax(0,1fr)_auto] md:items-baseline">
                  <span className="text-[17px] font-semibold">{a.short}</span>
                  <span className="head text-[34px] leading-none text-[var(--mark)] num">{a.headline}</span>
                  <span className="muted">{a.headlineText}</span>
                  <span className="tiny group-hover:text-[var(--ink)]">{a.verified}</span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="wrap grid gap-8 py-16 lg:grid-cols-2 lg:gap-14">
        <div>
          <h2 className="head head-l">Your images never leave your device</h2>
          <p className="lede mt-5">
            The detector runs in background workers in your browser. Nothing is uploaded, so it is safe for medical and private datasets, and once the app is installed it works offline.
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link href="/install" className="btn btn-ink">Install AugLeak</Link>
            <Link href="/docs" className="btn btn-line">Command line and API</Link>
          </div>
        </div>
        <div className="sheet p-6">
          <p className="tiny">Research</p>
          <h2 className="head head-m mt-2">{PAPER.title}</h2>
          <p className="small mt-3">{PAPER.status}</p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link href="/paper" className="btn btn-line btn-sm">Explore the experiments</Link>
            <Link href="/paper/theory" className="btn btn-line btn-sm">Try the theory</Link>
          </div>
        </div>
      </section>
    </>
  );
}
