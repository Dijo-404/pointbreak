export function Pet({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 120 130" className={className} aria-hidden="true" focusable="false">
      <path className="fill-haiku" d="M60 6C60 6 14 58 14 86a46 46 0 0 0 92 0C106 58 60 6 60 6Z" />
      <ellipse cx="44" cy="86" rx="7" ry="9" className="fill-[#0d1a21]" />
      <ellipse cx="76" cy="86" rx="7" ry="9" className="fill-[#0d1a21]" />
    </svg>
  );
}
