"use client";
import { useState } from "react";
import { type Platform, useInstall } from "@/lib/install";

const GUIDES: { id: Platform; name: string; steps: string[] }[] = [
  { id: "android", name: "Android phone or tablet", steps: ["Open augleak.vercel.app in Chrome, Edge or Samsung Internet.", "Tap Install app below, or open the browser menu (⋮) and tap Install app.", "AugLeak appears in your app drawer and opens full screen."] },
  { id: "ios", name: "iPhone or iPad", steps: ["Open augleak.vercel.app in Safari.", "Tap the Share button, then Add to Home Screen.", "Turn on Open as Web App if it is offered, then tap Add."] },
  { id: "mac-safari", name: "Mac with Safari", steps: ["Open augleak.vercel.app in Safari 17 or later.", "Choose File > Add to Dock (or Share > Add to Dock).", "AugLeak opens in its own window from the Dock and Launchpad."] },
  { id: "mac", name: "Mac with Chrome, Edge or Brave", steps: ["Open augleak.vercel.app.", "Click Install app below, or the install icon at the right of the address bar.", "AugLeak opens in its own window and appears in Applications and Launchpad."] },
  { id: "windows", name: "Windows laptop or desktop", steps: ["Open augleak.vercel.app in Edge or Chrome.", "Click Install app below, or the install icon in the address bar.", "AugLeak appears in the Start menu and can be pinned to the taskbar."] },
  { id: "linux", name: "Linux and ChromeOS", steps: ["Open augleak.vercel.app in Chrome, Chromium or Edge.", "Click Install app below, or the install icon in the address bar.", "AugLeak appears in your app launcher."] },
];

export function InstallPanel() {
  const { platform, installed, canPrompt, prompt } = useInstall();
  const [msg, setMsg] = useState<string | null>(null);
  const mine = GUIDES.find((g) => g.id === platform);
  return (
    <div>
      <div className="sheet-lift grid gap-6 p-6 sm:p-8 md:grid-cols-[minmax(0,1fr)_auto] md:items-center">
        <div>
          {installed ? (
            <><h2 className="head head-m">AugLeak is installed on this device</h2><p className="small mt-2">You are using the installed app. It updates itself when a new version is published.</p></>
          ) : (
            <>
              <h2 className="head head-m">{mine ? `Install on your ${mine.name.toLowerCase()}` : "Install AugLeak"}</h2>
              {mine && <ol className="mt-4 grid gap-2">{mine.steps.map((s, i) => (
                <li key={s} className="grid grid-cols-[26px_1fr] gap-2 text-[16px]"><span className="head text-[20px] leading-6 text-[var(--mark)] num">{i + 1}</span><span>{s}</span></li>
              ))}</ol>}
            </>
          )}
          {msg && <p className="small mt-3">{msg}</p>}
        </div>
        {!installed && canPrompt && (
          <button type="button" className="btn btn-ink" onClick={async () => setMsg((await prompt()) ? "Installed. Open AugLeak from your apps." : "Install cancelled. You can install it any time from here.")}>
            Install app
          </button>
        )}
      </div>

      <h2 className="head head-m mt-14">On other devices</h2>
      <ul className="mt-6 grid gap-px overflow-hidden rounded-md border border-[var(--line)] bg-[var(--line)] md:grid-cols-2 xl:grid-cols-3">
        {GUIDES.filter((g) => g.id !== platform).map((g) => (
          <li key={g.id} className="bg-[var(--sheet)] p-5">
            <h3 className="head head-s">{g.name}</h3>
            <ol className="mt-3 grid gap-1.5">{g.steps.map((s, i) => <li key={s} className="small grid grid-cols-[18px_1fr] gap-1.5"><span className="font-semibold num">{i + 1}</span><span>{s}</span></li>)}</ol>
          </li>
        ))}
      </ul>
    </div>
  );
}
