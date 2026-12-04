/** Page heading used by the simpler pages (docs, about, account, legal, inspect). */
export function PageHeader({ title, children }: { kicker?: string; title: string; children?: React.ReactNode }) {
  return (
    <div className="pt-10 pb-10 sm:pt-14">
      <h1 className="head head-l max-w-[24ch]">{title}</h1>
      {children && <div className="lede mt-4 prose-site">{children}</div>}
    </div>
  );
}
