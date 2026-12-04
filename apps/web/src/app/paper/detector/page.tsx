import type { Metadata } from "next";
import Link from "next/link";
import { Benchmark, Calibration, EditHeatmap, Protocols } from "@/components/paper/Detector";
import { PageTitle } from "@/components/paper/PaperNav";

export const metadata: Metadata = { title: "Detector", description: "How AugLeak finds hidden copies without metadata, how it compares with perceptual hashing, ImageNet and CLIP embeddings, and which evaluation protocol to use.", alternates: { canonical: "/paper/detector" } };

const PARTS = [
  ["Structure view", "Each image becomes a blurred 64 × 64 grey thumbnail, resampled to 32 × 32, inside a centred disc so rotations move nothing in or out; mean-centred and normalised. Filters that rewrite intensities (CLAHE, thresholding, gamma, grayscale) leave this geometry in place."],
  ["Transform search", "The pair score is the best correlation over 28 query transforms: the 8 flips and quarter-turns, rotations by ±15°, ±30° and ±45° of the image and its mirror, and centre and corner crops."],
  ["Hubness correction", "Each score is standardised by the querying image's own scores against other classes, in both directions, and the weaker direction is kept, so a pair only counts if each image singles out the other."],
  ["Label-calibrated null", "An edited copy never changes class, so each image's best other-class match is a draw of the strongest unrelated match. A Gumbel fit to those maxima turns any score into a p-value; two same-class images are linked when p < α. A 64-bit perceptual hash searched over the 8 flips and turns is a second view, combined by Bonferroni."],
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
      <PageTitle title="Finding copies with no metadata" lede="AugLeak links two images when the evidence that they come from one photograph is strong at an error rate you choose. It needs only the images and their class labels.">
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
      <Block id="benchmark" title="Against known groups" text="Two leaf releases whose file names reveal the groups, and a 500-photograph, ten-class CIFAR-Aug subset at three edit strengths. Every method is turned into links the same way, so the comparison isolates the similarity. AugLeak has the highest average precision on both real releases; ImageNet embeddings are the weakest. A CLIP embedding is a poor copy detector too: it groups images by what they show, not by which photograph they came from.">
        <Benchmark />
      </Block>
      <Block id="edits" title="Which edits each method catches" text="On Leaf-B, where every copy is named by its edit.">
        <EditHeatmap />
      </Block>
      <Block id="calibration" title="Is α the real error rate?" text="Approximately. The null needs enough classes: with only two or three classes, read α as a lower bound on the false-link rate.">
        <Calibration />
      </Block>
      <Block id="protocols" title="Evaluating without metadata" text="Given only images and labels, how close to the oracle split by true group can one get? Recommendation: split by detected groups, choose views by inspecting the release (pixel views for filters and flips, the invariant view for crops), and report the detector's operating point. Nothing replaces the groups the dataset creator knew.">
        <Protocols />
      </Block>
    </>
  );
}
