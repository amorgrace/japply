import { type CSSProperties, Fragment } from "react";
import styles from "./journey.module.css";

/**
 * One long view of Italy, from the Alps to the Bay of Naples. Each layer is 100 units tall and has
 * four stops. Moving on slides every layer to its next stop, the near ones further than the far.
 */
const LAYERS = {
  far: { width: 650, first: 195, gap: 86.67 },
  middle: { width: 1300, first: 200, gap: 300 },
  near: { width: 1700, first: 196, gap: 430 },
};

/** Beige paper cut in layers, with the colours of the Italian flag for the sun, sails and landmarks. */
const COLOURS = {
  distant: "#dcc7a1",
  distantShade: "#cfb78c",
  hill: "#c6a97a",
  slope: "#a98a5b",
  ink: "#33261a",
  wall: "#fbf4e6",
  shade: "#e3d3b4",
  snow: "#fbf4e6",
  roof: "#8a6b43",
  green: "#008c45",
  white: "#fffdf7",
  red: "#cd212a",
  window: "#6d5334",
  sea: "#7fae93",
};

function Layer({ name, stop, children }: {
  name: keyof typeof LAYERS;
  stop: number;
  children: React.ReactNode;
}) {
  const { width, first, gap } = LAYERS[name];
  return (
    <svg
      className={styles.layer}
      viewBox={`0 0 ${width} 100`}
      style={
        {
          aspectRatio: `${width} / 100`,
          "--centre": `${(-100 * (first + gap * stop)) / width}%`,
        } as CSSProperties
      }
    >
      {children}
    </svg>
  );
}

function Peak({ x, top, half }: { x: number; top: number; half: number }) {
  const at = (side: number, drop: number) =>
    `${x + (side * half * drop) / (100 - top)} ${top + drop}`;
  return (
    <>
      <path fill={COLOURS.distant} d={`M${x - half} 100 ${x} ${top} ${x + half} 100Z`} />
      <path fill={COLOURS.distantShade} d={`M${x} ${top} ${x + half} 100H${x + half * 0.15}L${x + 3} ${top + 30}Z`} />
      <path
        fill={COLOURS.snow}
        d={`M${x} ${top} ${at(1, 17)} ${x + 3.5} ${top + 12} ${x} ${top + 19} ${x - 3} ${top + 12} ${at(-1, 16)}Z`}
      />
    </>
  );
}

function Cypress({ x, base, height }: { x: number; base: number; height: number }) {
  const w = height * 0.13;
  return (
    <path
      fill={COLOURS.ink}
      d={`M${x} ${base - height}C${x + w * 1.5} ${base - height * 0.55} ${x + w * 1.3} ${base} ${x} ${base}S${x - w * 1.5} ${base - height * 0.55} ${x} ${base - height}Z`}
    />
  );
}

function Pine({ x, base, height }: { x: number; base: number; height: number }) {
  const top = base - height;
  return (
    <g fill={COLOURS.ink}>
      <path d={`M${x - 1.2} ${base}l.6-${height * 0.75}-7-8 1-1 7 6 7-7 1 1-7 9 .6 ${height * 0.75}Z`} />
      <path
        d={`M${x - 20} ${top + 13}c-3-7 6-9 8-9 3-7 21-7 24 0 5 0 11 4 8 9-10 4-30 4-40 0Z`}
      />
    </g>
  );
}

function House({ x, base, width, height }: {
  x: number;
  base: number;
  width: number;
  height: number;
}) {
  const top = base - height;
  return (
    <g>
      <path fill={COLOURS.wall} d={`M${x} ${top}h${width}v${height}h-${width}z`} />
      <path fill={COLOURS.shade} d={`M${x + width * 0.68} ${top}h${width * 0.32}v${height}h-${width * 0.32}z`} />
      <path fill={COLOURS.roof} d={`M${x - 1} ${top}l${width * 0.3}-4h${width * 0.4}l${width * 0.3 + 2} 4z`} />
      {[0.2, 0.5].map((at) => (
        <path key={at} fill={COLOURS.window} d={`M${x + width * at} ${top + 3.5}h1.600v2.800h-1.600z`} />
      ))}
    </g>
  );
}

function Florence() {
  return (
    <g>
      {/* Cathedral */}
      <path fill={COLOURS.wall} d="M352 56h54v26h-54z" />
      <path fill={COLOURS.roof} d="M349 56l4-5h50v5z" />
      {[358, 366, 374, 382].map((x) => (
        <circle key={x} cx={x + 1.5} cy="65" r="2.1" fill={COLOURS.window} />
      ))}
      <path fill={COLOURS.wall} d="M394 47h44v35h-44z" />
      <path fill={COLOURS.shade} d="M426 47h12v35h-12z" />
      {[401, 413, 425].map((x) => (
        <circle key={x} cx={x + 2} cy="54" r="2.6" fill={COLOURS.window} />
      ))}
      <path fill={COLOURS.green} d="M394 47c0-17 9-29 22-33-7 7-11 18-11 33Z" />
      <path fill={COLOURS.white} d="M416 14c-7 7-11 18-11 33h22c0-15-4-26-11-33Z" />
      <path fill={COLOURS.red} d="M416 14c13 4 22 16 22 33h-11c0-15-4-26-11-33Z" />
      <path
        fill="none"
        stroke={COLOURS.shade}
        strokeWidth="1"
        d="M416 14c-7 7-11 18-11 33M416 14c7 7 11 18 11 33M416 14v33"
      />
      <path fill={COLOURS.wall} d="M413 6h6v9h-6zM412 6l4-5 4 5z" />
      {/* Bell tower */}
      <path fill={COLOURS.wall} d="M334 20h13v62h-13z" />
      <path fill={COLOURS.shade} d="M343 20h4v62h-4z" />
      <path fill={COLOURS.roof} d="M332 18h17v3h-17z" />
      {[25, 38, 51].map((y) => (
        <path key={y} fill={COLOURS.window} d={`M338 ${y + 8}v-5a1.8 1.8 0 0 1 3.6 0v5z`} />
      ))}
      <House x={438} base={82} width={16} height={15} />
      <House x={318} base={84} width={15} height={17} />
      <House x={455} base={85} width={14} height={11} />
      <House x={302} base={86} width={14} height={11} />
    </g>
  );
}

function Rome() {
  const tier = (y: number, from: number, to: number) =>
    Array.from({ length: Math.floor((to - from) / 9) }, (_, index) => {
      const x = from + 3 + index * 9;
      return (
        <path
          key={`${y}-${x}`}
          fill={x > 612 ? COLOURS.roof : COLOURS.window}
          d={`M${x} ${y + 11}v-6a2.7 2.7 0 0 1 5.4 0v6z`}
        />
      );
    });
  return (
    <g>
      <path fill={COLOURS.wall} d="M548 84V40c18-4 48-5 66-3l3 13 10 1 2 14h14l9 3v16Z" />
      <path fill={COLOURS.shade} d="M610 84V37l4 0 3 13 10 1 2 14h14l9 3v16Z" />
      <path fill="url(#flag)" d="M546 39c20-5 50-6 69-3l.6 2.600c-19-2-49-1-68 3Z" />
      <path fill={COLOURS.roof} d="M548 53.500c25-2 55-2 79-1v2c-24-1-54-1-79 1ZM548 68.500h95v2h-95z" />
      {tier(41, 550, 616)}
      {tier(56, 550, 628)}
      {tier(71, 550, 652)}
    </g>
  );
}

/** Green, white and red side by side, across whatever it fills. */
function Flag() {
  const stripes = [COLOURS.green, COLOURS.white, COLOURS.red];
  return (
    <linearGradient id="flag">
      {stripes.map((colour, index) => (
        <Fragment key={colour}>
          <stop offset={index / 3} stopColor={colour} />
          <stop offset={(index + 1) / 3} stopColor={colour} />
        </Fragment>
      ))}
    </linearGradient>
  );
}

export function Landscape({ stop }: { stop: number }) {
  return (
    <div className={styles.landscape} aria-hidden="true">
      <div className={styles.sun} style={{ "--stop": stop } as CSSProperties} />
      <Layer name="far" stop={stop}>
        <Peak x={-95} top={30} half={70} />
        <Peak x={0} top={20} half={76} />
        <Peak x={70} top={34} half={62} />
        <Peak x={262} top={40} half={50} />
        <Peak x={128} top={18} half={66} />
        <Peak x={218} top={12} half={70} />
        <Peak x={172} top={30} half={48} />
        <path
          fill={COLOURS.distant}
          d="M240 100c20-34 48-44 78-38s44 14 70 8 24 4 40 2l27-28c3-4 7-4 9 0l5 3 34 34c30 12 90 6 147 8v20Z"
        />
        <path fill={COLOURS.distantShade} d="M464 45l5 2 34 34c14 5 30 6 50 6l-60 13c-18-20-26-36-29-55Z" />
      </Layer>
      <Layer name="middle" stop={stop}>
        <defs>
          <Flag />
        </defs>
        <path
          fill={COLOURS.hill}
          d="M-400 80c90-34 260-26 400-6 60-22 110-20 160-6s110 10 190 2 170-14 280 2 150-4 250 2 160 10 260 12h260v14H-400Z"
        />
        {/* Lake and village */}
        <path fill={COLOURS.sea} d="M60 100c10-9 60-13 140-13s150 6 170 13Z" />
        <path fill={COLOURS.wall} d="M226 40h9v44h-9z" />
        <path fill={COLOURS.shade} d="M232 40h3v44h-3z" />
        <path fill="url(#flag)" d="M224.5 40l6-14 6 14z" />
        <path fill={COLOURS.window} d="M229 52v-5a1.5 1.5 0 0 1 3 0v5z" />
        <House x={236} base={86} width={22} height={22} />
        <House x={208} base={87} width={17} height={16} />
        <House x={259} base={88} width={16} height={14} />
        <House x={191} base={88} width={15} height={11} />
        <g transform="translate(100 0)">
          <Florence />
        </g>
        <path
          fill={COLOURS.slope}
          d="M340 100c30-20 100-22 170-18s110 8 170 7 130-8 190-4 80 9 120 15Z"
        />
        <g transform="translate(200 0)">
          <Rome />
        </g>
        {/* Bay of Naples */}
        <g transform="translate(300 0)">
          <path fill={COLOURS.sea} d="M690 100c4-8 20-14 60-14h650v14Z" />
          <path fill={COLOURS.slope} d="M680 100c6-30 26-40 50-37 22 3 40 14 50 25l-10 12Z" />
          <House x={698} base={76} width={14} height={13} />
          <House x={713} base={73} width={13} height={15} />
          <House x={727} base={76} width={15} height={14} />
          <House x={706} base={89} width={16} height={13} />
          <House x={723} base={90} width={15} height={14} />
          <House x={739} base={89} width={15} height={12} />
          <House x={755} base={92} width={13} height={9} />
        </g>
      </Layer>
      <Layer name="near" stop={stop}>
        <path
          fill={COLOURS.ink}
          d="M-500 97c160-14 340-10 500-7 80-8 150-4 260 0s180-10 330-8 190 10 330 6 210-6 320 0 130 8 180 12H-500Z"
        />
        <Cypress x={92} base={92} height={52} />
        <Cypress x={112} base={92} height={38} />
        <Cypress x={300} base={90} height={44} />
        <Cypress x={534} base={85} height={34} />
        <Cypress x={552} base={85} height={46} />
        <Cypress x={712} base={88} height={56} />
        <Cypress x={734} base={89} height={40} />
        <Pine x={968} base={91} height={56} />
        <Pine x={1176} base={92} height={46} />
        {/* Boat */}
        <g transform="translate(282 0)">
          <path fill={COLOURS.white} d="M1216 88V46c14 12 21 26 23 42Z" />
          <path fill={COLOURS.red} d="M1228.2 88V59.3C1234.3 68 1237.7 77.6 1239 88Z" />
          <path fill={COLOURS.green} d="M1212 88V54c-10 10-15 21-17 34Z" />
          <path fill={COLOURS.ink} d="M1188 90h58c-4 7-8 9-14 9h-32c-6 0-10-3-12-9ZM1213 44h2v46h-2z" />
        </g>
      </Layer>
    </div>
  );
}
