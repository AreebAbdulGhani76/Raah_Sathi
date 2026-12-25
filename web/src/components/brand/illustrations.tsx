/** Drawings of Karachi. They are decoration only and say nothing about real buses or stops. */

import { cn } from "cn";

type Tone = "day" | "night";

const TONES = {
  day: {
    far: "#c4dbe5",
    near: "#8fb4c4",
    lit: "#ffffff",
    shade: "#d3e2ea",
    deep: "#a9c3d0",
    hole: "#5b7f92",
    trees: "#2f7f86",
    trees2: "#1b6169",
    road: "#34566a",
    line: "#dfeaf0",
  },
  night: {
    far: "#1a6670",
    near: "#0f4f59",
    lit: "#e4f1f3",
    shade: "#a9c9cf",
    deep: "#7ea7b0",
    hole: "#24505c",
    trees: "#0a4049",
    trees2: "#07323a",
    road: "#0a2836",
    line: "#5d8d97",
  },
} as const;

/** x, width and height of each building, standing on y = 0. */
const FAR = [
  [0, 26, 70],
  [28, 18, 104],
  [48, 30, 62],
  [80, 16, 128],
  [98, 26, 84],
  [126, 22, 146],
  [150, 32, 74],
  [184, 18, 112],
  [204, 28, 88],
  [234, 14, 160],
  [250, 30, 96],
  [282, 22, 66],
  [306, 18, 122],
  [326, 30, 80],
  [358, 20, 138],
  [380, 28, 72],
  [410, 16, 108],
  [428, 32, 90],
  [462, 20, 152],
  [484, 30, 78],
  [516, 18, 118],
  [536, 28, 68],
  [566, 22, 100],
  [590, 30, 82],
  [622, 16, 130],
  [640, 30, 74],
  [672, 22, 110],
  [696, 28, 64],
] as const;
const NEAR = [
  [0, 34, 44],
  [38, 22, 66],
  [64, 40, 36],
  [108, 24, 78],
  [136, 36, 48],
  [176, 20, 88],
  [200, 42, 40],
  [246, 26, 62],
  [276, 38, 50],
  [318, 22, 82],
  [344, 40, 38],
  [388, 26, 70],
  [418, 36, 46],
  [458, 22, 60],
  [484, 40, 42],
  [528, 24, 76],
  [556, 38, 50],
  [598, 22, 64],
  [624, 40, 38],
  [668, 26, 58],
  [698, 26, 44],
] as const;

export function Skyline({ tone, y }: { tone: Tone; y: number }) {
  const colors = TONES[tone];
  return (
    <g>
      {FAR.map(([x, width, height]) => (
        <g key={x} fill={colors.far}>
          <rect x={x} y={y - height} width={width} height={height} rx="1.5" />
          {height > 125 && <rect x={x + width / 2 - 1} y={y - height - 18} width="2" height="18" />}
        </g>
      ))}
      {NEAR.map(([x, width, height]) => (
        <g key={x}>
          <rect x={x} y={y - height} width={width} height={height} rx="1.5" fill={colors.near} />
          {Array.from({ length: Math.floor(height / 14) }, (_, row) => (
            <rect
              key={row}
              x={x + 4}
              y={y - height + 6 + row * 13}
              width={width - 8}
              height="3"
              fill={colors.far}
              opacity="0.7"
            />
          ))}
        </g>
      ))}
    </g>
  );
}

/** Mazar-e-Quaid: a tapering marble cube with a pointed arch on each side, under a dome. */
function Mausoleum({ tone }: { tone: Tone }) {
  const c = TONES[tone];
  return (
    <g>
      <path d="M-20 262h330l14 12h-358z" fill={c.shade} />
      <path d="M-34 274h358v14h-358z" fill={c.deep} />
      {/* The two walls we can see */}
      <path d="M22 104 6 262h176V104z" fill={c.lit} />
      <path d="M182 104v158h102l-16-158z" fill={c.shade} />
      <path d="M18 98h166v10H17z" fill={c.shade} />
      <path d="M184 98h88l1 10h-89z" fill={c.deep} />
      {/* Arches: a frame, then the lattice screen inside */}
      <path d="M52 262v-62c0-24 22-34 43-56 21 22 43 32 43 56v62z" fill={c.shade} />
      <path d="M61 262v-59c0-20 18-29 34-46 16 17 34 26 34 46v59z" fill={c.hole} />
      <path d="M206 262v-60c0-22 12-32 26-52 14 20 26 30 26 52v60z" fill={c.deep} />
      <path d="M212 262v-57c0-18 10-27 20-42 10 15 20 24 20 42v57z" fill={c.hole} />
      <g stroke={c.deep} strokeWidth="1.500" opacity="0.8">
        <path d="M72 188v74M84 170v92M95 160v102M106 170v92M118 188v74M61 214h68M61 230h68M61 246h68" />
        <path d="M222 182v80M232 166v96M242 182v80M212 214h40M212 230h40M212 246h40" />
      </g>
      {/* Drum and dome */}
      <path d="M58 86h172v13H58z" fill={c.shade} />
      <path d="M66 87C58 34 100 4 144 0c44 4 86 34 78 87z" fill={c.lit} />
      <path d="M144 0c44 4 86 34 78 87h-46c14-34 4-68-32-87z" fill={c.shade} />
      <path d="M142.500-22h3V2h-3z" fill={c.deep} />
      <circle cx="144" cy="-22" r="3.500" fill={c.deep} />
    </g>
  );
}

function BusShape({ tone }: { tone: Tone }) {
  const night = tone === "night";
  return (
    <g>
      <ellipse cx="164" cy="122" rx="160" ry="6" fill="#0b2433" opacity="0.18" />
      <rect x="60" y="2" width="120" height="12" rx="5" fill="#b9ced8" />
      <path
        d="M20 10h270c14 0 21 7 24 20l8 42v32a8 8 0 0 1-8 8H14a8 8 0 0 1-8-8V24a14 14 0 0 1 14-14Z"
        fill="#fdfefe"
        stroke="#b9ced8"
        strokeWidth="1.500"
      />
      <path d="M6 78h316v26a8 8 0 0 1-8 8H14a8 8 0 0 1-8-8z" fill="#006d77" />
      <path d="M6 78h316v5H6z" fill="#4fb3b3" />
      {/* Windows */}
      <path d="M16 22h270c9 0 14 4 16 13l6 31H16z" fill="#143c4d" />
      <path d="M262 22h24c9 0 14 4 16 13l6 31h-46z" fill={night ? "#ffe9b0" : "#a8d3df"} />
      {[18, 60, 144, 186].map((x) => (
        <rect
          key={x}
          x={x}
          y="26"
          width="38"
          height="36"
          rx="3"
          fill={night ? "#ffe2a0" : "#5f9fb1"}
        />
      ))}
      <path d="M18 62 40 26h14L32 62zM144 62l22-36h14l-22 36z" fill="#fff" opacity="0.18" />
      {/* Doors */}
      {[102, 228].map((x) => (
        <g key={x}>
          <rect x={x} y="24" width="34" height="84" rx="3" fill="#0f3442" />
          <rect
            x={x + 3}
            y="28"
            width="13"
            height="62"
            rx="2"
            fill={night ? "#ffe2a0" : "#78b3c2"}
          />
          <rect
            x={x + 18}
            y="28"
            width="13"
            height="62"
            rx="2"
            fill={night ? "#ffe2a0" : "#78b3c2"}
          />
        </g>
      ))}
      {/* Lights and mirror */}
      <path d="M312 84h10v11h-10a4 4 0 0 1-4-4v-3a4 4 0 0 1 4-4z" fill="#fff3c4" />
      <rect x="6" y="86" width="5" height="13" rx="2" fill="#e2574c" />
      <path d="M306 28h12a3 3 0 0 1 3 3v14h-6V34h-9z" fill="#143c4d" />
      {[66, 266].map((x) => (
        <g key={x}>
          <path d={`M${x - 22} 112a22 22 0 0 1 44 0z`} fill="#0b2433" />
          <circle cx={x} cy="110" r="16" fill="#1c2f3a" />
          <circle cx={x} cy="110" r="8" fill="#c8d8df" />
          <circle cx={x} cy="110" r="3" fill="#5b7f92" />
        </g>
      ))}
    </g>
  );
}

export function Bus({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 328 130" aria-hidden="true" className={className}>
      <BusShape tone="day" />
    </svg>
  );
}

function Trees({ tone, y }: { tone: Tone; y: number }) {
  const c = TONES[tone];
  return (
    <g>
      {[14, 62, 118, 170, 232, 296, 350, 412, 470, 534, 590, 650, 706].map((x, index) => (
        <ellipse
          key={x}
          cx={x}
          cy={y}
          rx={34 + (index % 3) * 8}
          ry={13 + (index % 4) * 4}
          fill={index % 2 ? c.trees : c.trees2}
        />
      ))}
    </g>
  );
}

/** Skyline, Mazar-e-Quaid and a bus. The bus drives in once when the page opens. */
export function KarachiScene({ tone, className }: { tone: Tone; className?: string }) {
  const c = TONES[tone];
  return (
    <svg
      viewBox="0 0 720 500"
      preserveAspectRatio="xMidYMax slice"
      aria-hidden="true"
      className={cn("overflow-hidden", className)}
    >
      {tone === "day" ? (
        <>
          <circle cx="440" cy="250" r="236" fill="#d3e8f0" />
          <circle cx="440" cy="250" r="180" fill="#e2f1f6" />
          <path
            d="M96 128q9-9 18 0 9-9 18 0M150 96q7-7 14 0 7-7 14 0"
            fill="none"
            stroke="#8fb4c4"
            strokeWidth="2.500"
            strokeLinecap="round"
          />
        </>
      ) : (
        <circle cx="560" cy="96" r="30" fill="#e4f1f3" opacity="0.85" />
      )}
      <Skyline tone={tone} y={392} />
      <g transform="translate(306 104)">
        <Mausoleum tone={tone} />
      </g>
      <Trees tone={tone} y={398} />
      <path d="M0 404h720v96H0z" fill={c.road} />
      <path d="M0 404h720v8H0z" fill={c.shade} />
      <path
        d="M10 474h70M130 474h70M250 474h70M370 474h70M490 474h70M610 474h70"
        stroke={c.line}
        strokeWidth="4"
        strokeLinecap="round"
      />
      <g className="animate-in slide-in-from-left-24 fade-in duration-1000">
        <g transform="translate(58 306) scale(1.160)">
          <BusShape tone={tone} />
        </g>
      </g>
    </svg>
  );
}

/** A low strip of skyline with a bus, for the foot of a page. */
export function SkylineStrip({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 720 200"
      preserveAspectRatio="xMidYMax slice"
      aria-hidden="true"
      className={className}
    >
      <Skyline tone="day" y={168} />
      <Trees tone="day" y={170} />
      <path d="M0 172h720v28H0z" fill="#0f4f59" />
      <g transform="translate(300 116) scale(0.550)">
        <BusShape tone="day" />
      </g>
    </svg>
  );
}

export function BusStopScene({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 420 420" aria-hidden="true" className={className}>
      <circle cx="210" cy="200" r="190" fill="#d9ebf2" />
      <g fill="#a9cdd6">
        <circle cx="86" cy="196" r="44" />
        <circle cx="124" cy="176" r="50" />
        <circle cx="330" cy="190" r="46" />
      </g>
      <g fill="#7ba9b6">
        <rect x="102" y="210" width="8" height="90" />
        <rect x="326" y="220" width="8" height="80" />
      </g>
      <path d="M20 302h380v18H20z" fill="#b9ced8" />
      <path d="M0 320h420v26H0z" fill="#e8f1f5" />
      <path d="M0 346h420v10H0z" fill="#8fb4c4" />
      {/* Shelter */}
      <path d="M62 146h216a10 10 0 0 1 10 10v8H52v-8a10 10 0 0 1 10-10z" fill="#006d77" />
      <path d="M52 164h236v6H52z" fill="#00535b" />
      <rect x="74" y="176" width="192" height="104" fill="#cfe6ee" opacity="0.850" />
      <path
        d="M74 260 158 176h26L100 280H74zM190 280l76-92v32l-50 60z"
        fill="#fff"
        opacity="0.450"
      />
      <g fill="#123047">
        <rect x="64" y="170" width="8" height="150" />
        <rect x="268" y="170" width="8" height="150" />
        <rect x="166" y="170" width="4" height="112" />
      </g>
      <rect x="96" y="262" width="148" height="9" rx="3" fill="#006d77" />
      <rect x="96" y="242" width="148" height="7" rx="3" fill="#4a9ba1" />
      <path d="M108 271h7v49h-7zM225 271h7v49h-7z" fill="#123047" />
      {/* Sign */}
      <rect x="334" y="112" width="8" height="208" fill="#123047" />
      <rect x="308" y="66" width="60" height="68" rx="10" fill="#006d77" />
      <g transform="translate(320 80)" fill="#fff">
        <path
          d="M8 0h20a8 8 0 0 1 8 8v22a5 5 0 0 1-5 5v5h-6v-5H11v5H5v-5a5 5 0 0 1-5-5V8a8 8 0 0 1 8-8zm-2 9v12h24V9H6z"
          fillRule="evenodd"
        />
      </g>
    </svg>
  );
}
