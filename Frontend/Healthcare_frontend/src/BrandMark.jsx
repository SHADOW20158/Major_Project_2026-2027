export default function BrandMark({ size = 32 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" fill="none" aria-hidden="true">
      <rect x="1" y="1" width="38" height="38" rx="12" fill="currentColor" />
      <path d="M11 21h5l2.3-6 4.1 12 2.5-6H29" stroke="#F8F6EF" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="29" cy="21" r="1.5" fill="#E6B866" />
    </svg>
  )
}
