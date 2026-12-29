import React from "react";

// A fixed seed keeps the tree line still when the sensor refreshes.
function forest(seed, count, height, baseline) {
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  return Array.from({ length: count }, (_, i) => {
    const x = (i * 610) / count;
    const h = height * (0.2 + random()) * (0.35 + x / 700);
    return (
      <use
        key={i}
        href="#fir"
        transform={`translate(${x} ${baseline(x) + 3}) scale(${h / 100})`}
      />
    );
  });
}
const ridge = (x) => 204 - x * 0.09 + 14 * Math.sin(x / 71);
const valley = (x) => 224 - x * 0.08 - 15 * Math.cos(x / 120);
const slope = (x) => 245 - (x * x) / 4050;
function Trees({ line, color, size, seed }) {
  const points = Array.from({ length: 61 }, (_, i) =>
    [i * 10, line(i * 10)].join(","),
  );
  return (
    <g fill={color}>
      <polygon points={`0,260 ${points.join(" ")} 600,260`} />
      {forest(seed, 205, size, line)}
    </g>
  );
}

export default React.memo(function Alpine() {
  return (
    <svg
      className="alpine"
      viewBox="0 0 600 240"
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      <defs>
        <path
          id="fir"
          d="M0 -100L-8 -68 -4 -71 -14 -47 -8 -51 -18 -26 -11 -30 -23 -4 -3 -9 -3 0 3 0 3 -9 22 -4 11 -31 18 -26 8 -52 14 -47 4 -72 8 -68Z"
        />
        <linearGradient id="sky" x2="0" y2="1">
          <stop stopColor="#9ecbff" />
          <stop offset=".7" stopColor="#f3fcff" />
        </linearGradient>
      </defs>
      <path fill="url(#sky)" d="M0 0H600V240H0Z" />
      <circle cx="441" cy="75" r="47" fill="#fffbea" />
      <path
        fill="white"
        opacity=".7"
        d="M96 66l112 -9 30 4 55 2zM422 53l81 -10 55 6 42 -2v5zM302 90l90 -5 20 5z"
      />
      <path
        fill="#accff6"
        d="M0 165L90 117 111 123 171 80 196 99 226 90 298 135 355 91 398 113 475 72 508 96 580 48 600 69V240H0Z"
      />
      <path
        fill="#eefaff"
        d="M113 123l58 -43 25 19 30 -9 -31 22 -8 -9 -11 5 -6 -15 -14 19 2 -9zM398 113l77 -41 33 24 -30 -12 4 11 -15 -8z"
      />
      <path
        fill="#669fe6"
        d="M0 226L143 143 166 136 227 94 245 102 273 80 291 76 336 27 353 46 363 49 387 83 403 87 444 124 490 107 557 130 600 91V240H0Z"
      />
      <path
        fill="#f5fcff"
        d="M143 143l84 -49 18 8 28 -22 18 -4 45 -49 17 19 10 3 24 34 16 4 41 37 -48 -24 -9 4 -35 -42 6 22 -15 -15 -6 -27 -29 55 5 -18 -26 32 5 -19 -20 7 -47 38 24 -31 -32 15 11 -15z"
      />
      <path
        fill="#3479ce"
        d="M336 27l18 22 9 1 26 36 14 1 32 30 -40 -21 -9 -5 -28 -34 -9 -2zM336 44l8 30 19 26 -7 -19 38 38 37 9 51 50 -95 -21 -41 -37 11 22 -29 -34 7 -27 -12 9zM309 99l-7 24 -38 31 19 -29 -4 13z"
      />
      <path fill="#8fbcf1" d="M40 190l98 -60 24 9 28 -8 59 27 32 24 -189 42z" />
      <path
        fill="#427ecc"
        d="M326 192l84 -58 28 -5 50 -33 12 4 58 -42 42 30v140z"
      />
      <path
        fill="#e0f4ff"
        d="M438 129l50 -33 12 4 58 -42 42 30 -42 -17 -12 25 1 -16 -24 24 6 -12 -37 25 -4 -11z"
      />
      <Trees line={ridge} size={16} color="#407fcb" seed={21} />
      <Trees line={valley} size={29} color="#2057a6" seed={53} />
      <Trees line={slope} size={48} color="#123e80" seed={85} />
      <g fill="#0b2b60">
        <use href="#fir" transform="translate(546 211) scale(1.02)" />
        <use href="#fir" transform="translate(583 212) scale(1.35)" />
        <path d="M360 240Q515 215 600 172V240Z" />
      </g>
    </svg>
  );
});
