/** The AugLeak mark: a training frame and a test frame on either side of the film edge, joined by a grease-pencil loop. */
export function Mark({ className = "h-8 w-8" }: { className?: string }) {
  // The app icon: a training frame and a test frame joined by a link.
  return (
    <svg className={className} viewBox="0 0 512 512" aria-hidden="true">
      <rect width="512" height="512" rx="112" fill="#0b1524" />
      <rect x="120" y="156" width="110" height="200" rx="34" fill="#1b2d4b" stroke="#5f95d6" strokeWidth="20" />
      <rect x="282" y="156" width="110" height="200" rx="34" fill="#2b2414" stroke="#e0a43a" strokeWidth="20" />
      <path d="M176 256H336" stroke="#ff3d74" strokeWidth="26" strokeLinecap="round" />
      <circle cx="176" cy="256" r="24" fill="#ff3d74" />
      <circle cx="336" cy="256" r="24" fill="#ff3d74" />
    </svg>
  );
}

export function Wordmark() {
  return (
    <span className="inline-flex items-center gap-2">
      <Mark />
      <span className="head text-[23px] leading-none">AugLeak</span>
    </span>
  );
}
