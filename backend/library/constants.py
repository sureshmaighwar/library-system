"""Business constants for the library domain.

These live in code (not the database) so that policy changes are reviewed
through version control and identical for every environment.
"""

from decimal import Decimal

# --- Loan policy -----------------------------------------------------------

#: How long a loan stays open before it is considered overdue.
LOAN_DAYS = 14

#: Maximum number of simultaneously open loans (ACTIVE + OVERDUE) per member.
MAX_ACTIVE_LOANS = 3

#: A loan may be renewed at most once.
MAX_RENEWALS = 1

#: Renewing pushes the due date out by this many days.
RENEWAL_DAYS = 14

# --- Fines -----------------------------------------------------------------

#: Fine accrued per overdue day, in USD.
FINE_RATE = Decimal("0.50")

#: Unpaid fines at or above this amount block a new borrow.
FINE_BLOCK_THRESHOLD = Decimal("10.00")

# --- Stock -----------------------------------------------------------------

#: Default per-item threshold below which the title is "low stock".
DEFAULT_LOW_STOCK_THRESHOLD = 2

#: Catalogue page size used by the list endpoints.
PAGE_SIZE = 8

#: Hard ceiling on page size for the list endpoints.
MAX_PAGE_SIZE = 50

# --- Roles -----------------------------------------------------------------

ROLE_MEMBER = "MEMBER"
ROLE_LIBRARIAN = "LIBRARIAN"

ROLE_CHOICES = (
    (ROLE_MEMBER, "Member"),
    (ROLE_LIBRARIAN, "Librarian"),
)

# --- Loan status -----------------------------------------------------------

STATUS_ACTIVE = "ACTIVE"
STATUS_RETURNED = "RETURNED"
STATUS_OVERDUE = "OVERDUE"

LOAN_STATUS_CHOICES = (
    (STATUS_ACTIVE, "Active"),
    (STATUS_RETURNED, "Returned"),
    (STATUS_OVERDUE, "Overdue"),
)

#: Statuses that count as an "open" loan for limits and duplicate checks.
OPEN_LOAN_STATUSES = (STATUS_ACTIVE, STATUS_OVERDUE)

# --- Stock log actions -----------------------------------------------------

STOCK_ADDED = "ADDED"
STOCK_BORROWED = "BORROWED"
STOCK_RETURNED = "RETURNED"
STOCK_LOST = "LOST"
STOCK_DAMAGED = "DAMAGED"

STOCK_ACTION_CHOICES = (
    (STOCK_ADDED, "Added"),
    (STOCK_BORROWED, "Borrowed"),
    (STOCK_RETURNED, "Returned"),
    (STOCK_LOST, "Lost"),
    (STOCK_DAMAGED, "Damaged"),
)

# --- Reservations ----------------------------------------------------------

RESERVATION_OPEN = "OPEN"
RESERVATION_FULFILLED = "FULFILLED"
RESERVATION_CANCELLED = "CANCELLED"

RESERVATION_STATUS_CHOICES = (
    (RESERVATION_OPEN, "Open"),
    (RESERVATION_FULFILLED, "Fulfilled"),
    (RESERVATION_CANCELLED, "Cancelled"),
)
