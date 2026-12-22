// Декоративные иллюстрации для MVP. У фильмов пока нет постеров в API.
function Stars() {
  return <g fill="#fff5da">{Array.from({ length: 130 }, (_, i) =>
    <circle key={i} cx={(i * 197) % 1200} cy={(i * i * 13) % 190} r={i % 3 * .55 + .3}/>)}</g>
}

export function Landscape() {
  return <svg aria-hidden="true" viewBox="0 0 1200 280" preserveAspectRatio="xMaxYMid slice">
    <defs>
      <linearGradient id="sky" x2="0" y2="1">
        <stop stopColor="#352c71"/><stop offset=".46" stopColor="#bc80bd"/>
        <stop offset=".73" stopColor="#ffae91"/><stop offset="1" stopColor="#ffe397"/>
      </linearGradient>
      <linearGradient id="shade">
        <stop stopColor="#201a39"/><stop offset=".3" stopColor="#201a39" stopOpacity=".93"/>
        <stop offset=".7" stopColor="#211840" stopOpacity="0"/>
      </linearGradient>
      <path id="pine" d="M0 0l-7 21 4-2-9 20 6-3-10 20h32L6 36l6 3-9-20 4 2z"/>
    </defs>
    <rect width="1200" height="280" fill="url(#sky)"/>
    <Stars/>
    <circle cx="879" cy="142" r="72" fill="#ffdbac" opacity=".17"/>
    <circle cx="879" cy="142" r="58" fill="#ffedc5"/>
    <path d="M670 100l126-57-120 58M1000 63l70-31-68 33" fill="#ffe2cb"/>
    <path fill="#915893" d="M0 120H500l90 40 95-32 19 6 24-9 99 40 44-7 31 10 126-60 83 21 89-62v213H0Z"/>
    <path fill="#5a4083" d="M0 110H490l100 38 44-8 119 35 33-4 86 23 98-30 20 4 100-53 40 12 70-35v188H0Z"/>
    <path fill="#342960" d="M0 110H510l149 62 56 6 113 40 116-21 124-50 132-3v136H0Z"/>
    <path fill="#191832" d="M0 126H480l159 70 107 34 134 16 117-37 117-22 86-47v140H0Z"/>
    <g fill="#191832">{Array.from({length: 90}, (_, i) => {
      const x = 485 + i * 8
      const scale = .24 + ((i * 17) % 13) / 15 + Math.abs(x - 865) / 540
      return <use key={i} href="#pine" transform={`translate(${x} ${266 - Math.abs(x - 855) * .28 - scale * 52}) scale(${scale})`}/>
    })}</g>
    <g fill="#14132a" transform="translate(957 134)">
      <path d="M0 76L7 30H3V10L-2 12 17 0 36 12 31 10V30H27L34 76H29L17 58 5 76ZM10 34L17 48 24 34ZM8 40L5 69 15 53ZM26 40L19 53 29 69Z" fillRule="evenodd"/>
      <path d="M6 14h6v10H6zm8 0h6v10h-6zm8 0h6v10h-6z" fill="#ffcf89"/>
    </g>
    <rect width="1200" height="280" fill="url(#shade)"/>
  </svg>
}

const palettes = [
  ['#152439', '#f4c18c'], ['#ed9089', '#ffedca'], ['#311c57', '#f55d86'],
  ['#385f65', '#c4e5cf'], ['#31333a', '#ded8c4'],
]

export function Cover({ variant }: { variant: number }) {
  const [ink, paper] = palettes[variant]
  return <svg viewBox="0 0 220 290" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
    <rect width="220" height="290" fill={paper}/>
    {variant === 0 && <>
      <rect width="220" height="290" fill={ink}/>
      <Stars/>
      <g transform="rotate(-23 110 130)" fill="none" stroke={paper}>
        {[51,55,57,61,68,76].map(r => <circle key={r} cx="110" cy="130" r={r} strokeWidth={r === 55 ? 6 : 1} opacity={55/r}/>)}
        {[6,10,14,18,24].map(r => <ellipse key={r} cx="110" cy="130" rx="161" ry={r}/>)}
      </g>
      <path fill="#080f1c" d="M0 218l31 14 31 2 47 15 76-23 35 4v60H0Z"/>
    </>}
    {variant === 1 && <>
      <circle cx="110" cy="105" r="83" fill="#ffc0a6"/>
      {[0,1,2,3,4].map(i => {
        const y = [146,109,75,109,146][i]
        return <g key={i} transform={`translate(${i * 44} ${y})`}>
          <rect width="44" height="220" fill={ink}/>
          <path d="M0 0L22-34 44 0Z" fill="#853f59"/>
          {[12,42,72,102,132,162].map(top =>
            <rect key={top} x="14" y={top} width="16" height="23" rx="7" stroke={paper} strokeWidth="4" fill="#752f49"/>)}
        </g>
      })}
      <path d="M0 254h220v36H0Z" fill="#bd5367"/>
    </>}
    {variant === 2 && <>
      <rect width="220" height="290" fill={ink}/>
      <circle cx="110" cy="121" r="75" fill={paper}/>
      {Array.from({length: 10}, (_, i) => <rect key={i} y={105+i*10} height={i*.8} width="220" fill={ink}/>)}
      <path fill="#151431" d="M0 81h25v42h19v-12h14v47h19v19h64v-34h18v-35h14v17h12V74h22v52h13v164H0Z"/>
      <path stroke={paper} strokeWidth="3" d="M0 290l99-105M220 290l-99-105M110 290V185" strokeDasharray="22 8"/>
    </>}
    {variant === 3 && <>
      <circle cx="115" cy="124" r="94" fill="#edf1cf"/>
      <ellipse cx="110" cy="118" rx="32" ry="87" transform="rotate(19 110 118)" fill={ink}/>
      {[0,1,2].map(i => <path key={i} transform={`translate(0 ${i*25})`} opacity={.4+i*.3} fill={ink} d="M0 190l48 7 76 25 96-45v113H0Z"/>)}
    </>}
    {variant === 4 && <>
      <path fill="#faf2d6" d="M123 119L0 40v70Z"/>
      <path fill={ink} d="M92 242l21-112h-4v-5h5v-15l-4-1 15-13 15 13-4 1v15h5v5h-4l21 112Z"/>
      <rect x="118" y="112" width="14" height="11" fill="white"/>
      <path d="M0 255l65-16 20-21 50-8 45 11 40 35v34H0Z" fill="#161c25"/>
      <path d="M30 148l12 7 12-10m-3 22 9 5 9-8" stroke={ink} strokeWidth="3" fill="none"/>
    </>}
  </svg>
}
