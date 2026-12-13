/**
 * The browser side of the API client.
 *
 * Requests go to this app's own ``/api`` pass-through, which forwards them
 * to Django along with the httpOnly session cookie. The contract is the
 * Django one, so there is only one shape to learn.
 */

export type ClientError = {
  error: string;
  code?: string;
  status: number;
};

/** The name of the cookie that carries the double submit CSRF token. */
const CSRF_COOKIE = "csrftoken";

/**
 * Read a cookie value from the browser.
 */
export function readCookie(name: string): string | null {
  if (typeof document === "undefined") {
    return null;
  }
  const match = document.cookie
    .split(";")
    .map((part) => part.trim())
    .find((part) => part.startsWith(`${name}=`));
  if (!match) {
    return null;
  }
  return decodeURIComponent(match.slice(name.length + 1));
}

/**
 * Make sure the browser holds a CSRF token.
 *
 * The server hands the cookie out with the first response it sends. A write
 * that arrives before the browser has one is rejected, so the client asks
 * for a token first. The request is cheap and happens at most once.
 */
let csrfRequest: Promise<void> | null = null;

export function ensureCsrfToken(): Promise<void> {
  if (readCookie(CSRF_COOKIE)) {
    return Promise.resolve();
  }
  if (!csrfRequest) {
    csrfRequest = fetch("/api/auth/session/", {
      headers: { Accept: "application/json" },
      credentials: "same-origin",
    })
      .then(() => undefined)
      .catch(() => undefined)
      .finally(() => {
        csrfRequest = null;
      });
  }
  return csrfRequest;
}

/**
 * Call the API and return the parsed body. Throws on a failure.
 */
export async function request<T>(
  path: string,
  init: Omit<RequestInit, "body"> & { body?: unknown } = {},
): Promise<T> {
  const { body, ...rest } = init;
  const method = (rest.method ?? "GET").toUpperCase();
  const unsafe = !["GET", "HEAD", "OPTIONS"].includes(method);

  const headers: Record<string, string> = {
    Accept: "application/json",
    ...(body === undefined ? {} : { "Content-Type": "application/json" }),
    ...(rest.headers as Record<string, string> | undefined),
  };

  // Writes have to prove they are not a cross site request. The token is
  // echoed back from the cookie the server handed out.
  if (unsafe) {
    await ensureCsrfToken();
    const csrfToken = readCookie(CSRF_COOKIE);
    if (csrfToken) {
      headers["X-CSRFToken"] = csrfToken;
    }
  }

  const response = await fetch(`/api${path}`, {
    ...rest,
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    credentials: "same-origin",
  });

  const text = await response.text();
  const payload = text ? (JSON.parse(text) as unknown) : null;

  if (!response.ok) {
    const error = (payload ?? {}) as { error?: string; code?: string };
    throw {
      error: error.error ?? "Something went wrong. Please try again.",
      code: error.code,
      status: response.status,
    } satisfies ClientError;
  }

  return payload as T;
}

export const get = <T,>(path: string) => request<T>(path);
export const post = <T,>(path: string, body?: unknown) =>
  request<T>(path, { method: "POST", body });
export const put = <T,>(path: string, body?: unknown) =>
  request<T>(path, { method: "PUT", body });
export const patch = <T,>(path: string, body?: unknown) =>
  request<T>(path, { method: "PATCH", body });
export const del = <T,>(path: string) => request<T>(path, { method: "DELETE" });

/** The message from a failed request, whatever went wrong. */
export function errorMessage(error: unknown): string {
  if (error && typeof error === "object" && "error" in error) {
    const message = (error as { error?: unknown }).error;
    if (typeof message === "string") return message;
  }
  return "Something went wrong. Please try again.";
}
