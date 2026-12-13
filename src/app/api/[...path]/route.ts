/**
 * A thin pass-through to the Django API.
 *
 * The browser only ever talks to this app, so the JWT cookies stay
 * first-party and httpOnly. Every request is forwarded to Django with the
 * browser's cookies, and Django's ``Set-Cookie`` headers (login, logout and
 * token refresh) are relayed back untouched.
 *
 * Nothing is translated here on purpose: the browser speaks the same API
 * contract as any other Django client.
 */

import { NextResponse } from "next/server";

const API_URL = (process.env.DJANGO_API_URL ?? "http://127.0.0.1:8000").replace(
  /\/$/,
  "",
);

type Context = { params: Promise<{ path?: string[] }> };

async function proxy(request: Request, context: Context) {
  const { path = [] } = await context.params;
  const segments = path.join("/");
  // Django routes end in a slash. Adding it here avoids a redirect on every
  // POST, which would drop the body.
  const suffix = segments.endsWith("/") ? segments : `${segments}/`;
  const target = `${API_URL}/api/${suffix}${new URL(request.url).search}`;

  const headers = new Headers();
  const cookie = request.headers.get("cookie");
  if (cookie) {
    headers.set("cookie", cookie);
  }
  const contentType = request.headers.get("content-type");
  if (contentType) {
    headers.set("content-type", contentType);
  }
  // The double submit CSRF token travels in a header next to the cookie.
  const csrfToken = request.headers.get("x-csrftoken");
  if (csrfToken) {
    headers.set("x-csrftoken", csrfToken);
  }
  headers.set("accept", "application/json");
  headers.set("x-forwarded-host", new URL(request.url).host);

  const hasBody = !["GET", "HEAD"].includes(request.method);

  let upstream: Response;
  try {
    upstream = await fetch(target, {
      method: request.method,
      headers,
      body: hasBody ? await request.text() : undefined,
      redirect: "manual",
      cache: "no-store",
    });
  } catch {
    return NextResponse.json(
      {
        error:
          "The library service is not reachable right now. Please try again in a moment.",
      },
      { status: 502 },
    );
  }

  const payload = await upstream.text();
  const response = new NextResponse(payload || null, {
    status: upstream.status,
    headers: {
      "content-type":
        upstream.headers.get("content-type") ?? "application/json",
    },
  });

  // Relay cookies set by Django (login, logout, refresh).
  for (const cookieValue of upstream.headers.getSetCookie()) {
    response.headers.append("set-cookie", cookieValue);
  }

  return response;
}

export const GET = proxy;
export const POST = proxy;
export const PUT = proxy;
export const PATCH = proxy;
export const DELETE = proxy;
