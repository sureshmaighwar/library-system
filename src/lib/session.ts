/**
 * The signed in user, read from Django.
 *
 * Django keeps the JWT in an httpOnly cookie. The browser sends it with
 * every request, and the server forwards it when it talks to Django, so the
 * session survives a page refresh without any token in JavaScript.
 */

import { redirect } from "next/navigation";

import { apiGet, type ApiUser } from "@/lib/api";
import type { Role, SessionUser } from "@/types";

/** The current user, or null when nobody is signed in. */
export async function getCurrentUser(): Promise<SessionUser | null> {
  try {
    const data = await apiGet<{ user: ApiUser }>("/api/auth/session/");
    return toSessionUser(data.user);
  } catch {
    return null;
  }
}

/** Map the API user to the shape the UI uses. */
export function toSessionUser(user: ApiUser): SessionUser {
  return {
    id: String(user.id),
    name: user.name || user.username,
    email: user.email,
    role: user.role,
  };
}

/**
 * The current user, or a redirect to the sign in page.
 */
export async function requireUser(callbackUrl?: string): Promise<SessionUser> {
  const user = await getCurrentUser();
  if (!user) {
    const target = callbackUrl
      ? `/login?callbackUrl=${encodeURIComponent(callbackUrl)}`
      : "/login";
    redirect(target);
  }
  return user;
}

/**
 * The current user, or a redirect when they do not hold the role.
 *
 * A member who lands on a librarian page is sent back to the catalogue
 * rather than shown an error.
 */
export async function requireRole(
  role: Role,
  callbackUrl?: string,
): Promise<SessionUser> {
  const user = await requireUser(callbackUrl);
  if (user.role !== role) {
    redirect(user.role === "LIBRARIAN" ? "/librarian/dashboard" : "/catalogue");
  }
  return user;
}
