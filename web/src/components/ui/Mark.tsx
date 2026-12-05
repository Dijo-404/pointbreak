export function Mark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" fill="none" className={className} aria-hidden="true" focusable="false">
      <path data-draw pathLength={1} d="M4 7H16V11.5" stroke="currentColor" strokeWidth="3.5" />
      <path data-draw pathLength={1} d="M16 20.5V25H28" stroke="currentColor" strokeWidth="3.5" />
      <circle data-accent cx="16" cy="16" r="2.5" fill="currentColor" />
    </svg>
  );
}
