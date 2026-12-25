"use client";

import { type FormEvent, useEffect, useRef, useState } from "react";
import {
  ApiError,
  getCourses,
  getMatches,
  getSuggestions,
  type Matches,
  signUp,
  type Suggestion,
} from "@/lib/api";

export const LAST_STEP = 2;
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function schools(matches: Matches["exact"]) {
  const count = new Set(matches.map((match) => match.school)).size;
  return `${count} ${count === 1 ? "university" : "universities"}`;
}

export function summary({ course, exact, related }: Matches) {
  if (exact.length && related.length) {
    return `${schools(exact)} on our list for ${course}, and ${schools(related)} for related courses.`;
  }
  if (exact.length) return `${schools(exact)} on our list for ${course}.`;
  if (related.length) {
    return `We found no MSc in ${course} yet, but ${schools(related)} teach something close.`;
  }
  return `We found no MSc in ${course} yet. We'll email you if one is announced.`;
}

/** Everything a sign-up screen needs, whatever it looks like. */
export function useSignUp() {
  const [step, setStep] = useState(0);
  const [courses, setCourses] = useState<string[]>();
  const [loadFailed, setLoadFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [search, setSearch] = useState("");
  const [suggested, setSuggested] = useState<{ search: string; found: Suggestion[] }>();
  const [course, setCourse] = useState("");
  const [matches, setMatches] = useState<Matches>();
  const [email, setEmail] = useState("");
  const [accepted, setAccepted] = useState(false);
  const [nickname, setNickname] = useState(""); // hidden, so only a bot fills it in
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<{ field: "email" | "terms" | "form"; text: string }>();
  const emailInput = useRef<HTMLInputElement>(null);
  const termsInput = useRef<HTMLInputElement>(null);
  const done = step > LAST_STEP;

  useEffect(() => {
    let stale = false;
    getCourses().then(
      (found) => !stale && setCourses(found),
      () => !stale && setLoadFailed(true),
    );
    return () => {
      stale = true;
    };
  }, [attempt]);

  useEffect(() => {
    if (!course) return;
    let stale = false;
    // The list is a preview. If it fails, signing up still works.
    getMatches(course).then(
      (found) => !stale && setMatches(found),
      () => {},
    );
    return () => {
      stale = true;
    };
  }, [course]);

  const found = matches?.course === course ? matches : undefined;
  const typed = search.trim().toLowerCase();
  const byName = courses?.filter((name) => name.toLowerCase().includes(typed)) ?? [];
  const suggestions = suggested?.search === typed ? suggested.found : undefined;
  const shown: { name: string; example?: string }[] = [
    ...byName.map((name) => ({ name })),
    ...(suggestions ?? [])
      .filter(({ subject }) => !byName.includes(subject))
      .map(({ subject, example }) => ({ name: subject, example })),
  ];
  const searching = typed.length >= 3 && !suggestions;

  // People also search for a course name, such as cosmology, that isn't a subject here.
  useEffect(() => {
    if (typed.length < 3) return;
    let stale = false;
    const save = (found: Suggestion[]) => !stale && setSuggested({ search: typed, found });
    const timer = setTimeout(() => getSuggestions(typed).then(save, () => save([])), 200);
    return () => {
      stale = true;
      clearTimeout(timer);
    };
  }, [typed]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (sending) return;
    const address = email.trim();
    if (!EMAIL.test(address)) {
      setError({ field: "email", text: "Enter a full email address, like name@example.com." });
      emailInput.current?.focus();
      return;
    }
    if (!accepted) {
      setError({ field: "terms", text: "Tick the box so we're allowed to email you." });
      termsInput.current?.focus();
      return;
    }
    setError(undefined);
    setSending(true);
    try {
      await signUp(address, course, nickname);
      setStep(LAST_STEP + 1);
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 422) {
        setError({ field: "email", text: "That address doesn't look right. Check it and try again." });
        emailInput.current?.focus();
      } else if (failure instanceof ApiError && failure.status === 429) {
        setError({ field: "form", text: "We've had too many sign-ups today. Try again tomorrow." });
      } else {
        setError({ field: "form", text: "We couldn't send the email just now. Try again in a minute." });
      }
    } finally {
      setSending(false);
    }
  }

  function retry() {
    setLoadFailed(false);
    setAttempt(attempt + 1);
  }

  return {
    step,
    setStep,
    done,
    loading: !courses && !loadFailed,
    loadFailed: loadFailed && !courses,
    retry,
    search,
    setSearch,
    shown,
    nothingFound: !!courses && shown.length === 0 && !searching,
    course,
    setCourse,
    found,
    email,
    setEmail: (value: string) => {
      setEmail(value);
      setError(undefined);
    },
    accepted,
    setAccepted: (value: boolean) => {
      setAccepted(value);
      setError(undefined);
    },
    nickname,
    setNickname,
    sending,
    error,
    submit,
    emailInput,
    termsInput,
  };
}
