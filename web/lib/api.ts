export type Match = {
  school: string;
  course: string;
  language: "en" | "it" | "mixed" | null;
  url: string;
  is_course_page: boolean;
  watched: boolean;
  status: "open" | "upcoming" | "unknown" | "closed";
  opens: string | null;
  closes: string | null;
};

export type Matches = { course: string; exact: Match[]; related: Match[] };

/** A subject to pick, and one of its courses that matched the search. */
export type Suggestion = { subject: string; example: string };

export class ApiError extends Error {
  constructor(public status: number) {
    super(`Request failed with ${status}`);
  }
}

async function request(path: string, init?: RequestInit) {
  const response = await fetch(`/api${path}`, init);
  if (!response.ok) throw new ApiError(response.status);
  return response;
}

function post(path: string, body: object) {
  return request(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export async function getCourses(): Promise<string[]> {
  return (await (await request("/options")).json()).courses;
}

export async function getSuggestions(search: string): Promise<Suggestion[]> {
  return (await request(`/suggestions?search=${encodeURIComponent(search)}`)).json();
}

export async function getMatches(course: string): Promise<Matches> {
  return (await request(`/matches?course=${encodeURIComponent(course)}`)).json();
}

export async function signUp(email: string, course: string, nickname: string) {
  await post("/subscriptions", { email, course, accept_terms: true, nickname });
}

export async function confirm(token: string): Promise<{ course: string }> {
  return (await post("/subscriptions/confirm", { token })).json();
}

export async function unsubscribe(token: string) {
  await post("/subscriptions/unsubscribe", { token });
}
