# Overview

The Library Management System is the desk of a small library. Visitors can browse
the public shelf and open a book's page without signing in. Members search the
catalogue, borrow a title, renew it once, and join a queue when every copy is
out. Librarians watch the shelf, manage titles and stock, close loans, and
settle fines.

## The two services

The app used to be one Next.js monolith that talked to the database itself. It
is now split in two:

- **The Django REST Framework backend** owns the database, the authentication and
  every business rule. It is the only thing that writes to PostgreSQL.
- **The Next.js frontend** is an API consumer. It renders pages and calls the
  Django API, either directly from a server component or through a small
  pass-through for browser writes.

Because the business rules live in one place, the same rule applies no matter
which client calls the API.

## Roles

There are two roles, and every protected endpoint checks the role on the server.
The UI hides what a visitor cannot do, but that is only a convenience.

| | Member | Librarian |
| --- | --- | --- |
| Browse the catalogue | yes | yes |
| Search and filter | yes | yes |
| Borrow, reserve, renew | yes | no |
| See their own loans and fines | yes | yes |
| See the member dashboard | yes | yes |
| Return a loan | no | yes |
| Settle a fine | no | yes |
| Create, edit and delete a title | no | yes |
| Restock, log lost or damaged copies | no | yes |
| See every member and every loan | no | yes |
| See the librarian dashboard | no | yes |

A new account is always a member. There is no sign up flow that produces a
librarian, and the register endpoint ignores any role in the request body.

## The screens

**Public.** The home page shows a shelf of titles and the top of the catalogue.
`/items/[id]` shows one title with its details and the borrow or reserve action.
Both work without a session.

**Member.** `/catalogue` is the searchable catalogue with category filters and
pagination. `/my-loans` splits the loans that are still out from the returned
history, and shows the running fine on a late book. `/dashboard` is the member's
own desk: books out, overdue count, unpaid fines, queue places, the next due
date, and recent notifications.

**Librarian.** `/librarian/dashboard` shows the total titles, copies on loan,
overdue loans, low stock titles, outstanding fines, and a feed of recent
borrows and returns. `/librarian/items` is the stock desk: search, filter, add,
edit, delete, restock, and log lost or damaged copies. `/librarian/loans` lists
every loan with the open, returned and overdue tabs, and closes loans from
there. `/librarian/overdue` is the late list with the running fines.

## Demo accounts

`python manage.py seed_data` creates these accounts and 16 titles.

| Role | Email | Password | Note |
| --- | --- | --- | --- |
| Librarian | `librarian@lib.com` | `librarian123` | Full access to the desk |
| Member | `member1@lib.com` | `member123` | Holds two overdue loans |
| Member | `member2@lib.com` | `member123` | Holds two active loans |

The seed also leaves four loans behind: two of them late, so the overdue list
and the fine calculation have something to show, and `Dune` lent out
completely, so a member can join its queue.

## The states every screen handles

- **Loading.** Each route has a `loading.tsx` that renders a skeleton, so a
  slow request shows the shape of the page rather than a blank screen.
- **Error.** Each route group has an `error.tsx` with a "try again" button, and
  the API always returns a clean message instead of a stack trace.
- **Empty.** A list with nothing in it says so and offers the next step, for
  example an empty search result points at the catalogue and an empty queue
  points at the books that are available.
