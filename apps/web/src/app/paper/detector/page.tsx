import type { Metadata } from "next";
import Link from "next/link";
import { Benchmark, Calibration, EditHeatmap, Protocols } from "@/components/paper/Detector";
import { PageTitle } from "@/components/paper/PaperNav";

export const metadata: Metadata = { title: "Detector", description: "How AugLeak finds hidden copies without metadata, how it compares with perceptual hashing, ImageNet and CLIP embeddings, and which evaluation protocol to use.", alternates: { canonical: "/paper/detector" } };

const PARTS = [
  ["Structure view", "Each image becomes a blurred 64 × 64 grey thumbnail, resampled to 32 × 32, inside a centred disc so rotations move nothing in or out; mean-centred and normalised. Filters that rewrite intensities (CLAHE, thresholding, gamma, grayscale) leave this geometry in place."],
  ["Transform search", "The pair score is the best correlation over 28 query transforms: the 8 flips and quarter-turns, rotations by ±15°, ±30° and ±45° of the image and its mirror, and centre and corner crops."],
  ["Hubness correction", "Each score is standardised by the querying image's own scores against other classes, in both directions, and the weaker direction is kept, so a pair only counts if each image singles out the other."],
  ["Label-calibrated null", "The strongest cross-class matches form a reference distribution. It can fail when labels disagree or similar backgrounds recur. We fit a Gumbel distribution and link same-class images when the adjusted tail score falls below α. A 64-bit perceptual hash searched over the 8 flips and turns is a second view, combined by Bonferroni."],
  ["Exact copies", "Byte-identical same-class files are always linked: hubness correction can otherwise bury verbatim copies in a class whose images all look alike, as on a brain-MRI benchmark."],
] as const;

function Block({ id, title, text, children }: { id: string; title: string; text: React.ReactNode; children: React.ReactNode }) {
  return (
    <section id={id} className="scroll-mt-24 border-t border-[var(--line)] py-12">
      <div className="wrap">
        <h2 className="head head-m">{title}</h2>
        <div className="small mt-3 measure text-[16px]">{text}</div>
        <div className="mt-8">{children}</div>
      </div>
    </section>
  );
}

export default function DetectorPage() {
  return (
    <>
      <PageTitle title="Finding copies with no metadata" lede="AugLeak links two images when the evidence that they come from one photograph is strong at a threshold you choose. It needs only the images and their class labels.">
        <div className="mt-6"><Link href="/audit" className="btn btn-ink">Run it on your data</Link></div>
      </PageTitle>
      <section className="border-t border-[var(--line)] py-12">
        <div className="wrap">
          <h2 className="head head-m">How it works</h2>
          <ol className="mt-7 grid gap-px overflow-hidden rounded-md border border-[var(--line)] bg-[var(--line)] md:grid-cols-2 xl:grid-cols-3">
            {PARTS.map(([t, d], i) => (
              <li key={t} className="bg-[var(--sheet)] p-5">
                <p className="head text-[34px] leading-none text-[var(--ink-3)] num">{i + 1}</p>
                <h3 className="head head-s mt-3">{t}</h3>
                <p className="small mt-2">{d}</p>
              </li>
            ))}
          </ol>
          <p className="small mt-5 measure">For N images the structure view needs 28·N² inner products of length 732: a few minutes for 13,600 images on two CPU cores, with no GPU.</p>
        </div>
      </section>
      <Block id="benchmark" title="Against known groups" text="Rankings use source identities from file names or the augmentation generator. Leaf-B is the full 13,600-file release. Leaf-B (15 variants) compares pixel views, SSCD and DINOv2 on the same 12,750 processed files. On that cohort the pixel detector scores 0.732 AP, raw cosine scores 0.683 with SSCD and 0.598 with DINOv2. The chart displays calibrated and fused scores.">
        <Benchmark />
      </Block>
      <section className="wrap border-t border-[var(--line)] py-12">
        <h2 className="head head-m">One match or the whole family?</h2>
        <p className="mt-4 measure">We used each of the 850 original brinjal photographs to search 12,750 variants. Both SSCD and DINOv2 found a correct match first for 849 originals. Neither retrieved all 15 siblings in the first 15 results for any original.</p>
        <p className="small mt-4 measure">Mean per-query average precision was 0.852 for SSCD and 0.836 for DINOv2. The gallery stayed fixed across 10,000 paired bootstrap resamples within class.</p>
      </section>
      <Block id="edits" title="Which edits each method catches" text="On Leaf-B, where every copy is named by its edit.">
        <EditHeatmap />
      </Block>
      <Block id="calibration" title="Is α the real error rate?" text="Compare the nominal threshold with the measured fraction of files linked to another source. This rate can exceed the threshold when other classes provide a poor reference for similarity within a class.">
        <Calibration />
      </Block>
      <Block id="protocols" title="Evaluating without metadata" text="Given only images and labels, how close to the oracle split by true group can one get? Recommendation: split by detected groups, choose views by inspecting the release (pixel views for filters and flips, the invariant view for crops), and report the detector's operating point. Nothing replaces the groups the dataset creator knew.">
        <Protocols />
      </Block>
    </>
  );
}
