import type { Metadata } from "next";
import { SITE } from "@/lib/site";
import Explorer from "./Explorer";

export const metadata: Metadata = {
  title: "Adaptive verification",
  description: "Try two exact audits where a tie rule changes how many source records you need to check.",
  alternates: { canonical: "/paper/verification" },
};

export default function Verification() {
  return <article className="wrap py-12">
    <div className="mx-auto max-w-[960px]">
      <p className="font-mono text-xs uppercase tracking-widest text-[var(--train)]">Model selection / Interactive experiment</p>
      <h1 className="head head-l mt-4">When can you skip a check?</h1>
      <p className="lede mt-4">Three models, eight records and one potentially wrong reply. Choose which model wins a tie, then follow the audit one record at a time.</p>
      <p className="measure mt-5">A batch fixes the records up front. An adaptive audit uses each reply to choose the next record. Both must give the correct answer whenever they name a model. We require both tie rules to finish on exactly the same set of cases, with the same correct answers. They can still disagree on other cases that the auditor has to rule out.</p>
      <Explorer />
      <h2 className="head head-m mt-12">How often did the saving change?</h2>
      <p className="measure mt-4">We enumerated all 1,287 unordered collections of eight informative rows for three labelled models. In 94, promoting the model with the highest pooled score changed the order and at least two winners remained among the mandatory cases.</p>
      <dl className="mt-6 grid grid-cols-3 gap-3 border-y border-[var(--line)] py-5">
        {[[87,"Neither order saved checks"],[3,"Promotion removed a saving"],[4,"Promotion created a saving"]].map(([n,t]) =>
          <div key={n}><dt className="font-mono text-3xl font-bold">{n}</dt><dd className="small mt-2">{t}</dd></div>)}
      </dl>
      <p className="measure mt-5">Each score pattern counts once. These counts describe a finite set of constructed problems. They do not estimate how often a production audit saves work.</p>
      <h2 className="head head-m mt-12">What happened with recorded predictions?</h2>
      <p className="measure mt-4">We replayed 222 choices from six archives. A greedy audit could check 10% of the sources and had to tolerate one wrong answer in any position. With query ties broken by row order, it verified 38 choices under fixed model priority and 41 when the pooled winner came first. The first camera archive supplied 38 in each total.</p>
      <p className="measure mt-4">Even tailoring a separate audit to each recorded truth could cover only 66 and 77 choices respectively under the same safety test. Those are hindsight limits. A curator who lacks the source records cannot use them as a search policy.</p>
      <p className="measure mt-4">On seven bike-sharing quarters, prioritising wider disagreements added no completions. A calendar model predicted the positive class on all 640 days, of which 617 were positive. Using a historical threshold for the same hour reduced the count to 498. Both schedules then finished four quarters under either rule.</p>
      <div className="mt-8 flex flex-wrap gap-3">
        <a className="btn btn-primary" href={SITE.github+"/tree/main/research/verification"}>Inspect the solver</a>
        <a className="btn btn-line" href="/verification-profiles.csv" download>Download all patterns · CSV</a>
        <a className="btn btn-line" href="/verification-summary.csv" download>Archive results · CSV</a>
      </div>
    </div>
  </article>;
}
