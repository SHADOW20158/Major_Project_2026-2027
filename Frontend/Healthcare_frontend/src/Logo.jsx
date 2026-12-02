// Brand mark: a winged, stylised caduceus with circuit-style lines.
// Drawn as inline SVG so it stays sharp at any size and takes the palette colour.
export default function Logo({ size = 56, color = "#14b8a6" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 120 120" aria-label="Healthcare CDSS logo" role="img">
      <g fill="none" stroke={color} strokeWidth="6" strokeLinecap="round" strokeLinejoin="round">
        {/* left wing */}
        <path d="M14 38 H36 L56 56" />
        <path d="M24 52 H42 L58 66" />
        {/* right wing */}
        <path d="M106 38 H84 L64 56" />
        <path d="M96 52 H78 L62 66" />
        {/* stem with zig-zag tail */}
        <path d="M60 58 L76 76 L60 92 L72 110 L60 116" />
        <path d="M60 58 L46 76 L60 92" />
      </g>
      <g fill={color}>
        <circle cx="14" cy="38" r="6" />
        <circle cx="24" cy="52" r="6" />
        <circle cx="106" cy="38" r="6" />
        <circle cx="96" cy="52" r="6" />
        <circle cx="60" cy="22" r="7" />
      </g>
    </svg>
  );
}
