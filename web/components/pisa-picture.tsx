const FLOORS = 6;
const FLOOR = 27;
const ARCHES = [-34, -21, -7, 7, 21, 34];

export function PisaPicture() {
  return (
    <svg className="pass-picture" viewBox="0 0 400 250" preserveAspectRatio="xMidYMax slice">
      <defs>
        <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#1557c0" />
          <stop offset="1" stopColor="#6fb4ee" />
        </linearGradient>
        <linearGradient id="stone" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stopColor="#fffdf6" />
          <stop offset=".55" stopColor="#f3ead6" />
          <stop offset="1" stopColor="#c9b894" />
        </linearGradient>
      </defs>
      <path fill="url(#sky)" d="M0 0h400v250H0z" />
      <circle cx="96" cy="74" r="31" fill="#ffd100" />
      <path
        fill="#fff"
        opacity=".92"
        d="M22 132h104a13 13 0 0 0 0-26h-6a24 24 0 0 0-45-9 17 17 0 0 0-26 10H22a12.500 12.500 0 0 0 0 25Z"
      />
      <path fill="#3f86cf" d="M0 206c50-26 92-30 140-14s96 2 140-12 86-10 120 4v66H0Z" />
      <path fill="#1f7a4d" d="M0 224c70-22 140-16 210-8s130-6 190-14v48H0Z" />
      {/* Cypress trees */}
      {[
        [34, 62],
        [58, 78],
        [352, 70],
        [378, 54],
      ].map(([x, height]) => (
        <path
          key={x}
          fill="#0f5636"
          d={`M${x} ${236 - height}c11 24 13 ${height - 24} 0 ${height}c-13 0-11-${height - 24} 0-${height}Z`}
        />
      ))}
      <path fill="#0f5636" opacity=".55" d="M222 238h120l44 12H214Z" />
      <g transform="translate(28 28.700) rotate(5 232 238) scale(.88)">
        <path fill="url(#stone)" d="M184 210h96v29h-96z" />
        {ARCHES.map((x) => (
          <path
            key={x}
            d={`M${232 + x * 1.08 - 5} 239v-15a5 5 0 0 1 10 0v15`}
            fill="#b3a07a"
          />
        ))}
        {Array.from({ length: FLOORS }, (_, floor) => {
          const top = 210 - (floor + 1) * FLOOR;
          return (
            <g key={floor}>
              <path fill="url(#stone)" d={`M189 ${top}h86v${FLOOR}h-86z`} />
              {ARCHES.map((x) => (
                <path
                  key={x}
                  fill="#8d7a56"
                  d={`M${232 + x - 4.2} ${top + 24}v-12a4.200 4.200 0 0 1 8.400 0v12z`}
                />
              ))}
              <path fill="#fffdf6" d={`M185 ${top + 24}h94v4h-94z`} />
              <path fill="#a8956d" opacity=".5" d={`M248 ${top + 24}h31v4h-31z`} />
            </g>
          );
        })}
        <path fill="#fffdf6" d="M185 46h94v5h-94z" />
        <path fill="url(#stone)" d="M200 20h64v26h-64z" />
        {[-20, 0, 20].map((x) => (
          <path
            key={x}
            fill="#8d7a56"
            d={`M${232 + x - 5} 46V34a5 5 0 0 1 10 0v12z`}
          />
        ))}
        <path fill="#fffdf6" d="M196 16h72v5h-72z" />
      </g>
    </svg>
  );
}
