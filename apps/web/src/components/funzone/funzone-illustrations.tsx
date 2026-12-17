"use client";

import { motion } from "framer-motion";

import type { FunZoneSlug } from "@/lib/funzone-api";

/**
 * Vibrant, playful, kawaii-inspired animated SVG artwork banners for each of the 8 FunZone cards,
 * crafted to match the colorful EduPlay template aesthetic.
 */
export function FunZoneCardIllustration({ slug }: { slug: FunZoneSlug }) {
  switch (slug) {
    case "memory_match":
      return (
        <svg viewBox="0 0 320 175" className="h-full w-full" role="img" aria-label="Memory Match illustration">
          <defs>
            <linearGradient id="mmBg" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#CBE8FF" />
              <stop offset="100%" stopColor="#A6D4FF" />
            </linearGradient>
          </defs>
          <rect width="320" height="175" rx="16" fill="url(#mmBg)" />
          {/* Decorative clouds/sparkles */}
          <circle cx="288" cy="28" r="14" fill="#FFF" opacity="0.45" />
          <circle cx="24" cy="150" r="18" fill="#FFF" opacity="0.35" />

          {/* Tilted colorful memory card grid */}
          <g transform="rotate(-7 110 92)">
            {/* Row 1 */}
            <rect x="26" y="24" width="46" height="46" rx="10" fill="#70B5FF" stroke="#FFF" strokeWidth="3" />
            <rect x="33" y="31" width="32" height="32" rx="6" fill="#9BD0FF" />
            <rect x="82" y="24" width="46" height="46" rx="10" fill="#FFFDF5" stroke="#FFF" strokeWidth="3" />
            {/* Cute chick icon */}
            <circle cx="105" cy="47" r="12" fill="#FFD147" />
            <circle cx="101" cy="45" r="2" fill="#353535" />
            <circle cx="109" cy="45" r="2" fill="#353535" />
            <polygon points="103,49 107,49 105,53" fill="#FF7A45" />

            <rect x="138" y="24" width="46" height="46" rx="10" fill="#70B5FF" stroke="#FFF" strokeWidth="3" />
            <rect x="145" y="31" width="32" height="32" rx="6" fill="#9BD0FF" />

            {/* Row 2 */}
            <rect x="26" y="78" width="46" height="46" rx="10" fill="#FFFDF5" stroke="#FFF" strokeWidth="3" />
            {/* Cute star/owl */}
            <circle cx="49" cy="101" r="12" fill="#A67C52" />
            <circle cx="44" cy="99" r="3.5" fill="#FFF" />
            <circle cx="54" cy="99" r="3.5" fill="#FFF" />
            <circle cx="44" cy="99" r="1.5" fill="#353535" />
            <circle cx="54" cy="99" r="1.5" fill="#353535" />

            <rect x="82" y="78" width="46" height="46" rx="10" fill="#70B5FF" stroke="#FFF" strokeWidth="3" />
            <rect x="89" y="85" width="32" height="32" rx="6" fill="#9BD0FF" />

            {/* Highlighted glowing matched card */}
            <rect x="138" y="78" width="48" height="48" rx="11" fill="#FFF6DE" stroke="#FFB830" strokeWidth="3.5" />
            <circle cx="162" cy="102" r="13" fill="#FFA63B" />
            <circle cx="158" cy="100" r="2" fill="#353535" />
            <circle cx="166" cy="100" r="2" fill="#353535" />
            <path d="M159 106 Q162 109 165 106" stroke="#353535" strokeWidth="1.8" fill="none" strokeLinecap="round" />

            {/* Row 3 */}
            <rect x="82" y="132" width="46" height="38" rx="10" fill="#FFFDF5" stroke="#FFF" strokeWidth="3" />
            <circle cx="105" cy="150" r="10" fill="#FFD147" />
            <rect x="138" y="132" width="46" height="38" rx="10" fill="#70B5FF" stroke="#FFF" strokeWidth="3" />
          </g>

          {/* Cute fluffy mascot pointing with golden star wand */}
          <motion.g
            animate={{ y: [0, -4, 0] }}
            transition={{ duration: 2.6, repeat: Infinity, ease: "easeInOut" }}
          >
            {/* Pointer wand */}
            <line x1="215" y1="88" x2="184" y2="72" stroke="#9B6B43" strokeWidth="4" strokeLinecap="round" />
            <circle cx="184" cy="72" r="8" fill="#FFF" stroke="#FFB830" strokeWidth="2.5" />
            {/* Fluffy body */}
            <ellipse cx="255" cy="128" rx="30" ry="26" fill="#FFF8F0" stroke="#D8C2B0" strokeWidth="2.5" />
            {/* Head */}
            <circle cx="252" cy="78" r="30" fill="#FFF8F0" stroke="#D8C2B0" strokeWidth="2.5" />
            <circle cx="236" cy="54" r="10" fill="#FFF8F0" stroke="#D8C2B0" strokeWidth="2" />
            <circle cx="252" cy="49" r="11" fill="#FFF8F0" stroke="#D8C2B0" strokeWidth="2" />
            <circle cx="268" cy="54" r="10" fill="#FFF8F0" stroke="#D8C2B0" strokeWidth="2" />
            {/* Face */}
            <ellipse cx="252" cy="82" rx="22" ry="18" fill="#FFE6D8" />
            <circle cx="244" cy="79" r="2.8" fill="#353535" />
            <circle cx="260" cy="79" r="2.8" fill="#353535" />
            <circle cx="238" cy="84" r="4" fill="#FFA3B1" opacity="0.7" />
            <circle cx="266" cy="84" r="4" fill="#FFA3B1" opacity="0.7" />
            <path d="M247 86 Q252 92 257 86" fill="#FF7C90" />
          </motion.g>

          {/* Sparkles */}
          <text x="200" y="38" fontSize="18">✨</text>
          <text x="285" y="72" fontSize="16">⭐</text>
        </svg>
      );

    case "puzzle_master":
      return (
        <svg viewBox="0 0 320 175" className="h-full w-full" role="img" aria-label="Puzzle Master illustration">
          <defs>
            <linearGradient id="pmBg" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#FFF5D6" />
              <stop offset="100%" stopColor="#DDF3FF" />
            </linearGradient>
          </defs>
          <rect width="320" height="175" rx="16" fill="url(#pmBg)" />
          {/* Soft green hill */}
          <ellipse cx="160" cy="175" rx="185" ry="44" fill="#BCE8A6" />
          <ellipse cx="70" cy="172" rx="70" ry="26" fill="#9AD984" />
          <ellipse cx="260" cy="172" rx="75" ry="28" fill="#9AD984" />

          {/* Floating colorful puzzle pieces & icons */}
          <motion.g
            animate={{ y: [0, -5, 0] }}
            transition={{ duration: 2.8, repeat: Infinity, ease: "easeInOut" }}
          >
            {/* Blue puzzle piece */}
            <rect x="66" y="22" width="32" height="32" rx="8" fill="#46A0FF" stroke="#FFF" strokeWidth="2.5" />
            <circle cx="98" cy="38" r="7" fill="#46A0FF" />
            {/* Coral/orange puzzle piece */}
            <rect x="210" y="18" width="32" height="32" rx="8" fill="#FF7C62" stroke="#FFF" strokeWidth="2.5" />
            <circle cx="226" cy="50" r="7" fill="#FF7C62" />
            {/* Yellow lightbulb */}
            <circle cx="38" cy="70" r="15" fill="#FFD94A" stroke="#F59E0B" strokeWidth="2.5" />
            <rect x="33" y="84" width="10" height="7" rx="3" fill="#94A3B8" />
            {/* Stopwatch */}
            <circle cx="268" cy="64" r="20" fill="#FFF" stroke="#F59E0B" strokeWidth="4" />
            <line x1="268" y1="64" x2="268" y2="52" stroke="#2547C7" strokeWidth="3" strokeLinecap="round" />
            <line x1="268" y1="64" x2="278" y2="68" stroke="#E65B45" strokeWidth="2.5" strokeLinecap="round" />
          </motion.g>

          {/* Cute winking pink kawaii brain character in center */}
          <motion.g
            animate={{ scale: [1, 1.04, 1] }}
            transition={{ duration: 2.4, repeat: Infinity, ease: "easeInOut" }}
            style={{ transformOrigin: "160px 104px" }}
          >
            {/* Brain puffs */}
            <circle cx="136" cy="96" r="26" fill="#FFA6C9" stroke="#C04A7A" strokeWidth="2.5" />
            <circle cx="184" cy="96" r="26" fill="#FFA6C9" stroke="#C04A7A" strokeWidth="2.5" />
            <circle cx="152" cy="76" r="24" fill="#FFB3D1" stroke="#C04A7A" strokeWidth="2.5" />
            <circle cx="172" cy="78" r="23" fill="#FFB3D1" stroke="#C04A7A" strokeWidth="2.5" />
            <ellipse cx="160" cy="104" rx="44" ry="30" fill="#FFA6C9" />
            {/* Cute feet */}
            <ellipse cx="144" cy="138" rx="9" ry="6" fill="#E66494" />
            <ellipse cx="176" cy="138" rx="9" ry="6" fill="#E66494" />
            {/* Happy winking face */}
            <circle cx="146" cy="100" r="4.5" fill="#2A1D38" />
            <circle cx="144.5" cy="98.5" r="1.5" fill="#FFF" />
            <path d="M169 100 Q175 94 181 100" stroke="#2A1D38" strokeWidth="3" fill="none" strokeLinecap="round" />
            <circle cx="136" cy="107" r="5" fill="#FF7499" opacity="0.6" />
            <circle cx="184" cy="107" r="5" fill="#FF7499" opacity="0.6" />
            <path d="M153 108 Q160 119 167 108 Z" fill="#D93860" />
          </motion.g>

          {/* Mini green star card & book */}
          <rect x="234" y="106" width="34" height="38" rx="8" fill="#52C072" stroke="#FFF" strokeWidth="2.5" transform="rotate(10 250 125)" />
          <text x="242" y="131" fontSize="16">⭐</text>
          <rect x="44" y="108" width="38" height="32" rx="7" fill="#5B44C6" stroke="#FFF" strokeWidth="2.5" transform="rotate(-12 63 124)" />
          <text x="53" y="129" fontSize="14" fill="#FFF" fontWeight="800">?</text>
        </svg>
      );

    case "math_sprint":
      return (
        <svg viewBox="0 0 320 175" className="h-full w-full" role="img" aria-label="Math Sprint illustration">
          <defs>
            <linearGradient id="msSky" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#65D6FF" />
              <stop offset="68%" stopColor="#B8F0FF" />
              <stop offset="100%" stopColor="#92E699" />
            </linearGradient>
          </defs>
          <rect width="320" height="175" rx="16" fill="url(#msSky)" />
          {/* Rolling hills + ground */}
          <ellipse cx="95" cy="158" rx="120" ry="44" fill="#7ED957" />
          <ellipse cx="245" cy="162" rx="135" ry="48" fill="#5CC44A" />
          <rect x="0" y="152" width="320" height="23" fill="#B57B4C" />
          <rect x="0" y="148" width="320" height="7" fill="#46A839" />

          {/* Floating math numbers */}
          <text x="36" y="42" fontSize="15" fontWeight="900" fill="#FFFFFF" opacity="0.9">56</text>
          <text x="220" y="34" fontSize="15" fontWeight="900" fill="#FFFFFF" opacity="0.9">14</text>
          <text x="274" y="92" fontSize="16" fontWeight="900" fill="#FFFFFF" opacity="0.95">63</text>
          <text x="32" y="122" fontSize="15" fontWeight="900" fill="#FFFFFF" opacity="0.9">27</text>

          {/* Arcade "MATH SPEED" Banner */}
          <motion.g
            animate={{ y: [0, -3, 0] }}
            transition={{ duration: 2.2, repeat: Infinity, ease: "easeInOut" }}
          >
            <text
              x="160"
              y="74"
              textAnchor="middle"
              fontSize="28"
              fontWeight="900"
              fill="#FFD43B"
              stroke="#6B3A00"
              strokeWidth="4.5"
              paintOrder="stroke"
            >
              MATH SPEED
            </text>
          </motion.g>

          {/* Arcade Play & Quiz Buttons */}
          <circle cx="142" cy="112" r="16" fill="#E65B45" stroke="#FFF" strokeWidth="3" />
          <polygon points="138,105 138,119 150,112" fill="#FFF" />
          <circle cx="182" cy="112" r="16" fill="#E65B45" stroke="#FFF" strokeWidth="3" />
          <text x="182" y="118" textAnchor="middle" fontSize="18" fontWeight="900" fill="#FFF">?</text>

          {/* Status pills like template */}
          <rect x="18" y="76" width="66" height="22" rx="11" fill="#52C072" stroke="#FFF" strokeWidth="2" transform="rotate(-6 51 87)" />
          <text x="51" y="91" textAnchor="middle" fontSize="9.5" fontWeight="900" fill="#FFF">CORRECT</text>

          <rect x="234" y="42" width="70" height="22" rx="11" fill="#4A8FE7" stroke="#FFF" strokeWidth="2" transform="rotate(6 269 53)" />
          <text x="269" y="57" textAnchor="middle" fontSize="9.5" fontWeight="900" fill="#FFF">x² + 5 = 9</text>

          <rect x="236" y="124" width="66" height="20" rx="10" fill="#E65B45" stroke="#FFF" strokeWidth="2" transform="rotate(6 269 134)" />
          <text x="269" y="138" textAnchor="middle" fontSize="9.5" fontWeight="900" fill="#FFF">TIMED ⚡</text>
        </svg>
      );

    case "science_lab":
      return (
        <svg viewBox="0 0 320 175" className="h-full w-full" role="img" aria-label="Virtual Science Lab illustration">
          <rect width="320" height="175" rx="16" fill="#FFFFFF" />
          <rect width="320" height="175" rx="16" fill="#F2FBF5" opacity="0.55" />

          {/* Floating bubbles */}
          <motion.g
            animate={{ y: [0, -8, 0] }}
            transition={{ duration: 2.3, repeat: Infinity, ease: "easeInOut" }}
          >
            <circle cx="72" cy="24" r="5" fill="#FF6B9E" opacity="0.7" />
            <circle cx="164" cy="18" r="6" fill="#4AA3FF" opacity="0.6" />
            <circle cx="248" cy="24" r="5" fill="#8B5CF6" opacity="0.7" />
          </motion.g>

          {/* Left Smiling Pink Erlenmeyer Flask */}
          <motion.g
            animate={{ rotate: [-2, 2, -2] }}
            transition={{ duration: 2.5, repeat: Infinity, ease: "easeInOut" }}
            style={{ transformOrigin: "72px 135px" }}
          >
            {/* Arms */}
            <path d="M48 98 Q32 88 28 74" stroke="#353535" strokeWidth="2.5" fill="none" strokeLinecap="round" />
            <path d="M96 98 Q110 88 114 74" stroke="#353535" strokeWidth="2.5" fill="none" strokeLinecap="round" />
            {/* Legs */}
            <path d="M58 140 L52 162" stroke="#353535" strokeWidth="2.5" strokeLinecap="round" />
            <path d="M86 140 L92 162" stroke="#353535" strokeWidth="2.5" strokeLinecap="round" />
            {/* Flask glass */}
            <path d="M60 44 L84 44 L84 74 L106 132 Q108 142 98 142 L46 142 Q36 142 38 132 L60 74 Z" fill="#EBF6FF" stroke="#475569" strokeWidth="2.5" />
            {/* Pink liquid */}
            <path d="M48 110 L96 110 L104 132 Q106 140 97 140 L47 140 Q38 140 40 132 Z" fill="#FF5D9E" />
            {/* Rim */}
            <rect x="55" y="38" width="34" height="7" rx="3.5" fill="#C7E6FF" stroke="#475569" strokeWidth="2" />
            {/* Face */}
            <circle cx="64" cy="96" r="2.8" fill="#353535" />
            <circle cx="80" cy="96" r="2.8" fill="#353535" />
            <path d="M67 103 Q72 109 77 103" stroke="#353535" strokeWidth="2.2" fill="none" strokeLinecap="round" />
          </motion.g>

          {/* Center Smiling Blue/Yellow Round Flask */}
          <motion.g
            animate={{ y: [0, -5, 0] }}
            transition={{ duration: 2.1, repeat: Infinity, ease: "easeInOut" }}
          >
            <path d="M132 102 Q118 92 115 78" stroke="#353535" strokeWidth="2.5" fill="none" strokeLinecap="round" />
            <path d="M188 102 Q202 92 205 78" stroke="#353535" strokeWidth="2.5" fill="none" strokeLinecap="round" />
            <path d="M148 136 L142 160" stroke="#353535" strokeWidth="2.5" strokeLinecap="round" />
            <path d="M172 136 L178 160" stroke="#353535" strokeWidth="2.5" strokeLinecap="round" />
            <rect x="148" y="36" width="24" height="36" fill="#EBF6FF" stroke="#475569" strokeWidth="2.5" />
            <rect x="143" y="30" width="34" height="7" rx="3.5" fill="#C7E6FF" stroke="#475569" strokeWidth="2" />
            <circle cx="160" cy="102" r="36" fill="#EBF6FF" stroke="#475569" strokeWidth="2.5" />
            {/* Golden liquid */}
            <path d="M126 112 A36 36 0 0 0 194 112 Z" fill="#FBB03B" />
            {/* Face */}
            <circle cx="150" cy="94" r="3" fill="#353535" />
            <circle cx="170" cy="94" r="3" fill="#353535" />
            <path d="M153 102 Q160 112 167 102 Z" fill="#E65B45" />
          </motion.g>

          {/* Right Smiling Purple Test Tube */}
          <motion.g
            animate={{ rotate: [2, -2, 2] }}
            transition={{ duration: 2.7, repeat: Infinity, ease: "easeInOut" }}
            style={{ transformOrigin: "248px 135px" }}
          >
            <path d="M230 92 Q216 82 214 70" stroke="#353535" strokeWidth="2.5" fill="none" strokeLinecap="round" />
            <path d="M266 92 Q280 82 282 70" stroke="#353535" strokeWidth="2.5" fill="none" strokeLinecap="round" />
            <path d="M240 144 L236 164" stroke="#353535" strokeWidth="2.5" strokeLinecap="round" />
            <path d="M256 144 L260 164" stroke="#353535" strokeWidth="2.5" strokeLinecap="round" />
            <rect x="230" y="42" width="36" height="102" rx="18" fill="#EBF6FF" stroke="#475569" strokeWidth="2.5" />
            <rect x="225" y="36" width="46" height="7" rx="3.5" fill="#C7E6FF" stroke="#475569" strokeWidth="2" />
            {/* Purple liquid */}
            <path d="M232 108 L264 108 L264 126 A16 16 0 0 1 232 126 Z" fill="#8B5CF6" />
            {/* Face */}
            <circle cx="242" cy="84" r="2.8" fill="#353535" />
            <circle cx="254" cy="84" r="2.8" fill="#353535" />
            <path d="M243 92 Q248 98 253 92" stroke="#353535" strokeWidth="2.2" fill="none" strokeLinecap="round" />
          </motion.g>
        </svg>
      );

    case "word_hunt":
      return (
        <svg viewBox="0 0 320 175" className="h-full w-full" role="img" aria-label="Word Hunt illustration">
          <defs>
            <linearGradient id="whBg" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#FFE9C7" />
              <stop offset="100%" stopColor="#FFD29D" />
            </linearGradient>
          </defs>
          <rect width="320" height="175" rx="16" fill="url(#whBg)" />
          {/* Letter grid tiles */}
          {[
            ["A", "T", "O", "M", "S"],
            ["ق", "و", "ت", "C", "E"],
            ["W", "A", "V", "E", "L"],
          ].map((row, r) =>
            row.map((ch, c) => {
              const highlight = (r === 0 && c < 4) || (r === 1 && c < 3);
              return (
                <g key={`${r}-${c}`} transform={`translate(${24 + c * 46}, ${24 + r * 44})`}>
                  <rect
                    width="38"
                    height="38"
                    rx="10"
                    fill={highlight ? (r === 0 ? "#2547C7" : "#52C072") : "#FFFFFF"}
                    stroke="#FFF"
                    strokeWidth="2.5"
                  />
                  <text
                    x="19"
                    y="25"
                    textAnchor="middle"
                    fontSize="16"
                    fontWeight="900"
                    fill={highlight ? "#FFFFFF" : "#353535"}
                  >
                    {ch}
                  </text>
                </g>
              );
            })
          )}
          {/* Animated Magnifying Glass */}
          <motion.g
            animate={{ x: [0, 6, 0], y: [0, -4, 0] }}
            transition={{ duration: 2.5, repeat: Infinity, ease: "easeInOut" }}
          >
            <circle cx="268" cy="76" r="28" fill="#E8F0FF" fillOpacity="0.85" stroke="#E65B45" strokeWidth="6" />
            <line x1="288" y1="98" x2="306" y2="122" stroke="#E65B45" strokeWidth="9" strokeLinecap="round" />
            <text x="268" y="83" textAnchor="middle" fontSize="18" fontWeight="900" fill="#2547C7">اب</text>
          </motion.g>
        </svg>
      );

    case "label_diagram":
      return (
        <svg viewBox="0 0 320 175" className="h-full w-full" role="img" aria-label="Label the Diagram illustration">
          <defs>
            <linearGradient id="ldBg" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#DFF8F5" />
              <stop offset="100%" stopColor="#C4EFE4" />
            </linearGradient>
          </defs>
          <rect width="320" height="175" rx="16" fill="url(#ldBg)" />
          {/* Cute Plant Cell Artwork */}
          <rect x="44" y="24" width="232" height="128" rx="30" fill="#8CD6A0" stroke="#2D7A47" strokeWidth="5" />
          <rect x="58" y="36" width="204" height="104" rx="22" fill="#E4F9EA" stroke="#52C072" strokeWidth="2.5" />
          <ellipse cx="182" cy="90" rx="54" ry="34" fill="#BDE0FF" stroke="#2547C7" strokeWidth="2.5" />
          <circle cx="102" cy="84" r="22" fill="#D5C8FF" stroke="#5B44C6" strokeWidth="2.5" />
          <circle cx="102" cy="84" r="8" fill="#5B44C6" />
          <ellipse cx="234" cy="60" rx="16" ry="9" fill="#3B9D58" />
          <ellipse cx="230" cy="120" rx="16" ry="9" fill="#FF9482" />
          {/* Floating numbered pins */}
          <motion.g
            animate={{ y: [0, -4, 0] }}
            transition={{ duration: 2.2, repeat: Infinity, ease: "easeInOut" }}
          >
            <circle cx="102" cy="54" r="12" fill="#2547C7" stroke="#FFF" strokeWidth="2.5" />
            <text x="102" y="58" textAnchor="middle" fontSize="11" fontWeight="900" fill="#FFF">1</text>
            <circle cx="234" cy="40" r="12" fill="#E65B45" stroke="#FFF" strokeWidth="2.5" />
            <text x="234" y="44" textAnchor="middle" fontSize="11" fontWeight="900" fill="#FFF">2</text>
            <circle cx="182" cy="128" r="12" fill="#FBB03B" stroke="#FFF" strokeWidth="2.5" />
            <text x="182" y="132" textAnchor="middle" fontSize="11" fontWeight="900" fill="#353535">3</text>
          </motion.g>
        </svg>
      );

    case "flashcard_arena":
      return (
        <svg viewBox="0 0 320 175" className="h-full w-full" role="img" aria-label="Flashcard Arena illustration">
          <defs>
            <linearGradient id="fcBg" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#EEE6FF" />
              <stop offset="100%" stopColor="#D9CCFF" />
            </linearGradient>
          </defs>
          <rect width="320" height="175" rx="16" fill="url(#fcBg)" />
          {/* Stacked colorful cards */}
          <rect x="64" y="34" width="176" height="106" rx="18" fill="#52C072" transform="rotate(-7 152 87)" stroke="#FFF" strokeWidth="3" />
          <rect x="74" y="32" width="176" height="106" rx="18" fill="#FBB03B" transform="rotate(5 162 85)" stroke="#FFF" strokeWidth="3" />
          <motion.g
            animate={{ y: [0, -5, 0] }}
            transition={{ duration: 2.4, repeat: Infinity, ease: "easeInOut" }}
          >
            <rect x="72" y="32" width="176" height="106" rx="18" fill="#FFFFFF" stroke="#5B44C6" strokeWidth="3.5" />
            <rect x="92" y="48" width="64" height="18" rx="9" fill="#E8F0FF" />
            <text x="124" y="60" textAnchor="middle" fontSize="9.5" fontWeight="800" fill="#2547C7">FORMULA</text>
            <text x="160" y="96" textAnchor="middle" fontSize="24" fontWeight="900" fill="#2547C7">F = m × a</text>
            <text x="160" y="120" textAnchor="middle" fontSize="11" fontWeight="700" fill="#718875">Tap to flip ✨</text>
          </motion.g>
          <text x="256" y="46" fontSize="20">⭐</text>
          <text x="36" y="142" fontSize="18">⚡</text>
        </svg>
      );

    case "treasure_hunt":
    default:
      return (
        <svg viewBox="0 0 320 175" className="h-full w-full" role="img" aria-label="Knowledge Treasure Hunt illustration">
          <defs>
            <linearGradient id="thBg" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#FFF0C8" />
              <stop offset="100%" stopColor="#FFD8B8" />
            </linearGradient>
          </defs>
          <rect width="320" height="175" rx="16" fill="url(#thBg)" />
          {/* Ocean wave & island */}
          <ellipse cx="160" cy="148" rx="150" ry="38" fill="#7ED6FF" opacity="0.55" />
          <ellipse cx="155" cy="128" rx="122" ry="42" fill="#FBE094" stroke="#E8B84B" strokeWidth="3" />
          {/* Dotted treasure path */}
          <path d="M56 122 Q108 78 156 112 T248 86" fill="none" stroke="#E65B45" strokeWidth="4" strokeDasharray="7 7" strokeLinecap="round" />
          {/* Checkpoints */}
          <circle cx="56" cy="122" r="10" fill="#52C072" stroke="#FFF" strokeWidth="2.5" />
          <text x="56" y="126" textAnchor="middle" fontSize="10" fontWeight="900" fill="#FFF">✓</text>
          <circle cx="156" cy="112" r="11" fill="#2547C7" stroke="#FFF" strokeWidth="2.5" />
          <text x="156" y="116" textAnchor="middle" fontSize="10" fontWeight="900" fill="#FFF">2</text>
          {/* Glowing Golden Treasure Chest */}
          <motion.g
            animate={{ y: [0, -4, 0], scale: [1, 1.04, 1] }}
            transition={{ duration: 2.3, repeat: Infinity, ease: "easeInOut" }}
            style={{ transformOrigin: "248px 82px" }}
          >
            <rect x="218" y="64" width="60" height="42" rx="9" fill="#B5651D" stroke="#6E3B0C" strokeWidth="3" />
            <rect x="218" y="64" width="60" height="16" rx="6" fill="#D9822B" stroke="#6E3B0C" strokeWidth="2.5" />
            <rect x="242" y="75" width="12" height="14" rx="3" fill="#FFD43B" stroke="#6E3B0C" strokeWidth="2" />
            <text x="248" y="54" textAnchor="middle" fontSize="18">✨👑✨</text>
          </motion.g>
          {/* Compass badge */}
          <circle cx="52" cy="44" r="18" fill="#FFF" stroke="#2547C7" strokeWidth="3" />
          <polygon points="52,32 57,44 52,56 47,44" fill="#E65B45" />
        </svg>
      );
  }
}
