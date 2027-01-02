import type { MetadataRoute } from "next";
import { SITE } from "@/lib/site";

const PATHS = ["", "/audit", "/inspect", "/paper", "/paper/verification", "/paper/theory", "/paper/results", "/paper/detector", "/datasets", "/docs", "/install", "/about", "/legal/privacy", "/legal/terms"];

export default function sitemap(): MetadataRoute.Sitemap {
  const now = new Date();
  return PATHS.map((p) => ({ url: `${SITE.url}${p}`, lastModified: now, changeFrequency: p === "" ? "weekly" : "monthly", priority: p === "" ? 1 : ["/audit", "/paper", "/datasets", "/paper/results"].includes(p) ? 0.8 : 0.5 }));
}
