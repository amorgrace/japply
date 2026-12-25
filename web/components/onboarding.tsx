"use client";

import Link from "next/link";
import { type ReactNode, useEffect, useRef } from "react";
import { BoardingPass } from "@/components/boarding-pass";
import { MatchList } from "@/components/match-list";
import { SiteHeader } from "@/components/site-header";
import { LAST_STEP, summary, useSignUp } from "@/lib/use-sign-up";

/** Every step stays mounted, so moving between them is a transition that can be interrupted. */
function Step({ index, current, title, children }: {
  index: number;
  current: number;
  title: string;
  children: ReactNode;
}) {
  const heading = useRef<HTMLHeadingElement>(null);
  const wasActive = useRef(index === current);
  const active = index === current;

  useEffect(() => {
    if (active && !wasActive.current) heading.current?.focus();
    wasActive.current = active;
  }, [active]);

  return (
    <section
      className="step"
      data-place={active ? "current" : index < current ? "before" : "after"}
      inert={!active}
    >
      <h1 ref={heading} tabIndex={-1}>
        {title}
      </h1>
      {children}
    </section>
  );
}

export function Onboarding() {
  const {
    step,
    setStep,
    done,
    loading,
    loadFailed,
    retry,
    search,
    setSearch,
    shown,
    nothingFound,
    course,
    setCourse,
    found,
    email,
    setEmail,
    accepted,
    setAccepted,
    sending,
    error,
    submit,
    emailInput,
    termsInput,
  } = useSignUp();

  return (
    <>
      <div className="stage">
        <SiteHeader />
        <main className="stage-grid">
          <BoardingPass course={course} email={email.trim()} torn={done} />

          <div className="steps" data-done={done}>
            <Step index={0} current={step} title="Where do you want to study?">
              <div className="locked-choice">
                <svg className="flag" viewBox="0 0 3 2" aria-hidden="true">
                  <path fill="#fff" d="M0 0h3v2H0z" />
                  <path fill="#008c45" d="M0 0h1v2H0z" />
                  <path fill="#cd212a" d="M2 0h1v2H2z" />
                </svg>
                <strong>Italy</strong>
                <Lock />
              </div>
              <p className="hint">Italy is the only country for now. More will follow.</p>
              <div className="actions">
                <button type="button" className="button" onClick={() => setStep(1)}>
                  Continue
                </button>
              </div>
            </Step>

            <Step index={1} current={step} title="What do you want to study?">
              <div className="search-row">
                <div className="locked-choice small">
                  <strong>MSc</strong>
                  <Lock />
                </div>
                <input
                  type="search"
                  aria-label="Search courses"
                  placeholder="Search courses"
                  autoComplete="off"
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                />
              </div>
              <fieldset className="course-list">
                <legend className="sr-only">Course</legend>
                {shown.map(({ name, example }) => (
                  <label key={name}>
                    <input
                      type="radio"
                      name="course"
                      value={name}
                      checked={name === course}
                      onChange={() => setCourse(name)}
                    />
                    <span>
                      {name}
                      {example && <small>Includes {example}</small>}
                    </span>
                  </label>
                ))}
                {nothingFound && (
                  <p className="empty">
                    Nothing matches “{search.trim()}”. Try a broader word, like “physics”.
                  </p>
                )}
                {loadFailed && (
                  <p className="empty" role="alert">
                    The course list didn&apos;t load.{" "}
                    <button
                      type="button"
                      className="text-button"
                      onClick={retry}
                    >
                      Try again
                    </button>
                  </p>
                )}
                {loading && <p className="empty">Loading courses…</p>}
              </fieldset>
              <div className="actions">
                <button type="button" className="button" disabled={!course} onClick={() => setStep(2)}>
                  Continue
                </button>
                <BackButton onClick={() => setStep(0)} />
              </div>
            </Step>

            <Step index={2} current={step} title="Where should we send calls?">
              <form onSubmit={submit} noValidate>
                <p className="hint found">{found ? summary(found) : "\u00a0"}</p>
                <label className="field-label" htmlFor="email">
                  Email address
                </label>
                <input
                  ref={emailInput}
                  id="email"
                  type="email"
                  autoComplete="email"
                  autoCapitalize="none"
                  spellCheck={false}
                  enterKeyHint="send"
                  placeholder="name@example.com"
                  value={email}
                  aria-invalid={error?.field === "email"}
                  aria-describedby="form-error"
                  onChange={(event) => setEmail(event.target.value)}
                />
                <label className="checkbox">
                  <input
                    ref={termsInput}
                    type="checkbox"
                    checked={accepted}
                    aria-invalid={error?.field === "terms"}
                    aria-describedby="form-error"
                    onChange={(event) => setAccepted(event.target.checked)}
                  />
                  <span>
                    Email me about admission calls. I accept the{" "}
                    <Link href="/terms" target="_blank">
                      terms
                    </Link>
                    .
                  </span>
                </label>
                <p id="form-error" className="error" role="alert">
                  {error?.text}
                </p>
                <div className="actions">
                  <button type="submit" className="button" aria-disabled={sending}>
                    {sending ? "Sending…" : "Get call alerts"}
                  </button>
                  <BackButton onClick={() => setStep(1)} />
                </div>
              </form>
            </Step>

            <Step index={3} current={step} title="Check your inbox">
              <p className="lead">
                We sent a link to <strong className="address">{email.trim()}</strong>. Open it to
                switch on your {course} alerts.
              </p>
              {found && found.exact.length + found.related.length > 0 && (
                <p className="lead">
                  <a href="#matches">See the courses we found</a>
                </p>
              )}
              <p className="hint">
                Nothing there after five minutes? Look in spam, or{" "}
                <button type="button" className="text-button" onClick={() => setStep(LAST_STEP)}>
                  go back and resend
                </button>
                .
              </p>
            </Step>
          </div>
        </main>
      </div>
      {done && found && <MatchList matches={found} />}
    </>
  );
}

function BackButton({ onClick }: { onClick: () => void }) {
  return (
    <button type="button" className="text-button back" onClick={onClick}>
      Back
    </button>
  );
}

function Lock() {
  return (
    <span className="lock">
      <svg viewBox="0 0 16 16" aria-hidden="true">
        <path d="M5 7V5a3 3 0 0 1 6 0v2" fill="none" stroke="currentColor" strokeWidth="1.8" />
        <rect x="3" y="7" width="10" height="7" rx="1.5" fill="currentColor" />
      </svg>
      <span className="sr-only">Can&apos;t be changed yet</span>
    </span>
  );
}
