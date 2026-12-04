import type { Metadata } from "next";
import { InstallPanel } from "@/components/InstallPanel";
import { share } from "@/lib/seo";

export const metadata: Metadata = share({
  title: "Install",
  description: "Install AugLeak as an app on Android, iPhone, iPad, Mac, Windows, Linux or ChromeOS. It works offline once installed, and your images never leave the device.",
  alternates: { canonical: "/install" },
});

const FACTS = [
  ["Works offline", "Once installed, the audit and the pair inspector open and run without a connection."],
  ["Your images stay put", "Images are read by the app on your device. Nothing is uploaded, installed or not."],
  ["Updates itself", "A new version is picked up the next time you open the app while online."],
  ["No app store", "Install straight from the browser, and remove it like any other app."],
] as const;

export default function InstallPage() {
  return (
    <div className="wrap pt-10 sm:pt-14">
      <h1 className="head head-l max-w-[20ch]">Install AugLeak on any device</h1>
      <p className="lede mt-4">AugLeak is an installable web app. It gets its own icon and window on phones, tablets and computers, and the detector runs on the device itself.</p>
      <div className="mt-10"><InstallPanel /></div>
      <h2 className="head head-m mt-14">What installing gives you</h2>
      <dl className="mt-6 grid gap-6 sm:grid-cols-2 xl:grid-cols-4">
        {FACTS.map(([k, v]) => <div key={k}><dt className="head head-s">{k}</dt><dd className="small mt-1.5">{v}</dd></div>)}
      </dl>
    </div>
  );
}
