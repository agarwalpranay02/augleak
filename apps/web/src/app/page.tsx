import { ObjectStudy } from "@/components/paper/ObjectStudy";
import { ExposureLab } from "@/components/paper/ExposureLab";
import Link from "next/link";
import { ContactSheet } from "@/components/home/ContactSheet";
import { PairedExposure } from "@/components/paper/PairedExposure";
import { HomeInflation } from "@/components/home/HomeInflation";
import { AUDITS, PAPER } from "@/lib/site";

const STEPS = [
  ["Structure view", "A blurred grey thumbnail inside a centred disc. It can retain leaf structure after recolouring, thresholding or contrast changes."],
  ["Transform search", "Each image is matched against flips, quarter-turns, rotations up to 45Â° and crops of the other, so geometric copies line up."],
  ["Hubness correction", "Dark or low-texture images resemble everything. A pair only counts if each image singles out the other."],
  ["A null built from labels", "The best matches across classes give a reference for unusually similar images. Label errors or repeated backgrounds can make this reference unreliable."],
] as const;

export default function Home() {
  return (
    <>
      <section className="wrap grid gap-10 pt-10 pb-16 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)] lg:items-center lg:gap-14 lg:pt-16">
        <div>
          <div className="mb-5 flex items-center gap-2 text-sm font-semibold text-[var(--train)]">
            <svg aria-hidden="true" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="4" y="10" width="16" height="12" rx="3"/><path d="M7 10V7a5 5 0 0 1 10 0v3M12 14v4"/></svg>
            Private, in-browser image audit
          </div>
          <h1 className="head head-xl">Find the copies hiding in your <span className="text-[var(--train)]">test set.</span></h1>
          <p className="lede mt-5">
            A crop or a flip can put the same photo in training and testing. AugLeak compares pixels and class labels, then shows you which pairs to review before you trust the score.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link href="/audit" className="btn btn-ink">Audit your dataset</Link>
            <Link href="/audit?demo=1" className="btn btn-line">Try the Fruits-360 demo</Link>
          </div>
          <p className="tiny mt-5">Your images stay on this device. No account required.</p>
        </div>
        <ContactSheet />
      </section>

      <section className="border-y border-[var(--line)] bg-[var(--sheet)]">
        <div className="wrap grid gap-10 py-16 lg:grid-cols-[minmax(0,0.75fr)_minmax(0,1.25fr)] lg:gap-14">
          <div>
            <h2 className="head head-l">How much can a split change accuracy?</h2>
            <p className="lede mt-5">
              On CIFAR-Aug with medium edits, a fully fine-tuned CLIP ViT-B/32 averaged 98.85% on a random image split and 87.03% on held-out photographs. With heavy edits, distorted test copies can be harder to classify than the original photos.
            </p>
            <Link href="/paper/results" className="btn btn-line mt-7">Explore the results</Link>
            <p className="small mt-5"><Link href="/paper/verification" className="underline underline-offset-4">Try an eight-record verification audit</Link> and see when a tie rule changes the work.</p>
            <p className="small mt-5"><Link href="/paper/results#cameras" className="underline underline-offset-4">Compare two camera-trap studies</Link> and see what changes when the test cameras are in new locations.</p>
          </div>
          <HomeInflation />
        </div>
      </section>

      <ObjectStudy />
      <ExposureLab />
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
