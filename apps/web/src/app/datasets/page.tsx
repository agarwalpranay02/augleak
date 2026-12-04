import type { Metadata } from "next";
import { PageTitle } from "@/components/paper/PaperNav";
import { DATA } from "@/data/paper";
import { fmtP } from "@/lib/format";
import { share } from "@/lib/seo";
import { AUDITS, SITE } from "@/lib/site";
import examples from "../../../public/registry/examples.json";

export const metadata: Metadata = share({
  title: "Dataset audits",
  description: "What AugLeak found in the official splits of public image datasets: brain MRI, PlantDoc, COVID-19 radiographs, Fruits-360, CIFAR-10 and two leaf-disease releases.",
  alternates: { canonical: "/datasets" },
});

type Ex = { test: string; train: string; cls: string; p: number; kind: string };

export default function DatasetsPage() {
  const ex = examples as Record<string, Ex[]>;
  const sj = DATA.second_judge;
  return (
    <>
      <PageTitle title="What AugLeak found in public datasets"
        lede="The detector run on the official or customary splits of widely used image collections. Counts come from the paper's audit code; top-ranked pairs were inspected by eye, and the PlantDoc, brain MRI, CIFAR-10 and COVID-CXR pairs were judged a second time, blind.">
        {sj && (
          <p className="small mt-4">Agreement between the two judgements: <strong className="text-[var(--ink)]">{(100 * sj.agreement).toFixed(1)}%</strong> of {sj.decided} pairs, Cohen&apos;s κ = {sj.kappa.toFixed(2)}. All pairs and both judgements are <a className="underline" href={`${SITE.github}/tree/main/research/results`} target="_blank" rel="noreferrer">in the repository</a>.</p>
        )}
        <nav aria-label="Datasets" className="mt-6 flex flex-wrap gap-2">
          {AUDITS.map((a) => <a key={a.id} href={`#${a.id}`} className="btn btn-sm btn-line">{a.short}</a>)}
        </nav>
      </PageTitle>

      {AUDITS.map((a) => (
        <article key={a.id} id={a.id} className="scroll-mt-20 border-t border-[var(--line)] py-12">
          <div className="wrap grid gap-10 lg:grid-cols-[320px_minmax(0,1fr)]">
            <div>
              <h2 className="head head-m">{a.name}</h2>
              <p className="small mt-1">{a.source}</p>
              <p className="head mt-6 text-[80px] leading-[0.9] text-[var(--mark)] num">{a.headline}</p>
              <p className="mt-2 text-[17px] font-medium">{a.headlineText}</p>
              <dl className="mt-6 grid gap-2 text-[14.5px]">
                {[["Split", a.split], ["Size", a.size], ["Licence", a.licence], ["Checked by", a.verified]].map(([k, v]) => (
                  <div key={k} className="grid grid-cols-[88px_1fr] gap-2"><dt className="faint">{k}</dt><dd>{v}</dd></div>
                ))}
                {a.url && <div className="grid grid-cols-[88px_1fr] gap-2"><dt className="faint">Source</dt><dd><a className="break-all underline" href={a.url} target="_blank" rel="noreferrer">{a.url.replace(/^https?:\/\//, "")}</a></dd></div>}
              </dl>
            </div>
            <div className="min-w-0">
              <ul className="grid gap-3">
                {a.findings.map((f) => (
                  <li key={f} className="grid grid-cols-[14px_1fr] gap-3 text-[16.5px]">
                    <span aria-hidden="true" className="mt-[10px] h-2 w-2 rounded-full bg-[var(--mark)]" />
                    <span>{f}</span>
                  </li>
                ))}
              </ul>
              {a.note && <p className="small mt-5 rounded-md bg-[var(--table-2)] px-4 py-3">{a.note}</p>}
              {ex[a.id] && (
                <>
                  <h3 className="mt-8 text-[15px] font-semibold">Examples: the test image, then its copy in training</h3>
                  <ul className="mt-3 grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-4">
                    {ex[a.id].map((e, i) => (
                      <li key={i} className="sheet p-2">
                        <div className="grid grid-cols-2 gap-1.5">
                          {/* eslint-disable-next-line @next/next/no-img-element */}
                          <img src={`/registry/${a.id}/${i}-test.jpg`} alt={`Test image ${e.test} (${e.cls})`} loading="lazy" className="aspect-square w-full rounded-sm object-cover outline-2 outline-[var(--test)]" />
                          {/* eslint-disable-next-line @next/next/no-img-element */}
                          <img src={`/registry/${a.id}/${i}-train.jpg`} alt={`Training image ${e.train} (${e.cls})`} loading="lazy" className="aspect-square w-full rounded-sm object-cover outline-2 outline-[var(--train)]" />
                        </div>
                        <p className="mt-2 text-[13.5px] font-medium">{e.kind}</p>
                        <p className="tiny">{e.cls}</p>
                        <p className="tiny num">{e.p === 0 ? "identical file" : `p = ${fmtP(e.p)}`}</p>
                      </li>
                    ))}
                  </ul>
                </>
              )}
            </div>
          </div>
        </article>
      ))}
    </>
  );
}
