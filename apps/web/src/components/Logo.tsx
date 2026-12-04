/** The AugLeak mark: a training frame and a test frame on either side of the film edge, joined by a grease-pencil loop. */
export function Mark({ className = "h-8 w-8" }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 32 32" aria-hidden="true">
      <rect x="14.5" y="3" width="3" height="26" rx="1" fill="var(--ink)" />
      <circle cx="16" cy="8" r="0.9" fill="var(--table)" /><circle cx="16" cy="16" r="0.9" fill="var(--table)" /><circle cx="16" cy="24" r="0.9" fill="var(--table)" />
      <rect x="2.5" y="9.5" width="9" height="13" rx="1.2" fill="var(--train)" />
      <rect x="20.5" y="9.5" width="9" height="13" rx="1.2" fill="var(--test)" />
      <path d="M7 7.2 C 12 2.6, 21 2.4, 25.6 7.4" fill="none" stroke="var(--mark)" strokeWidth="2.4" strokeLinecap="round" />
      <path d="M24.2 5 l1.6 2.6 l-2.9 0.6" fill="none" stroke="var(--mark)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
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
