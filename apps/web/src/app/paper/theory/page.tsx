import type { Metadata } from "next";
import { DecompCalc, ExposureCalc, FragCalc } from "@/components/paper/Theory";
import { PageTitle } from "@/components/paper/PaperNav";

export const metadata: Metadata = { title: "Theory", description: "Exposure, what the reported accuracy weighs, and why pairwise de-duplication does not remove leakage: three propositions with calculators.", alternates: { canonical: "/paper/theory" } };

function Prop({ n, title, statement, children }: { n: number; title: string; statement: React.ReactNode; children: React.ReactNode }) {
  return (
    <section className="border-t border-[var(--line)] py-12" aria-labelledby={`p${n}`}>
      <div className="wrap">
        <p className="small font-semibold">Proposition {n}</p>
        <h2 id={`p${n}`} className="head head-m mt-1">{title}</h2>
        <div className="small mt-3 measure text-[16px]">{statement}</div>
        <div className="mt-8">{children}</div>
      </div>
    </section>
  );
}

export default function TheoryPage() {
  return (
    <>
      <PageTitle title="Why a random split measures almost nothing" lede="A pre-augmented release has N images made from G photographs, each released in k versions. A user draws a random split with a share ρ held out for testing. Three short results follow; the proofs are a few lines each and are in the paper." />
      <Prop n={1} title="Exposure is almost total"
        statement={<>For a test image whose photograph has k versions, the probability that at least one other version is in training is q = 1 − C(N−k, n) / C(N−1, n) ≈ 1 − ρ<sup>k−1</sup>. At k = 4 and ρ = 20% that is 99.2%; at k = 16 every test image but a fraction 3 × 10<sup>−11</sup> is exposed. In every experiment the measured share matched this formula.</>}>
        <ExposureCalc />
      </Prop>
      <Prop n={2} title="What the reported number weighs"
        statement={<>Let a<sub>L</sub> and a<sub>U</sub> be the accuracies on exposed and unexposed test images. Then the reported accuracy is exactly q·a<sub>L</sub> + (1 − q)·a<sub>U</sub>, and its sensitivity to the accuracy on new photographs is 1 − q ≈ ρ<sup>k−1</sup>. For k ≥ 4 it is, to within a percent, an accuracy on images the model has seen in another guise.</>}>
        <DecompCalc />
      </Prop>
      <Prop n={3} title="Splitting by detected groups needs complete groups"
        statement={<>If a detector cuts one photograph&apos;s versions into m pieces and a group-aware split independently sends each piece to the test set with probability ρ, every test member of that group is still exposed with probability 1 − ρ<sup>m−1</sup>. A detector that finds 87.5% of the copy pairs but leaves one version on its own (m = 2) still exposes it with probability 0.8.</>}>
        <FragCalc />
      </Prop>
      <section className="border-t border-[var(--line)] py-12">
        <div className="wrap measure">
          <h2 className="head head-m">Exposure is not the same as exploitation</h2>
          <p className="lede mt-4">Under a fixed unexposed reference, the exposure term is q(a<sub>L</sub> − a<sub>U</sub>): an exposed copy only inflates the score if the model can use it. Experiments show the inflation comes from copies that sit close to the test image in the model&apos;s own representation, so a detector that finds those, without finding every copy, already removes most of it.</p>
        </div>
      </section>
    </>
  );
}
