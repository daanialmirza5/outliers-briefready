/** Three highlighted lines: confirmed, unclear, missing. */
export function Logo({ className = "size-7" }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden="true">
      <rect x="1" y="1" width="30" height="30" rx="8" className="fill-foreground" />
      <rect x="7" y="8.5" width="17" height="4" rx="2" fill="#b8f2c9" transform="rotate(-3 15 10)" />
      <rect x="7" y="14.5" width="13" height="4" rx="2" fill="#ffe76a" transform="rotate(2 13 16)" />
      <rect x="7" y="20.5" width="18" height="4" rx="2" fill="none" stroke="#ffc2d6" strokeWidth="1.6" strokeDasharray="2.4 1.8" />
    </svg>
  );
}
