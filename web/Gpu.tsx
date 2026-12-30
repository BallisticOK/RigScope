// Technical illustration. All geometry is local and independent of benchmark data.
export function Gpu() {
  return (
    <svg
      className="gpu"
      viewBox="0 0 680 425"
      aria-hidden="true"
      fill="none"
      stroke="#62ebd1"
      strokeWidth="1.2"
    >
      <defs>
        <linearGradient id="metal" x2=".8" y2="1">
          <stop stopColor="#20655e" />
          <stop offset=".5" stopColor="#0f312f" />
          <stop offset="1" stopColor="#061a1d" />
        </linearGradient>
        <linearGradient id="blade" x2=".65" y2=".9">
          <stop stopColor="#4db6a0" />
          <stop offset="1" stopColor="#102c30" />
        </linearGradient>
        <g id="rotor">
          <circle r="104" fill="#061b1c" />
          {[100, 93, 84].map((r) => (
            <circle key={r} r={r} opacity=".55" />
          ))}
          {Array.from({ length: 48 }, (_, i) => (
            <path
              key={i}
              transform={`rotate(${i * 7.5})`}
              d="M0 -98v6"
              opacity=".6"
            />
          ))}
          {Array.from({ length: 11 }, (_, i) => (
            <path
              key={i}
              transform={`rotate(${(i * 360) / 11})`}
              d="M-7 -22Q-51 -53 -18 -88Q5 -94 24 -85Q-15 -65 5 -23Z"
              fill="url(#blade)"
            />
          ))}
          <circle r="28" fill="url(#metal)" />
          <circle r="23" />
          <path strokeWidth="4" d="M-13 7l8 -15M-4 7l8 -15M5 7l8 -15" />
        </g>
      </defs>
      <g opacity=".44" strokeDasharray="4 6">
        <path d="M26 214H654M340 20V406" />
        <circle cx="340" cy="214" r="182" />
      </g>
      <g transform="matrix(.94 -.265 .24 .84 82 188)">
        <path d="M0 0L-45 -43H436L480 0Z" fill="#113e3d" />
        {Array.from({ length: 75 }, (_, i) => (
          <path key={i} d={`M${i * 6 - 29} -38l31 31`} opacity=".5" />
        ))}
        <path d="M0 0L-45 -43V197L0 240Z" fill="#102f30" />
        <path d="M-50 -60h-28v9h21v270l47 41v-10l-40 -36z" fill="#22625b" />
        <path d="M49 240v21h33v-21m9 0v21h161v-21" fill="#69cfaa" />
        {Array.from({ length: 31 }, (_, i) => (
          <path
            key={i}
            d={`M${96 + i * 5} 244v16`}
            stroke="#0d2727"
            strokeWidth="2"
          />
        ))}
        <path d="M0 0H480V220L460 240H0Z" fill="url(#metal)" strokeWidth="2" />
        <path d="M9 39L41 8H197L240 45L282 8H440L471 40V200L438 232H284L240 195L197 232H40L9 201Z" />
        {[122, 358].map((x) => (
          <use key={x} href="#rotor" x={x} y="120" />
        ))}
        {[15, 240, 462].map((x) => (
          <g key={x}>
            <circle cx={x} cy="15" r="4" />
            <circle cx={x} cy="221" r="4" />
          </g>
        ))}
        {Array.from({ length: 7 }, (_, i) => (
          <path key={i} d={`M232 ${92 + i * 10}l16 -10`} strokeWidth="3" />
        ))}
      </g>
    </svg>
  );
}
