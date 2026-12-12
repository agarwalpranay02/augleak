import type { Metadata } from "next";
import { Suspense } from "react";
import { AuditApp } from "@/components/audit/AuditApp";
import { share } from "@/lib/seo";

export const metadata: Metadata = share({
  title: "Audit a dataset",
  description: "Check a train/test split for augmented copies, group the copies in one folder before you split, or score a model on copied and clean test images. Runs on your device; images are never uploaded.",
  alternates: { canonical: "/audit" },
});

export default function AuditPage() {
  return (
    <div className="wrap pt-10 sm:pt-14">
      <div className="no-print">
        <h1 className="head head-l">Check your split before you trust the score</h1>
        <p className="lede mt-4">
          Give AugLeak folders with one sub-folder per class, or ZIP files of them. Every test image is compared with every training image of its class under 28 transforms, and likely matches are shown for review. The threshold controls which pairs appear. It cannot guarantee an error rate. The work happens on this device.
        </p>
      </div>
      <div className="mt-8">
        <Suspense fallback={<div className="h-64" />}>
          <AuditApp />
        </Suspense>
      </div>
    </div>
  );
}
