/** A split A with a registration dot. The artwork also appears in the install and share icons. */
export function Mark({ className = "h-9 w-9" }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 128 128" aria-hidden="true">
      <rect width="128" height="128" rx="30" fill="#102524"/>
      <path fill="#65E3C6" d="M13 103 51 29Q55 21 64 21H76L34 103Z"/>
      <path fill="#F8FBF5" d="M73 42 84 21 117 103H95Z"/>
      <circle cx="64" cy="87" r="12" fill="#FF785E"/>
    </svg>
  );
}

export function Wordmark() {
  return <span className="inline-flex items-center gap-2.5">
    <Mark />
    <span className="text-[23px] font-bold leading-none tracking-[-0.055em]">AugLeak</span>
  </span>;
}
