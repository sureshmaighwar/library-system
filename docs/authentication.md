# Authentication

The session is a pair of JWTs held in httpOnly cookies. Nothing sensitive is
ever handed to JavaScript.

## The flow

1. The browser posts the email and password to `/api/auth/login/`.
2. Django checks the password against the hash and issues an access token and a
   refresh token.
3. Both tokens are written as httpOnly cookies and are returned in the body as
   well, for clients that are not a browser.
4. The browser sends the cookies automatically from now on.

```
Cookie: access_token=<jwt>; HttpOnly; Path=/; SameSite=Lax
Cookie: refresh_token=<jwt>; HttpOnly; Path=/; SameSite=Lax
```

Because the cookies are httpOnly, JavaScript cannot read them. An injected
script cannot steal the session, which is the whole point of the choice.

## Why cookies and not localStorage

`localStorage` is readable by any script on the page. A single XSS bug there
would hand the attacker a valid session token that works until it expires.
With an httpOnly cookie the token is not reachable from JavaScript at all.

The browser sends the cookie only to the origin that set it, so the API has to
be reachable from the same origin as the app. That is what the pass-through in
`src/app/api/[...path]/route.ts` is for: the browser only ever calls the
Next.js app, and the app forwards the request to Django with the cookie
attached.

## The CSRF side of the deal

An httpOnly cookie is sent automatically, including by a request from another
site. That is what the CSRF token is for.

The pattern is the double submit one:

1. Django sets a `csrftoken` cookie. It is readable by JavaScript on purpose.
2. For a write, the client copies that cookie value into the `X-CSRFToken`
   header.
3. `core.csrf.CsrfProtectionMiddleware` compares the two.

A third party page can make the browser send the cookie, but it cannot read
it, so it cannot fill in the header. That is what makes the check work.

The comparison uses `hmac.compare_digest`, so it does not leak the token
through timing.

```
403 {"error": "CSRF token missing."}
403 {"error": "CSRF token invalid."}
```

The middleware only guards `/api/`, so the Django admin keeps using Django's
own CSRF machinery.

## Roles

Two roles, checked on the server for every protected endpoint:

| Role | Can |
| --- | --- |
| `MEMBER` | Borrow, reserve, renew, see their own loans, fines and notifications |
| `LIBRARIAN` | Everything a member can, plus return loans, settle fines, manage titles and stock, and see the whole library |

The permission classes are in `backend/library/permissions.py`:

| Class | Allows |
| --- | --- |
| `IsMemberOnly` | Members only |
| `IsLibrarian` | Librarians only |
| `IsMemberOrLibrarian` | Any signed in user |
| `IsLibrarianOrReadOnly` | Anyone may read, only a librarian may write |

A new account is always a member. The register endpoint ignores a `role` in the
request body, and there is a test that proves it.

## Logout

Logging out does three things:

1. The auth cookies are cleared, with the same attributes they were written
   with, so the browser really removes them.
2. The access token is added to the blacklist.
3. The refresh token is added to the blacklist.

The second and third steps matter. Clearing a cookie only closes the session in
that browser. A token that was copied before the logout would otherwise stay
usable for the rest of its life. Blacklisting it means the session is over
everywhere, not just in the browser that logged out.

The check lives in `backend/library/authentication.py`. SimpleJWT blacklists
refresh tokens out of the box, but the access token is the one that lives in the
browser cookie and travels with every request, so the project does that check
itself.

```
401 {"error": "This session has been signed out."}
```

## Token lifetimes

| Token | Lifetime |
| --- | --- |
| Access | 60 minutes |
| Refresh | 14 days, rotated on every use |

`ROTATE_REFRESH_TOKENS` is on, and so is `BLACKLIST_AFTER_ROTATION`. Each
refresh hands out a new pair and retires the old refresh token, so a stolen
refresh token is only good once.

Set `JWT_COOKIE_SECURE=1` in production so the cookies only travel over HTTPS.
