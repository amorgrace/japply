"use client";

import Link from "next/link";
import { type KeyboardEvent, type ReactNode, useEffect, useRef } from "react";
import { MatchList } from "@/components/match-list";
import { SiteHeader } from "@/components/site-header";
import { SuccessTick } from "@/components/success-tick";
import { LAST_STEP, summary, useSignUp } from "@/lib/use-sign-up";
import styles from "./journey.module.css";
import { Landscape } from "./landscape";

const QUESTIONS = [
  "Which country are you going to?",
  "Which course do you want to study?",
  "Where should we email you?",
  "Check your inbox",
];

/** Arrow keys walk through the course options. */
function walk(event: KeyboardEvent<HTMLElement>) {
  if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
  const stops = [...event.currentTarget.querySelectorAll<HTMLElement>("[data-stop]")];
  const next = stops.indexOf(document.activeElement as HTMLElement);
  event.preventDefault();
  stops[Math.max(0, Math.min(stops.length - 1, next + (event.key === "ArrowDown" ? 1 : -1)))]?.focus();
}

export function Journey() {
  const { emailInput, termsInput, ...form } = useSignUp();
  const { step, setStep, done, course, email, error } = form;
  const question = useRef<HTMLHeadingElement>(null);
  const searchInput = useRef<HTMLInputElement>(null);
  const lastStep = useRef(step);

  useEffect(() => {
    if (lastStep.current === step) return;
    lastStep.current = step;
    // On a phone, focusing a field would open the keyboard over the page.
    const hasMouse = matchMedia("(hover: hover) and (pointer: fine)").matches;
    const field = [null, searchInput, emailInput][step]?.current;
    (hasMouse && field ? field : question.current)?.focus({ preventScroll: true });
    window.scrollTo({ top: 0 });
  }, [step, emailInput]);

  function choose(name: string) {
    form.setCourse(name);
    form.setSearch("");
    setStep(2);
  }

  const place = (index: number) =>
    index === step ? "current" : index < step ? "before" : "after";

  return (
    <>
      <div className={styles.screen} data-done={done}>
        <Landscape stop={step} />
        <div className={styles.content}>
          <SiteHeader />
          <main>
            <h1 ref={question} tabIndex={-1} className="sr-only">
              {QUESTIONS[step]}
            </h1>

            <div className={styles.sentence}>
              <Line>
                I&apos;m going to <Answer locked flag>Italy</Answer>
              </Line>
              {step >= 1 && (
                <Line>
                  for an <Answer locked>MSc</Answer>
                </Line>
              )}
              {step === 1 && (
                <Line late>
                  <label htmlFor="course">in</label>{" "}
                  <input
                    ref={searchInput}
                    id="course"
                    type="text"
                    role="searchbox"
                    placeholder="which course?"
                    autoComplete="off"
                    spellCheck={false}
                    enterKeyHint="search"
                    value={form.search}
                    onChange={(event) => form.setSearch(event.target.value)}
                    onKeyDown={(event) => {
                      if (event.key === "ArrowDown") {
                        event.preventDefault();
                        document.querySelector<HTMLElement>("[data-stop]")?.focus();
                      } else if (event.key === "Enter" && form.search.trim() && form.shown[0]) {
                        event.preventDefault();
                        choose(form.shown[0].name);
                      }
                    }}
                  />
                </Line>
              )}
              {step >= 2 && (
                <Line key="chosen">
                  in{" "}
                  <Answer onEdit={done ? undefined : () => setStep(1)} label="Change course">
                    {course}
                  </Answer>
                </Line>
              )}
              {step === 2 && (
                <Line late>
                  <label htmlFor="journey-email">Tell me at</label>{" "}
                  <input
                    ref={emailInput}
                    id="journey-email"
                    form="journey-form"
                    type="email"
                    autoComplete="email"
                    autoCapitalize="none"
                    spellCheck={false}
                    enterKeyHint="send"
                    placeholder="your email"
                    value={email}
                    aria-invalid={error?.field === "email"}
                    aria-describedby="journey-error"
                    onChange={(event) => form.setEmail(event.target.value)}
                  />
                </Line>
              )}
              {done && (
                <Line key="told">
                  Tell me at <Answer address>{email.trim()}</Answer>
                </Line>
              )}
            </div>

            <div className={styles.panels}>
              <section className={styles.panel} data-place={place(0)} inert={step !== 0}>
                <p>
                  Pick a course and we&apos;ll email you when a university in Italy opens its call.
                  Italy is the only country for now.
                </p>
                <button type="button" className="button" onClick={() => setStep(1)}>
                  Choose a course
                </button>
              </section>

              <section
                className={styles.panel}
                data-place={place(1)}
                inert={step !== 1}
                onKeyDown={walk}
              >
                <ul className={styles.options} aria-label="Courses">
                  {form.shown.map(({ name, example }) => (
                    <li key={name}>
                      <button
                        type="button"
                        data-stop
                        aria-current={name === course || undefined}
                        onClick={() => choose(name)}
                      >
                        {name}
                        {example && <small>Includes {example}</small>}
                      </button>
                    </li>
                  ))}
                  {form.loading && <li className={styles.note}>Loading courses…</li>}
                  {form.nothingFound && (
                    <li className={styles.note}>
                      Nothing matches “{form.search.trim()}”. Try a broader word, like “physics”.
                    </li>
                  )}
                  {form.loadFailed && (
                    <li className={styles.note} role="alert">
                      The course list didn&apos;t load.{" "}
                      <button type="button" className={styles.link} onClick={form.retry}>
                        Try again
                      </button>
                    </li>
                  )}
                </ul>
                <Back onClick={() => setStep(0)} />
              </section>

              <section className={styles.panel} data-place={place(2)} inert={step !== 2}>
                <form id="journey-form" onSubmit={form.submit} noValidate>
                  <div hidden>
                    <input
                      name="nickname"
                      aria-label="Leave this empty"
                      tabIndex={-1}
                      autoComplete="off"
                      value={form.nickname}
                      onChange={(event) => form.setNickname(event.target.value)}
                    />
                  </div>
                  <label className={styles.terms}>
                    <input
                      ref={termsInput}
                      type="checkbox"
                      checked={form.accepted}
                      aria-invalid={error?.field === "terms"}
                      aria-describedby="journey-error"
                      onChange={(event) => form.setAccepted(event.target.checked)}
                    />
                    <span>
                      Email me about admission calls. I accept the{" "}
                      <Link href="/terms" target="_blank">
                        terms
                      </Link>
                      .
                    </span>
                  </label>
                  <p id="journey-error" className={styles.error} role="alert">
                    {error?.text}
                  </p>
                  <div className={styles.actions}>
                    <button type="submit" className="button" aria-disabled={form.sending}>
                      {form.sending && <span className="spinner" aria-hidden="true" />}
                      {form.sending ? "Sending…" : "Get call alerts"}
                    </button>
                    <Back onClick={() => setStep(1)} />
                  </div>
                  {form.found && <p className={styles.count}>{summary(form.found)}</p>}
                </form>
              </section>

              <section className={styles.panel} data-place={place(3)} inert={!done}>
                <p className={styles.finish}>
                  {done && <SuccessTick />}
                  Sent! Now check your inbox
                </p>
                <p>One last thing: open the link in that email to switch on your alerts.</p>
                <p>
                  {form.found && form.found.exact.length + form.found.related.length > 0 && (
                    <>
                      <a href="#matches">See the courses we found</a>, or{" "}
                    </>
                  )}
                  <button type="button" className={styles.link} onClick={() => setStep(LAST_STEP)}>
                    go back and resend
                  </button>{" "}
                  if nothing comes in five minutes.
                </p>
              </section>
            </div>
          </main>
        </div>
      </div>
      {done && form.found && <MatchList matches={form.found} />}
    </>
  );
}

function Line({ late = false, children }: { late?: boolean; children: ReactNode }) {
  return (
    <div className={styles.line} data-late={late}>
      {children}
    </div>
  );
}

function Answer({ locked = false, flag = false, address = false, onEdit, label, children }: {
  locked?: boolean;
  flag?: boolean;
  address?: boolean;
  onEdit?: () => void;
  label?: string;
  children: ReactNode;
}) {
  if (onEdit) {
    return (
      <button type="button" className={styles.answer} onClick={onEdit} title={label}>
        {children}
      </button>
    );
  }
  return (
    <strong className={`${styles.answer} ${address ? styles.address : ""}`} data-locked={locked}>
      {flag ? <span className={styles.flag}>{children}</span> : children}
      {locked && (
        <>
          <svg viewBox="0 0 16 16" aria-hidden="true">
            <path d="M5 7V5a3 3 0 0 1 6 0v2" fill="none" stroke="currentColor" strokeWidth="1.8" />
            <rect x="3" y="7" width="10" height="7" rx="1.5" fill="currentColor" />
          </svg>
          <span className="sr-only">(can&apos;t be changed yet)</span>
        </>
      )}
    </strong>
  );
}

function Back({ onClick }: { onClick: () => void }) {
  return (
    <button type="button" className={styles.back} onClick={onClick}>
      Back
    </button>
  );
}
