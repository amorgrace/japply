"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useState } from "react";
import { unsubscribe } from "@/lib/api";

/** Needs a click, because mail scanners open every link in an email. */
export function UnsubscribeForm() {
  const token = useSearchParams().get("token") ?? "";
  const [state, setState] = useState<"ask" | "working" | "done" | "failed">("ask");

  async function stop() {
    setState("working");
    try {
      await unsubscribe(token);
      setState("done");
    } catch {
      setState("failed");
    }
  }

  if (state === "done") {
    return (
      <>
        <h1>You&apos;re out</h1>
        <p className="lead">We&apos;ve deleted your email address and choices.</p>
        <Link href="/" className="button">
          Sign up again
        </Link>
      </>
    );
  }
  return (
    <>
      <h1>Stop Japply emails?</h1>
      <p className="lead">This ends every alert for your address and deletes it from our list.</p>
      <button type="button" className="button" disabled={state === "working"} onClick={stop}>
        {state === "working" && <span className="spinner" aria-hidden="true" />}
        Stop emails
      </button>
      <p className="error" role="alert">
        {state === "failed" && "That didn't work. Try again in a minute."}
      </p>
    </>
  );
}
