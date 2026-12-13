# Business rules

Every rule on this page lives in code, not in the database, so a change is
reviewed through version control and behaves the same in every environment. The
constants are in `backend/library/constants.py` and the rules themselves in
`backend/library/services.py`.

## Loans

| Rule | Value |
| --- | --- |
| How long a loan stays open | 14 days (`LOAN_DAYS`) |
| Maximum open loans per member | 3 (`MAX_ACTIVE_LOANS`) |
| Renewals per loan | 1 (`MAX_RENEWALS`) |
| What a renewal adds | 14 days (`RENEWAL_DAYS`) |

`ACTIVE` and `OVERDUE` both count as open. A member with three books out cannot
borrow a fourth, and cannot borrow a title they already have out.

The due date is set at borrow time to `now + 14 days`. It is not stored as a
duration, so the date is fixed from the moment of the borrow.

## Borrowing

`borrow_item()` runs the checks in this order, so the member sees the most
useful message first:

1. **Only a member may borrow.** A librarian uses the desk instead.
2. **The loan cap.** Three open loans, counting `ACTIVE` and `OVERDUE`.
3. **Blocking unpaid fines.** $10.00 or more outstanding stops a new borrow.
4. **No duplicate.** The same title cannot be borrowed twice while it is out.
5. **Stock.** There has to be a copy on the shelf.

Only when all five pass does the copy leave the shelf. The loan and a stock log
entry are written in the same transaction.

## Returning

Only a librarian returns a loan. On return the service:

1. Locks the loan row and the item row.
2. Refuses a loan that is already `RETURNED`, with
   `"This loan was already returned."` and status 400. The copy is **not**
   added a second time.
3. Calculates the fine.
4. Sets `status = RETURNED`, `returned_at = now` and saves `fine_amount`.
5. Adds one copy back to the shelf.
6. Writes a `RETURNED` stock log entry.
7. Wakes the first member in the reservation queue for that title.

## Fines

| Rule | Value |
| --- | --- |
| Fine per overdue day | $0.50 (`FINE_RATE`) |
| A partial day counts as | a whole day |
| Unpaid fines that block a borrow | $10.00 (`FINE_BLOCK_THRESHOLD`) |

The fine is `ceil(seconds overdue / 86400) * 0.50`. `math.ceil` is what makes a
partial day count as a full one, so returning six hours late costs $0.50, the
same as returning a second late.

The fine is calculated on return and saved on the loan row, so the amount a
member is charged does not change after the book comes back. While a loan is
still out, the running fine is calculated on the fly from the due date, which is
what the overdue list shows.

Returning on time costs nothing, and that loan is marked as paid from the
start. A librarian settles a fine with `POST /api/fines/pay/`, which records a
`FinePayment` row.

## Renewals

A loan can be renewed once, and only when all of this is true:

- the loan is `ACTIVE`, not already overdue;
- it has not been renewed before;
- nobody is waiting for the title, so nobody is left in the queue behind it.

The renewal pushes the due date out by 14 days and sets `renewed = True`.

## Stock

`total_copies` is how many copies exist. `available_copies` is how many are on
the shelf. The difference is what is out on loan.

`available_copies` never goes below zero. A borrow that finds no copy is
refused with `"No copies of this title are available right now."`

A title can be edited freely, except that `total_copies` cannot be set below
the number of copies that are currently on loan. When `total_copies` changes,
`available_copies` moves by the same amount.

A title with an open loan cannot be deleted. The delete is refused with
`"This title has open loans and cannot be deleted."` The stock log survives the
delete either way, because it keeps its own copy of the title and the ISBN.

Low stock is a per-title field, `low_stock_threshold`, default 2. A title with
fewer copies than its threshold is on the librarian's low stock list.

## Reservations

When a title has no copies left, a member can join its queue.

- The queue is FIFO: `position` first, then `created_at` for a tie.
- When a member joins, they take the next free place.
- When a member leaves, the places behind them move up.
- When a copy comes back, the member at the front of the queue is fulfilled,
  gets an in-app notification and an email, and the next member moves to the
  front.
- A member cannot join the same queue twice.

## Concurrency

Borrowing and returning both run inside `transaction.atomic()` and take a row
lock before they touch the stock.

**Borrow** locks the item row with `SELECT ... FOR UPDATE`. A second borrow of
the same title waits for the first to commit, and then reads the already
reduced `available_copies`. Two members cannot both take the last copy.

**Return** locks the loan row and the item row. A second return of the same
loan waits, then finds the loan already `RETURNED` and refuses. The copy cannot
be added twice.

**The queue** locks the reservation rows when it hands out a place, so two
members joining at the same moment cannot take the same position.

The `available_copies` guard is the last line of defence: even if a check were
missed, the count never goes below zero.

`backend/library/tests/test_borrow_concurrency.py` proves this with real
threads. Two members race for the last copy; exactly one gets a 201 and the
other a 400, and the copy count ends at zero.

## Notifications

The only notification the system sends is the reservation one: the member at the
front of the queue is told that a copy is ready for them. It is written as a
`Notification` row that the member reads in the app, and it is also sent as an
email through Django's console backend in development.
