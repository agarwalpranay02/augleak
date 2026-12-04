"use client";
// Install support: the browser's own install prompt where it exists (Chrome, Edge, Samsung Internet,
// Android), and step-by-step guidance where it doesn't (Safari on iPhone, iPad and Mac, Firefox).
import { useSyncExternalStore } from "react";

interface BeforeInstallPromptEvent extends Event { prompt(): Promise<void>; userChoice: Promise<{ outcome: "accepted" | "dismissed" }> }

let deferred: BeforeInstallPromptEvent | null = null;
const listeners = new Set<() => void>();
if (typeof window !== "undefined") {
  window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); deferred = e as BeforeInstallPromptEvent; listeners.forEach((f) => f()); });
  window.addEventListener("appinstalled", () => { deferred = null; listeners.forEach((f) => f()); });
}

export type Platform = "ios" | "android" | "mac-safari" | "mac" | "windows" | "linux" | "other";

export function detectPlatform(): Platform {
  if (typeof navigator === "undefined") return "other";
  const ua = navigator.userAgent;
  const iPadOS = navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1;
  if (/iPhone|iPad|iPod/.test(ua) || iPadOS) return "ios";
  if (/Android/.test(ua)) return "android";
  if (/Macintosh/.test(ua)) return /Safari/.test(ua) && !/Chrome|Chromium|Edg/.test(ua) ? "mac-safari" : "mac";
  if (/Windows/.test(ua)) return "windows";
  if (/Linux/.test(ua)) return "linux";
  return "other";
}

export function isInstalled(): boolean {
  if (typeof window === "undefined") return false;
  return window.matchMedia("(display-mode: standalone)").matches || (navigator as Navigator & { standalone?: boolean }).standalone === true;
}

function subscribe(cb: () => void) {
  const f = () => cb();
  listeners.add(f);
  const mq = window.matchMedia("(display-mode: standalone)");
  mq.addEventListener("change", f);
  return () => { listeners.delete(f); mq.removeEventListener("change", f); };
}

export function useInstall() {
  const canPrompt = useSyncExternalStore(subscribe, () => !!deferred, () => false);
  const platform = useSyncExternalStore(() => () => {}, detectPlatform, () => "other" as Platform);
  const installed = useSyncExternalStore(subscribe, isInstalled, () => false);
  return {
    platform, installed, canPrompt,
    async prompt(): Promise<boolean> {
      if (!deferred) return false;
      await deferred.prompt();
      const { outcome } = await deferred.userChoice;
      deferred = null; listeners.forEach((f) => f());
      return outcome === "accepted";
    },
  };
}
