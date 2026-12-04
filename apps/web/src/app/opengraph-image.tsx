import { ImageResponse } from "next/og";

export const size = { width: 1200, height: 630 };
export const contentType = "image/png";
const ICON = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><rect width="512" height="512" rx="112" fill="#0b1524"/><rect x="120" y="156" width="110" height="200" rx="34" fill="#1b2d4b" stroke="#5f95d6" stroke-width="20"/><rect x="282" y="156" width="110" height="200" rx="34" fill="#2b2414" stroke="#e0a43a" stroke-width="20"/><path d="M176 256H336" stroke="#ff3d74" stroke-width="26" stroke-linecap="round"/><circle cx="176" cy="256" r="24" fill="#ff3d74"/><circle cx="336" cy="256" r="24" fill="#ff3d74"/></svg>`;

export const alt = "AugLeak: your test set has seen training before";

/** Share card: the contact-sheet motif with two frames joined by a red grease-pencil arc. */
export default function OG() {
  const frames = [0, 1, 2, 3, 4];
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", background: "#e5e9e6", color: "#14181b", padding: 72 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 14, fontSize: 38, fontWeight: 700 }}>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img alt="" width={52} height={52} src={`data:image/svg+xml,${encodeURIComponent(ICON)}`} />
          AugLeak
        </div>
        <div style={{ fontSize: 84, fontWeight: 700, lineHeight: 1.02, letterSpacing: -2, marginTop: 48, maxWidth: 900 }}>Your test set has seen training before.</div>
        <div style={{ display: "flex", gap: 16, marginTop: 56, alignItems: "flex-end" }}>
          {frames.map((f) => (
            <div key={f} style={{ width: 120, height: 120, background: "#ffffff", border: `6px solid ${f === 3 ? "#6d48d0" : "#0f766a"}`, borderRadius: 4 }} />
          ))}
          <div style={{ display: "flex", fontSize: 30, color: "#4b555b", marginLeft: 24, paddingBottom: 10 }}>Find the copies that cross your split.</div>
        </div>
        <div style={{ position: "absolute", left: 132, top: 404, width: 410, height: 70, borderTop: "6px solid #e0332a", borderLeft: "6px solid #e0332a", borderRight: "6px solid #e0332a", borderRadius: "60px 60px 0 0" }} />
      </div>
    ),
    size,
  );
}
