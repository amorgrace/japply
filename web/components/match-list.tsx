"use client";

import { useState } from "react";
import type { Match, Matches } from "@/lib/api";

const FIRST_SHOWN = 8;
const TAUGHT_IN = { en: "Taught in English", it: "Taught in Italian", mixed: "Partly in English" };

function isWatched(match: Match) {
  return match.watched;
}

function day(iso: string) {
  return new Intl.DateTimeFormat("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(iso));
}

function status({ status, opens, closes }: Match) {
  if (status === "open") return closes ? `Open until ${day(closes)}` : "Open now";
  if (status === "upcoming" && opens) return `Opens ${day(opens)}`;
  if (status === "closed" && closes) return `Closed ${day(closes)}`;
  return closes ? `Closes ${day(closes)}` : "Check the site for dates";
}

function Section({ title, note, matches }: { title: string; note?: string; matches: Match[] }) {
  const [all, setAll] = useState(false);
  const shown = all ? matches : matches.slice(0, FIRST_SHOWN);

  return (
    <section>
      <h2>{title}</h2>
      {note && <p className="note">{note}</p>}
      <ul>
        {shown.map((match, index) => (
          <li key={index}>
            <div>
              <h3>{match.school}</h3>
              <p>{match.course}</p>
              {match.language && <p className="detail">{TAUGHT_IN[match.language]}</p>}
              {!match.watched && <p className="detail">No alerts from this one yet</p>}
            </div>
            <p className="status" data-status={match.status}>
              {status(match)}
            </p>
            <a href={match.url} target="_blank" rel="noopener noreferrer">
              {match.is_course_page ? "Course page" : "University site"}
              <span className="sr-only"> for {match.school} (opens in a new tab)</span>
            </a>
          </li>
        ))}
      </ul>
      {!all && matches.length > FIRST_SHOWN && (
        <button type="button" className="button quiet" onClick={() => setAll(true)}>
          Show all {matches.length}
        </button>
      )}
    </section>
  );
}

export function MatchList({ matches: { course, exact, related } }: { matches: Matches }) {
  if (!exact.length && !related.length) return null;
  return (
    <div className="matches" id="matches">
      <div className="matches-inner">
        {exact.length > 0 && <Section title={`${course} in Italy`} matches={exact} />}
        {related.length > 0 && (
          <Section
            title={exact.length ? "Related courses" : `Close to ${course}`}
            note={
              exact.length
                ? related.every(isWatched)
                  ? "You'll get alerts for these too."
                  : undefined
                : `No university on our list teaches an MSc in ${course} yet. These come closest.`
            }
            matches={related}
          />
        )}
        <p className="note">Confirm every date on the official page before you apply.</p>
      </div>
    </div>
  );
}
