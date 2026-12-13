# Data model

The backend owns one PostgreSQL database, `library_django`. Every table lives in
the `library` app, except the two the Django and SimpleJWT packages bring with
them.

## The tables

### `library_user`

Extends Django's `AbstractUser`.

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint | primary key |
| `username` | varchar | unique |
| `email` | varchar | unique, the login handle |
| `name` | varchar | the display name |
| `password` | varchar | hashed by Django's password hasher |
| `role` | varchar | `MEMBER` or `LIBRARIAN`, default `MEMBER` |
| `is_active`, `is_staff`, `date_joined` | | from `AbstractUser` |

The login is by email. The username is kept because Django's admin and the
permission system expect it; for a normal registration it is derived from the
email address.

### `library_category`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint | primary key |
| `name` | varchar | unique, e.g. `Fiction` |
| `slug` | varchar | unique, e.g. `fiction` |
| `description` | text | shown on the shelf filter |

### `library_item`

A title and the stock behind it.

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint | primary key |
| `title` | varchar | |
| `author` | varchar | |
| `isbn` | varchar | unique |
| `description` | text | |
| `cover_image` | varchar | a URL |
| `category` | FK | to `Category`, `on_delete=CASCADE` |
| `total_copies` | int | how many copies exist |
| `available_copies` | int | how many are on the shelf right now |
| `low_stock_threshold` | int | below this the title is low stock, default `2` |
| `created_at`, `updated_at` | timestamp | |

`available_copies` is the number the whole system fights over. It starts equal
to `total_copies`, falls by one on a borrow and rises by one on a return.

### `library_loan`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint | primary key |
| `user` | FK | to `User`, `related_name="loans"` |
| `item` | FK | to `Item`, `related_name="loans"` |
| `borrowed_at` | timestamp | set automatically |
| `due_date` | timestamp | borrowed plus 14 days |
| `returned_at` | timestamp | null while the book is out |
| `fine_amount` | decimal | the fine, saved on return |
| `fine_paid` | bool | |
| `renewed` | bool | set when the loan is renewed once |
| `status` | varchar | `ACTIVE`, `RETURNED` or `OVERDUE` |

Two constraints protect the data:

- A unique constraint on `(user, item)` where the status is `ACTIVE`, so the
  database itself refuses a second open loan of the same title by the same
  member. (`OVERDUE` is checked in the service, because the constraint cannot
  cover two values at once.)
- The service checks the status separately for `ACTIVE` and `OVERDUE`, so a
  late book still blocks a second loan of that title.

### `library_reservation`

The queue for a title that is fully out.

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint | primary key |
| `user` | FK | to `User`, `related_name="reservations"` |
| `item` | FK | to `Item`, `related_name="reservations"` |
| `position` | int | the place in the queue, from 1 |
| `status` | varchar | `OPEN`, `FULFILLED` or `CANCELLED` |
| `created_at` | timestamp | the tie breaker for the FIFO order |
| `fulfilled_at` | timestamp | null while the place is open |

The queue is ordered by `position` and then `created_at`, so it is first in
first out even when two members join at the same moment.

### `library_stocklog`

Every change to the stock, for the audit trail.

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint | primary key |
| `item` | FK | to `Item`, null on delete, so the record survives |
| `item_title` | varchar | copied, so the title survives a delete |
| `item_isbn` | varchar | copied for the same reason |
| `changed_by` | FK | to `User`, `related_name="stock_logs"` |
| `action` | varchar | `ADDED`, `BORROWED`, `RETURNED`, `LOST` or `DAMAGED` |
| `quantity` | int | negative for a borrow, positive otherwise |
| `reason` | text | optional |
| `created_at` | timestamp | |

### `library_notification`

The in-app messages a member reads.

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint | primary key |
| `user` | FK | to `User`, `related_name="notifications"` |
| `kind` | varchar | e.g. `RESERVATION_READY` |
| `title` | varchar | |
| `body` | text | |
| `is_read` | bool | |
| `created_at` | timestamp | |

### `library_finepayment`

A fine that was settled.

| Column | Type | Notes |
| --- | --- | --- |
| `id` | bigint | primary key |
| `loan` | FK | to `Loan`, `related_name="payments"` |
| `amount` | decimal | the amount that was paid |
| `paid_by` | FK | to `User`, the librarian |
| `created_at` | timestamp | |

### `token_blacklist_outstandingtoken` and `token_blacklist_blacklistedtoken`

These come from SimpleJWT. Every issued token is recorded as outstanding, and
a logout moves it to the blacklist so it can never be used again.

## The relations

```
User ──┬──< Loan >── Item ──> Category
       │      │
       │      └──< FinePayment
       ├──< Reservation >── Item
       ├──< StockLog
       └──< Notification
```

A member has loans, reservations, notifications and stock log entries. A title
has loans, reservations and stock log entries. A loan has fine payments.

## The seed

`python manage.py seed_data` is idempotent: it can be run again without
doubling anything.

- 1 librarian: `librarian@lib.com` / `librarian123`
- 2 members: `member1@lib.com` and `member2@lib.com`, both `member123`
- 16 titles spread over the shelves, with copy counts from 1 to 6, so some are
  out of stock and some are low stock
- 4 loans: 2 overdue for `member1` and 2 active for `member2`, so the overdue
  list, the fine calculation and the dashboards have something to show

The number of copies on the shelf is worked out from the loans rather than
written in by hand, so the stock and the loans can never disagree.
