import { CameraStudy } from "@/components/paper/CameraStudy";
import { ObjectStudy } from "@/components/paper/ObjectStudy";
import { ExposureLab } from "@/components/paper/ExposureLab";
import { Transfer } from "@/components/paper/Transfer";
import { Crossover } from "@/components/paper/Crossover";
import { Selection } from "@/components/paper/Selection";
import { Replication } from "@/components/paper/Replication";
import { PairedExposure } from "@/components/paper/PairedExposure";
import type { Metadata } from "next";
import { ExploitChart, FinetuneTable, InflationExplorer, RealReleases, SizeTable } from "@/components/paper/Results";
import { PageTitle } from "@/components/paper/PaperNav";

export const metadata: Metadata = { title: "Results", description: "Compare model selection with and without shared objects, inspect every ETH-80 fold and explore the effect of edited copies.", alternates: { canonical: "/paper/results" } };

function Block({ id, title, text, children }: { id: string; title: string; text: React.ReactNode; children: React.ReactNode }) {
  return (
    <section id={id} className="scroll-mt-24 border-t border-[var(--line)] py-12" aria-labelledby={`${id}-h`}>
      <div className="wrap">
        <h2 id={`${id}-h`} className="head head-m">{title}</h2>
        <div className="small mt-3 measure text-[16px]">{text}</div>
        <div className="mt-8">{children}</div>
      </div>
    </section>
  );
}

export default function ResultsPage() {
  return (
    <>
      <PageTitle title="When does overlap change the winner?" lede="Select twice from the same trained models and score both choices on the same held-out sources. The earlier split experiments below ask a different question about reported accuracy." />
      <p className="wrap mb-8"><a className="underline" href="/paper/verification">Explore 222 verification decisions and try the adaptive audit</a></p>
      <CameraStudy />
      <ObjectStudy />
      <Block id="inflation" title="Earlier benchmark · internal and held-out accuracy"
        text={<>CIFAR-Aug uses 2,000 photographs with 15 edits apiece. Red shows random-split accuracy. Teal is the same model on fresh photographs, and the dashed violet line a split by photograph. With weak and medium edits the report is far too high; with strong edits it is too low, because the test set is now full of distorted copies. A frozen CLIP ViT-B/32 is better on fresh photographs but no more reliable: with strong edits its error doubles. With medium edits its linear probe lands close to the truth by coincidence, as the two errors cancel.</>}>
        <InflationExplorer />
      </Block>
      <ExposureLab />
      <Transfer />
      <Replication />
      <Crossover />
      <Selection />
      <PairedExposure />
      <Block id="size" title="Smaller releases are inflated more" text="The same experiment with fewer source photographs. Copies of a test image are a larger share of what the model sees when there is less else to learn from.">
        <SizeTable />
      </Block>
      <Block id="real" title="Real releases" text="Two leaf-disease releases whose file names reveal the groups, and the COVID-19 radiograph collection with patients as groups. The random split overstates the accuracy of a split by true group in every case.">
        <RealReleases />
      </Block>
      <Block id="exploit" title="Inflation comes from close copies" text="Test images of a random split, binned by how close their nearest training copy is in the model's own features. Distant copies (often heavy filters) do not help the model; close ones push accuracy towards 100%. Even a good ranking can leave related images on both sides of a split.">
        <ExploitChart />
      </Block>
      <Block id="finetune" title="Fine-tuning does not remove it" text="The CLIP ViT-B/32 image tower was fine-tuned end to end on an RTX 3050 for three seeds, using 32-pixel inputs resized to 224 pixels. The same model is scored on its internal split and on 3,000 held-out CIFAR test images.">
        <FinetuneTable />
      </Block>
    </>
  );
}
