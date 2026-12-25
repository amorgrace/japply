"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Landscape } from "@/components/journey/landscape";
import { MatchList } from "@/components/match-list";
import { SiteHeader } from "@/components/site-header";
import { SuccessTick } from "@/components/success-tick";
import { ApiError, confirm, getMatches, type Matches } from "@/lib/api";

type State =
  { name: "working" | "expired" | "failed" } | { name: "done"; course: string; matches?: Matches };

export function ConfirmResult() {
  const token = useSearchParams().get("token") ?? "";
  const [state, setState] = useState<State>({ name: "working" });

  useEffect(() => {
    let stale = false;
    async function run() {
      try {
        const { course } = await confirm(token);
        const matches = await getMatches(course).catch(() => undefined);
        if (!stale) setState({ name: "done", course, matches });
      } catch (error) {
        const expired = error instanceof ApiError && error.status === 404;
        if (!stale) setState({ name: expired ? "expired" : "failed" });
      }
    }
    run();
    return () => {
      stale = true;
    };
  }, [token]);

  return (
    <>
      <div className="short-page">
        <Landscape stop={3} />
        <SiteHeader />
        <main className="message" aria-live="polite">
          {state.name === "working" && (
            <>
              <h1>Confirming…</h1>
              <p className="lead">This takes a few seconds.</p>
              <div className="loading-bar" aria-hidden="true" />
            </>
          )}
          {state.name === "done" && (
            <>
              <h1 className="success-title">
                <SuccessTick />
                You&apos;re in
              </h1>
              <p className="lead">
                We&apos;ll email you when {state.course} calls in Italy open or change. Every email
                has a link to stop.
              </p>
            </>
          )}
          {state.name === "expired" && (
            <>
              <h1>This link no longer works</h1>
              <p className="lead">Links stop working after a week, or once you unsubscribe.</p>
              <Link href="/" className="button">
                Sign up again
              </Link>
            </>
          )}
          {state.name === "failed" && (
            <>
              <h1>We couldn&apos;t confirm that</h1>
              <p className="lead">Your link is still good. Reload this page in a minute.</p>
            </>
          )}
        </main>
      </div>
      {state.name === "done" && state.matches && <MatchList matches={state.matches} />}
    </>
  );
}
