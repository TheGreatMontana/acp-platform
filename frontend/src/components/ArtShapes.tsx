/**
 * Bespoke Architectural & Geometric SVG Shapes for UACP BuxDU.
 * Inspired by Bukhara Girih 8-pointed star geometry, monumental arches, and Swiss civic precision.
 */

export function GirihStarWatermark({ className = 'w-64 h-64' }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 200 200"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <circle cx="100" cy="100" r="92" stroke="currentColor" strokeWidth="0.8" strokeDasharray="3 4" opacity="0.45" />
      <circle cx="100" cy="100" r="70" stroke="currentColor" strokeWidth="0.9" opacity="0.35" />
      {/* Two interlocking rotated squares forming classic 8-pointed Bukhara Shamsa/Girih star */}
      <rect x="44" y="44" width="112" height="112" stroke="currentColor" strokeWidth="1.1" opacity="0.55" />
      <rect
        x="44"
        y="44"
        width="112"
        height="112"
        transform="rotate(45 100 100)"
        stroke="currentColor"
        strokeWidth="1.1"
        opacity="0.55"
      />
      <polygon
        points="100,18 118,62 162,38 138,82 182,100 138,118 162,162 118,138 100,182 82,138 38,162 62,118 18,100 62,82 38,38 82,62"
        stroke="currentColor"
        strokeWidth="0.85"
        opacity="0.4"
      />
      <circle cx="100" cy="100" r="22" stroke="currentColor" strokeWidth="1.1" opacity="0.6" />
    </svg>
  );
}

export function BuxduCrestEmblem({ className = 'w-9 h-9' }: { className?: string }) {
  return (
    <img
      src="/favicon.svg"
      alt="ACP Logo"
      className={className}
    />
  );
}

export function CompletenessRing({
  score,
  size = 54,
  strokeWidth = 5,
}: {
  score: number;
  size?: number;
  strokeWidth?: number;
}) {
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, score));
  const offset = circumference - (clamped / 100) * circumference;
  const strokeColor = clamped >= 75 ? '#0B7A75' : clamped >= 45 ? '#C6862E' : '#BE123C';

  return (
    <div className="relative inline-flex items-center justify-center shrink-0" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="#E5E0D4"
          strokeWidth={strokeWidth}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={strokeColor}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          style={{ transition: 'stroke-dashoffset 0.55s cubic-bezier(0.22, 1, 0.36, 1)' }}
        />
      </svg>
      <span className="absolute font-mono text-[11px] font-bold text-[#081A33]">{clamped}%</span>
    </div>
  );
}

export function ArchitecturalWaveDivider({ className = '' }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 1200 48"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={`w-full h-7 ${className}`}
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      <path
        d="M0 24H460C515 24 548 4 600 4C652 4 685 24 740 24H1200"
        stroke="#D8D0C0"
        strokeWidth="1.2"
      />
      <circle cx="600" cy="4" r="3.5" fill="#C6862E" />
      <circle cx="576" cy="12" r="2" fill="#0B7A75" />
      <circle cx="624" cy="12" r="2" fill="#0B7A75" />
    </svg>
  );
}
