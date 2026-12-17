export function HeroStudyIllustration() {
  return (
    <svg
      viewBox="0 0 520 420"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className="h-auto w-full max-w-[480px]"
      role="img"
      aria-label="Illustration of a Punjab Class 9-10 study workspace with open textbook, study goal progress, and bilingual notes"
    >
      {/* Warm Desk Surface */}
      <rect x="28" y="34" width="464" height="352" rx="32" fill="#FFFFFF" stroke="#E6E0D3" strokeWidth="2" />
      <circle cx="434" cy="92" r="46" fill="#FDECE9" />
      <circle cx="92" cy="316" r="40" fill="#E9EEFC" />
      <circle cx="430" cy="316" r="28" fill="#EBF0EC" />

      {/* Top Student Profile Pill */}
      <rect x="64" y="64" width="232" height="46" rx="14" fill="#F3F0E8" />
      <circle cx="90" cy="87" r="14" fill="#2547C7" />
      <path d="M84 91C85.5 87.8 94.5 87.8 96 91" stroke="white" strokeWidth="2" strokeLinecap="round" />
      <circle cx="90" cy="83" r="4" fill="white" />
      <rect x="114" y="77" width="108" height="8" rx="4" fill="#353535" />
      <rect x="114" y="91" width="152" height="7" rx="3.5" fill="#718875" />

      {/* Board Badge */}
      <rect x="316" y="68" width="140" height="38" rx="19" fill="#2547C7" />
      <text x="386" y="92" textAnchor="middle" fill="#FFFFFF" fontSize="13" fontWeight="700" fontFamily="sans-serif">
        BISE Lahore • 9th
      </text>

      {/* Open Textbook Centerpiece */}
      <rect x="74" y="136" width="224" height="176" rx="18" fill="#E9EEFC" stroke="#2547C7" strokeWidth="2" />
      <line x1="186" y1="146" x2="186" y2="302" stroke="#2547C7" strokeWidth="2" strokeDasharray="4 4" />
      {/* Left page lines */}
      <rect x="94" y="158" width="72" height="10" rx="5" fill="#2547C7" />
      <rect x="94" y="180" width="76" height="7" rx="3.5" fill="#646464" fillOpacity="0.45" />
      <rect x="94" y="196" width="66" height="7" rx="3.5" fill="#646464" fillOpacity="0.45" />
      <rect x="94" y="212" width="74" height="7" rx="3.5" fill="#646464" fillOpacity="0.45" />
      {/* Formula highlight */}
      <rect x="94" y="234" width="76" height="36" rx="10" fill="#FFFFFF" />
      <text x="132" y="257" textAnchor="middle" fill="#2547C7" fontSize="13" fontWeight="700" fontFamily="sans-serif">
        F = m × a
      </text>
      <rect x="94" y="280" width="54" height="14" rx="7" fill="#718875" />

      {/* Right page diagram */}
      <rect x="204" y="158" width="74" height="10" rx="5" fill="#E65B45" />
      <circle cx="241" cy="214" r="28" fill="#FFFFFF" stroke="#E65B45" strokeWidth="2.5" />
      <path d="M229 214L237 222L254 205" stroke="#718875" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
      <rect x="204" y="256" width="74" height="8" rx="4" fill="#646464" fillOpacity="0.4" />
      <rect x="204" y="272" width="58" height="8" rx="4" fill="#646464" fillOpacity="0.4" />

      {/* Right Side Study Goal Card */}
      <rect x="318" y="136" width="138" height="104" rx="18" fill="#F3F0E8" stroke="#E6E0D3" strokeWidth="1.5" />
      <text x="336" y="164" fill="#646464" fontSize="11" fontWeight="700" fontFamily="sans-serif">
        DAILY GOAL
      </text>
      <text x="336" y="192" fill="#353535" fontSize="22" fontWeight="800" fontFamily="sans-serif">
        90 mins
      </text>
      <rect x="336" y="208" width="102" height="10" rx="5" fill="#FFFFFF" />
      <rect x="336" y="208" width="74" height="10" rx="5" fill="#718875" />

      {/* Language Preview Card */}
      <rect x="318" y="254" width="138" height="96" rx="18" fill="#FFFFFF" stroke="#E65B45" strokeWidth="2" />
      <rect x="332" y="268" width="84" height="20" rx="10" fill="#FDECE9" />
      <text x="374" y="282" textAnchor="middle" fill="#E65B45" fontSize="10" fontWeight="700" fontFamily="sans-serif">
        EN • UR • ROMAN
      </text>
      <text x="332" y="308" fill="#353535" fontSize="11" fontWeight="600" fontFamily="sans-serif">
        &ldquo;Force mass aur
      </text>
      <text x="332" y="324" fill="#353535" fontSize="11" fontWeight="600" fontFamily="sans-serif">
        acceleration ka...&rdquo;
      </text>

      {/* Bottom Subject Pills */}
      <rect x="74" y="328" width="72" height="26" rx="13" fill="#E9EEFC" />
      <text x="110" y="345" textAnchor="middle" fill="#2547C7" fontSize="11" fontWeight="700" fontFamily="sans-serif">
        Physics
      </text>
      <rect x="154" y="328" width="66" height="26" rx="13" fill="#EBF0EC" />
      <text x="187" y="345" textAnchor="middle" fill="#5A6F5E" fontSize="11" fontWeight="700" fontFamily="sans-serif">
        Maths
      </text>
      <rect x="228" y="328" width="70" height="26" rx="13" fill="#FDECE9" />
      <text x="263" y="345" textAnchor="middle" fill="#E65B45" fontSize="11" fontWeight="700" fontFamily="sans-serif">
        Biology
      </text>
    </svg>
  );
}
