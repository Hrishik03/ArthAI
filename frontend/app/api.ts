import { createClient } from "@supabase/supabase-js";

const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
const key = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;
export const auth = url && key ? createClient(url, key).auth : null;

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export async function api<T>(path: string, method = "GET", body?: object): Promise<T> {
  const session = (await auth?.getSession())?.data.session;
  if (!session) throw new ApiError(401, "Please sign in again.");
  const headers = new Headers({ Authorization: "Bearer " + session.access_token });
  if (body && !(body instanceof FormData)) headers.set("Content-Type", "application/json");
  const response = await fetch("/api/v1" + path, {
    method, headers, cache: "no-store",
    body: body instanceof FormData ? body : JSON.stringify(body),
  });
  const result = await response.json().catch(() => null);
  if (!response.ok || !result) {
    throw new ApiError(response.status, result?.error?.message || result?.detail?.[0]?.msg ||
      "We couldn’t reach your library. Please try again.");
  }
  return result;
}

export type Language = {
  code: string; english_name: string; native_name: string; direction: "ltr" | "rtl";
};
export type Profile = {
  language: string; proficiency: string; override_mode: string | null;
};
export type Book = {
  id: string; title: string; source_type: "paste" | "pdf";
  created_at: string; resume_section_id: string | null;
};
export type Section = { id: string; ordinal: number; title: string };
export type Passage = Section & {
  revision: number; text: string; resume_offset: number; completed_at: string | null;
};

export async function listAll<T>(path: string) {
  const items: T[] = [];
  let cursor: string | number | null = null;
  do {
    const query: string = cursor === null ? "" : "?cursor=" + encodeURIComponent(cursor);
    const page: { items: T[]; next_cursor: string | number | null } = await api(path + query);
    items.push(...page.items);
    cursor = page.next_cursor;
  } while (cursor !== null);
  return items;
}

export function message(error: unknown) {
  return error instanceof Error ? error.message : "Please try again.";
}
