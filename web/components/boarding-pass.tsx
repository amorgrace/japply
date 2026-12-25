import { PisaPicture } from "@/components/pisa-picture";

const BARS = 46;

/** Bar widths that change with every letter typed. Decoration only, it can't be scanned. */
function barWidths(text: string) {
  let seed = 7;
  for (const letter of text) seed = (seed * 31 + letter.charCodeAt(0)) >>> 0;
  return Array.from({ length: BARS }, () => {
    seed = (Math.imul(seed, 1103515245) + 12345) >>> 0;
    return 1 + ((seed >>> 16) % 4);
  });
}

function Field({ label, value }: { label: string; value: string }) {
  return (
    <div className="pass-field">
      <dt>{label}</dt>
      <dd>
        {/* A new key per value lets each one slide in when it lands on the pass. */}
        <span key={label === "Send calls to" ? String(!!value) : value} className="pass-value">
          {value}
        </span>
      </dd>
    </div>
  );
}

export function BoardingPass({ course, email, torn }: {
  course: string;
  email: string;
  torn: boolean;
}) {
  return (
    <div className="pass" data-torn={torn} aria-hidden="true">
      <div className="pass-main">
        <PisaPicture />
        <div className="pass-body">
          <p className="pass-destination">Italy</p>
          <dl>
            <Field label="Course" value={course} />
            <Field label="Degree" value="MSc" />
            <Field label="Send calls to" value={email} />
          </dl>
        </div>
      </div>
      <div className="pass-stub">
        <svg className="barcode" viewBox={`0 0 ${BARS * 5} 40`} preserveAspectRatio="none">
          {barWidths(course + email).map((width, index) => (
            <rect key={index} x={index * 5} width={width} height="40" />
          ))}
        </svg>
      </div>
    </div>
  );
}
