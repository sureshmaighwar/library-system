/**
 * A single client for the Django REST API.
 *
 * Everything the frontend knows about the backend lives here: the base URL,
 * how cookies travel, how errors are shaped, and what the API answers.
 */

import { cookies } from "next/headers";

/** Where the Django backend lives. */
export const API_URL = (
  process.env.DJANGO_API_URL ?? "http://127.0.0.1:8000"
).replace(/\/$/, "");

/** The shape Django returns on a failure. */
export type ApiErrorBody = {
  error?: string;
  code?: string;
  details?: Record<string, unknown>;
};

export class ApiError extends Error {
  status: number;
  code?: string;

  constructor(message: string, status: number, code?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

/** A signed in member of the library. */
export type ApiUser = {
  id: number;
  username: string;
  name: string;
  email: string;
  role: "MEMBER" | "LIBRARIAN";
  open_loans: number;
};

export type ApiCategory = {
  id: number;
  name: string;
  slug: string;
  description: string;
};

export type ApiItem = {
  id: number;
  title: string;
  author: string;
  isbn: string;
  description: string;
  cover_image: string;
  total_copies: number;
  available_copies: number;
  low_stock_threshold: number;
  is_available: boolean;
  is_low_stock: boolean;
  copies_on_loan: number;
  category: string;
};

export type ApiLoan = {
  id: number;
  borrowed_at: string;
  due_date: string;
  returned_at: string | null;
  fine_amount: string;
  fine_paid: boolean;
  renewed: boolean;
  status: "ACTIVE" | "RETURNED" | "OVERDUE";
  is_overdue: boolean;
  has_unpaid_fine: boolean;
  item: ApiItem | null;
  user: ApiUser | null;
};

export type ApiReservation = {
  id: number;
  position: number;
  status: "OPEN" | "FULFILLED" | "CANCELLED";
  created_at: string;
  fulfilled_at: string | null;
  item: ApiItem | null;
  user: ApiUser | null;
};

export type ApiNotification = {
  id: number;
  kind: string;
  title: string;
  body: string;
  is_read: boolean;
  created_at: string;
};

export type ApiPaginated<T> = {
  count: number;
  page: number;
  pages: number;
  page_size: number;
  results: T[];
};

/** A loan with the running fine the overdue endpoint adds. */
export type ApiOverdueLoan = ApiLoan & {
  days_overdue: number;
  current_fine: string;
};

/**
 * Build the headers for a request.
 *
 * On the server the browser's cookies are forwarded so that Django can see
 * the httpOnly JWT. In the browser the cookies ride along automatically.
 */
async function buildHeaders(
  extra?: HeadersInit,
  method = "GET",
): Promise<Headers> {
  const headers = new Headers(extra);
  headers.set("Accept", "application/json");

  if (typeof window === "undefined") {
    const store = await cookies();
    const all = store.getAll();
    const cookieHeader = all
      .map((cookie) => `${cookie.name}=${cookie.value}`)
      .join("; ");
    if (cookieHeader) {
      headers.set("Cookie", cookieHeader);
    }
    // Writes have to echo the CSRF token back, the same way the browser does.
    const csrf = all.find((cookie) => cookie.name === "csrftoken");
    if (csrf && method.toUpperCase() !== "GET") {
      headers.set("X-CSRFToken", csrf.value);
    }
  }

  return headers;
}

async function parseBody(response: Response) {
  const text = await response.text();
  if (!text) return null;
  try {
    return JSON.parse(text) as unknown;
  } catch {
    return text;
  }
}

/**
 * Call the API and return the parsed body.
 *
 * A non 2xx response becomes an {@link ApiError} carrying the message the
 * backend produced, so callers never have to parse an error envelope.
 */
export async function apiFetch<T>(
  path: string,
  init: Omit<RequestInit, "body"> & { body?: unknown } = {},
): Promise<T> {
  const { body, headers: extraHeaders, ...rest } = init;

  const headers = await buildHeaders(extraHeaders, rest.method ?? "GET");
  if (body !== undefined) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_URL}${path}`, {
    ...rest,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    cache: "no-store",
  });

  const payload = await parseBody(response);

  if (!response.ok) {
    const errorBody = (payload ?? {}) as ApiErrorBody;
    const message =
      errorBody.error ?? `The request failed (${response.status}).`;
    throw new ApiError(message, response.status, errorBody.code);
  }

  return payload as T;
}

/** GET a collection or object. */
export function apiGet<T>(path: string, params?: Record<string, unknown>) {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params ?? {})) {
    if (value === undefined || value === null || value === "") continue;
    search.set(key, String(value));
  }
  const query = search.toString();
  return apiFetch<T>(query ? `${path}?${query}` : path);
}

/** POST a JSON body. */
export function apiPost<T>(path: string, body?: unknown) {
  return apiFetch<T>(path, { method: "POST", body: body ?? {} });
}

/** PUT a JSON body. */
export function apiPut<T>(path: string, body?: unknown) {
  return apiFetch<T>(path, { method: "PUT", body: body ?? {} });
}

/** PATCH a JSON body. */
export function apiPatch<T>(path: string, body?: unknown) {
  return apiFetch<T>(path, { method: "PATCH", body: body ?? {} });
}

/** DELETE a resource. */
export function apiDelete<T>(path: string) {
  return apiFetch<T>(path, { method: "DELETE" });
}
