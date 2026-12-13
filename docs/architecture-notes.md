# Project documentation update
_Exported on 12/9/2026 at 22:40:36 GMT+5 from Cursor (3.31.15)_

---

**User**

@library-system is mera project folder is koo achy se analyze kro properly document update kro or docs k liye ek alag folder bana sary docs isi m rakho professionally or pury project ko summarize kro achy se

---

**Cursor**

Main `library-system` ko pehle structure, existing docs, aur core flows se analyze karta hoon, phir saari documentation ek alag professional `docs` folder mein update karunga.

Core logic, routes, aur existing setup files padh raha hoon taake docs actual behavior se match karein.

Code, schema, aur routes actual behavior se match ho chuke hain. Ab documentation `docs/` mein likh raha hoon, aur root README ko us folder ka short entry point bana raha hoon.

`library-system` ka poora source, schema, routes, aur purana README code ke against check ho chuka hai. Saari documentation ab `library-system/docs/` mein hai, aur root `README.md` sirf short entry point reh gaya hai jo us folder ko point karta hai.

| Document | Kya hai |
| --- | --- |
| [docs/README.md](library-system/docs/README.md) | Index |
| [Overview](library-system/docs/overview.md) | Roles, screens, demo data |
| [Architecture](library-system/docs/architecture.md) | Stack, folders, request flow |
| [Data model](library-system/docs/data-model.md) | Tables, relations, seed |
| [Business rules](library-system/docs/business-rules.md) | Loans, fines, stock, concurrency |
| [API reference](library-system/docs/api-reference.md) | Har route, access, aur payload |
| [Authentication](library-system/docs/authentication.md) | Session aur server-side role checks |
| [Setup](library-system/docs/setup.md) | Local, Docker, publishing |
| [Testing](library-system/docs/testing.md) | Vitest kya cover karta hai |

## Project summary

Yeh ek chhoti library ka desk hai. Visitor public shelf (`/`) aur book page (`/items/[id]`) bina login ke dekh sakta hai. Member catalogue search karta hai, book borrow karta hai, ek dafa renew karta hai, aur copies khatam hon to queue join karta hai. Librarian dashboard, stock, returns, aur fine payment sambhalta hai.

Stack Next.js 16 (App Router), React 19, TypeScript, Prisma 7, PostgreSQL, Auth.js credentials (JWT), Tailwind 4, Zod, aur bcrypt hai. Pages server components se data padhti hain. Mutations `/api/*` route handlers se hoti hain. Login aur register server actions se hain. Role check UI par nahi chhoda: `src/proxy.ts` aur har handler dono server par session aur role dekhte hain.

Teen roles hain. Borrow sirf `MEMBER` kar sakta hai. Return, stock, item create/edit/delete, dashboard, aur fine payment sirf `LIBRARIAN`. Naya account hamesha member banta hai.

Loan 14 din ka hai. Ek member ke 3 open loans (`ACTIVE` + `OVERDUE`) ho sakte hain, aur wahi book dobara nahi le sakta jab tak pehli wapas na ho. Fine due date aur return time se $0.50 per day hai. Partial day bhi ek din count hota hai. On-time return $0 hai. Amount return par loan row par save hota hai. $10 ya us se zyada unpaid fine agla borrow rok deti hai. Renew sirf ek dafa, aur sirf `ACTIVE` loan par.

Borrow aur return `prisma.$transaction` ke andar hain. Item row `SELECT … FOR UPDATE` se lock hoti hai, phir `availableCopies` sirf tab ghat-ti hai jab abhi zero se upar ho. Doosri return copy dobara add nahi karti.

Seed teen accounts banata hai: `librarian@lib.com` / `librarian123`, `member1@lib.com` aur `member2@lib.com` / `member123`. `member1` pehle se 4 open loans par hai, is liye naya borrow `member2` se try karo. Vitest fines, borrow race, return, stock, access, aur validation cover karta hai. Playwright is repo mein nahi hai.

---

**User**

You are a senior full-stack engineer migrating a Library Management System from monolithic Next.js to a decoupled architecture:

**CURRENT STATE:**
- Working Next.js 16 app with Prisma + PostgreSQL
- All business logic in Next.js API routes
- Auth: NextAuth.js with JWT
- Frontend: React Server Components + Tailwind 4

**TARGET STATE:**
- Frontend: Next.js 16 (App Router) + TypeScript + Tailwind 4 — becomes API consumer only
- Backend: Django 5 + Django REST Framework + PostgreSQL
- Auth: JWT via djangorestframework-simplejwt (httpOnly cookies)
- Tests: pytest + pytest-django for backend, Vitest for frontend

**BUSINESS RULES (MUST PRESERVE EXACTLY):**
1. Loan duration: 14 days, auto-set on borrow
2. Max active loans per member: 3 (ACTIVE + OVERDUE count)
3. No duplicate borrow of same item while active
4. Fine rate: $0.50/day overdue, partial day = 1 day
5. Fine calculated on return, saved to loan row
6. Unpaid fines ≥ $10 block new borrows
7. Renew: once per loan, only ACTIVE status, not if reserved
8. Concurrency: SELECT … FOR UPDATE on item row inside transaction.atomic()
9. Available copies never drop below 0
10. Return is idempotent — double return doesn't add copies
11. Reservation queue: FIFO by created_at, auto-notify next when returned
12. Low stock threshold: per-item field, default 2
13. Item with active loans cannot be deleted
14. Roles: MEMBER (default), LIBRARIAN — server-enforced on every protected endpoint

**DESIGN SYSTEM (FRONTEND):**
- Background: #f8fafc, Cards: white with border #e2e8f0, rounded-2xl
- Primary: #6366f1 (indigo), Success: #10b981, Warning: #f59e0b, Danger: #ef4444
- Font: Inter (body), JetBrains Mono (ISBN/code only)
- Icons: lucide-react
- Components: shadcn/ui

**PROJECT STRUCTURE:**
library-system/
├── backend/          # Django project
│   ├── config/       # settings, urls, wsgi
│   ├── accounts/     # users, auth, JWT
│   ├── catalogue/    # items, categories
│   ├── loans/        # borrow, return, renew
│   ├── reservations/ # queue logic
│   └── fines/        # calculation, payment
├── frontend/         # Next.js app (existing, to be refactored)
├── docker-compose.yml
└── README.md

**RULES FOR YOU:**
- Work step by step. Ask me to confirm each phase before moving on.
- Write production-ready, typed, tested code.
- Every API endpoint must have a corresponding pytest.
- Use select_for_update() for all stock mutations.
- Never expose stack traces to client — log server-side, return clean errors.
- Keep business constants in code (not DB): FINE_RATE, LOAN_DAYS, MAX_LOANS, FINE_BLOCK_THRESHOLD.
- Use httpOnly cookies for JWT (not localStorage) — CSRF-safe.
- CORS: only allow frontend origin.

Acknowledge with "Ready for Phase 1" if you understand the full scope.

---

**Cursor**

Scope clear hai: Next.js API logic Django par shift hogi, frontend sirf client banega, aur jo rules aap ne likhe hain woh current app se kuch jagah alag hain. Phase 1 lock karne se pehle do cheezein confirm karni hain, kyunki yeh API contract badal deti hain.

**Phase 1 se pehle do decisions**

> **Rule 11 says the next person in the reservation queue is auto-notified when a copy is returned. There is no email service in the current app (Contact Member does nothing). How should notify work in the Django backend?**
> - In-app only: a Notification row the member can read via API (no email)
> - Email via Django console backend in dev, plus an in-app Notification row ✔
> - Store the queue event now, but do not send or persist a user-facing notification until a later phase

> **Rule 10 says return is idempotent and a second return must not add copies. The current Next.js API returns 409 Already returned on the second call (stock stays correct). What should the new API do?**
> - Second return of an already returned loan returns 200 with the same loan and does not change stock ✔
> - Keep current behavior: 409 Already returned, and do not change stock

Notify in-app row plus Django console email hoga, aur doosri return 200 degi bina stock badlay. Phase 1 sirf backend foundation hai: models, JWT cookies, aur auth tests. Business endpoints agle phase mein aayenge.

---

**User**

Task 1: Initialize Django Backend and Data Models.

1. Create a new Django project named `core` and an app named `library`.
2. Configure `settings.py` for PostgreSQL, CORS (allow Next.js localhost), and DRF with SimpleJWT.
3. Create a Custom User model (`library.models.User`) inheriting from `AbstractUser`. Add a `role` CharField with choices: `MEMBER`, `LIBRARIAN`. Default is `MEMBER`.
3. Create the following models in `library/models.py`:
   - `Item`: title, author, category, isbn (unique), total_copies (Int), available_copies (Int), low_stock_threshold (Int, default=2), created_at, updated_at.
   - `Loan`: user (FK), item (FK), borrowed_at (auto_now_add), due_date (DateTime), returned_at (DateTime, null=True), fine_amount (Decimal, default=0), fine_paid (Boolean, default=False), renewed (Boolean, default=False), status (CharField: ACTIVE, RETURNED, OVERDUE). Add `unique_together` on (user, item, status='ACTIVE') to prevent duplicate active loans.
   - `Reservation`: user (FK), item (FK), position (Int), created_at (auto_now_add), fulfilled_at (DateTime, null=True).
   - `StockLog`: item (FK), changed_by (FK to User), action (CharField: ADDED, BORROWED, RETURNED, LOST, DAMAGED), quantity (Int), reason (Text, null=True), created_at (auto_now_add).
4. Ensure all models have `__str__` methods and proper `related_name`s.
5. Create `library/management/commands/seed_data.py` to create:
   - 1 Librarian (librarian@lib.com / librarian123)
   - 2 Members (member1@lib.com / member123, member2@lib.com / member123)
   - 15+ sample items (varying stock, some with 1 copy, some low stock)
   - 1 active overdue loan for testing.
6. Write the `serializers.py` for these models.

Generate the code for models, settings updates, and the seed command. Ensure constants are imported from a `library/constants.py` file.

ye bhi add kro plan m

---

**Cursor**

Task 1 plan ko replace nahi karega: `core` project aur single `library` app, models, seed, aur serializers isi Phase 1 mein add ho rahe hain. Pehle plan file padh kar usi hisaab se update karta hoon.

Task 1 `core` project aur ek `library` app maangta hai. Plan ko usi structure par update kar raha hoon: models, settings, seed, aur serializers. Auth endpoints agle phase par rehte hain.

Task 1 plan mein add ho chuka hai. Phase 1 ab sirf Django backend aur data models hai. Next.js app jahan hai wahi rehti hai.

- Project `core` hai aur ek hi app `library` hai, `backend/` ke andar.
- `settings.py` mein PostgreSQL (`library_django`, Prisma ka `library_db` alag rehta hai), CORS sirf `http://localhost:3000`, aur DRF + SimpleJWT hain. Login views is task mein nahi hain.
- `library.models.User` `AbstractUser` se aata hai, `role` default `MEMBER`.
- `Item`, `Loan`, `Reservation`, aur `StockLog` wahi fields ke sath hain jo aap ne likhe. Constants `library/constants.py` se aati hain.
- `seed_data` librarian, do members, 15+ items, aur ek overdue loan banata hai.
- `serializers.py` in models ke liye hai. Password response mein nahi jata.

`unique_together` status par condition nahi le sakta, is liye duplicate active loan ek partial `UniqueConstraint` hai: same user aur item par doosri `ACTIVE` row database reject karega. `OVERDUE` duplicate baad ke borrow service mein rukega.

Cookie login, borrow/return, aur Docker abhi is task se bahar hain. Plan confirm karo to yeh code likhna shuru hoga.

---

**User**

Task 2: Implement Authentication and Role-Based Permissions.

1. Create `library/permissions.py`:
   - `IsLibrarian`: Checks if `request.user.is_authenticated` and `request.user.role == 'LIBRARIAN'`.
   - `IsMemberOrLibrarian`: Checks if authenticated.
2. Create `library/views/auth.py`:
   - `RegisterView`: Accepts email, password, name. Hashes password. Forces role to 'MEMBER'. Returns JWT tokens.
   - `LoginView`: Standard SimpleJWT TokenObtainPairView, but customized to include `role` and `name` in the access token payload.
3. Configure `urls.py` to expose `/api/auth/register/`, `/api/auth/login/`, `/api/auth/refresh/`.
4. Ensure all responses match the `{ "error": "message" }` format on failure (use a custom DRF exception handler in `settings.py`).

Generate the permission classes, auth views, serializers, and the custom exception handler.

Task 3: Implement Concurrency-Safe Borrow and Return APIs.

Create `library/views/transactions.py` with two API views: `BorrowView` and `ReturnView`.

1. BorrowView (POST, requires IsMemberOrLibrarian, but logic restricts to MEMBER):
   - Accepts `item_id`.
   - Use `@transaction.atomic`.
   - Fetch the Item using `Item.objects.select_for_update().get(id=item_id)`.
   - VALIDATIONS (in order):
     a. Check if user has >= MAX_ACTIVE_LOANS (3).
     b. Check if user has unpaid fines >= MAX_UNPAID_FINE (10.00).
     c. Check if user already has an ACTIVE loan for this `item_id`.
     d. Check if `item.available_copies > 0`.
   - If all pass:
     - Decrement `item.available_copies` by 1 and save.
     - Create `Loan` record with `due_date = now + 14 days`, status='ACTIVE'.
     - Create `StockLog` record (action='BORROWED', quantity=-1).
   - Return success JSON. If any validation fails, raise `ValidationError` with a clear message.

2. ReturnView (POST, requires IsLibrarian):
   - Accepts `loan_id`.
   - Use `@transaction.atomic`.
   - Fetch Loan using `Loan.objects.select_for_update().select_related('item', 'user').get(id=loan_id)`.
   - VALIDATIONS:
     a. If `loan.status == 'RETURNED'`, raise error "Already returned" (Idempotency).
   - If valid:
     - Calculate fine: `days_overdue = ceil(max(0, (now - loan.due_date).total_seconds()) / 86400)`. `fine = days_overdue * 0.50`.
     - Update `loan`: `status='RETURNED'`, `returned_at=now`, `fine_amount=fine`.
     - Increment `loan.item.available_copies` by 1 and save.
     - Create `StockLog` record (action='RETURNED', quantity=1).
   - Return success JSON with calculated fine.

Write the exact code for these views. Ensure `math.ceil` is used for partial days. Add comments explaining the `select_for_update()` strategy.


Task 4: Implement Catalogue, Reservations, and Dashboard APIs.

1. `library/views/items.py`:
   - `ItemListView`: GET with search (title/author icontains), category filter, availability filter, and pagination.
   - `ItemDetailView`: GET, PUT, DELETE. DELETE must check if `Loan.objects.filter(item=self.object, status='ACTIVE').exists()`. If yes, return 400 error.
   - `RestockView`: POST to add copies, logs to `StockLog`.
2. `library/views/reservations.py`:
   - `ReserveView`: POST. If `available_copies == 0`, create Reservation. Position = `Reservation.objects.filter(item=item).count() + 1`.
   - FIFO logic: When returning, if reservations exist, the system should conceptually hold it (for now, just ensure the queue is ordered by `position` or `created_at`).
3. `library/views/dashboard.py` (IsLibrarian only):
   - Returns aggregated stats: total_items, copies_on_loan, overdue_loans_count, low_stock_items_count, total_unpaid_fines.
4. Wire all these into `library/urls.py` under `/api/`.

Generate the views, serializers, and URL configurations.


Task 5: Write Pytest Automated Tests.

Create `library/tests/`. Configure `pytest.ini` and `conftest.py` with a test database and factory fixtures (User, Item, Loan).

Write the following tests:
1. `test_borrow_concurrency.py`: 
   - Create an item with `available_copies = 1`.
   - Use `concurrent.futures.ThreadPoolExecutor` to trigger 2 simultaneous borrow requests for the same item by different users.
   - Assert that exactly 1 request succeeds (201) and 1 fails (400), and `available_copies` is exactly 0.
2. `test_fine_calculation.py`:
   - Create a loan with a `due_date` in the past.
   - Trigger return. Assert `fine_amount` matches `ceil(days) * 0.50`.
3. `test_return_idempotency.py`:
   - Return a loan twice. Assert the second return raises an error and stock does not increase twice.
4. `test_permissions.py`:
   - Assert a MEMBER trying to access `/api/dashboard/` gets 403 Forbidden.

Generate the complete test code. Ensure it is ready to run with `pytest`.


ye sb tasks bhi add kro plan m achy se

---

**Cursor**

Tasks 2–5 plan mein jor raha hoon. Do purani decisions in tasks se clash karti hain, is liye plan unhe naye spec ke mutabiq update karega.

Tasks 2, 3, 4, aur 5 plan mein add ho chuke hain. Task 1 wahi hai: `core` project, `library` models, constants, serializers, aur `seed_data`.

**Task 2.** `IsLibrarian` aur `IsMemberOrLibrarian`, register (hamesha `MEMBER`), login with `role` aur `name` access token mein, refresh, aur failures `{ "error": "message" }` custom exception handler se.

**Task 3.** `BorrowView` aur `ReturnView` `transaction.atomic` aur `select_for_update()` ke sath. Borrow checks 3-loan cap, unpaid fines `$10`, duplicate open loan, phir stock. Fine `math.ceil` se `$0.50` per day hai. Borrow stock log `quantity=-1`.

**Task 4.** Item list (search, category, availability, pagination), detail update/delete, restock, reserve queue `position` se, aur librarian dashboard. Sab `/api/` par.

**Task 5.** `pytest.ini`, factories, do simultaneous borrows (ek 201, ek 400, copies 0), fine math, doosri return par error bina extra stock ke, aur member ka dashboard 403.

Do purani choices in tasks ki wajah se badli hain. Doosri return ab 200 nahi, error `Already returned` hai aur stock ek hi dafa badhta hai. Login JSON tokens return karta hai, aur wahi tokens httpOnly cookies mein bhi set hote hain.

Renew, fine payment, aur Next.js ko `frontend/` mein move karna abhi plan se bahar hai. Confirm karo to yeh paanch tasks implement honge.

---

**User**

Implement the plan as specified, it is attached for your reference. Do NOT edit the plan file itself.

To-do's from the plan have already been created. Do not create them again. Mark them as in_progress as you work, starting with the first one. Don't stop until you have completed all the to-dos.

Implement the plan as specified, it is attached for your reference. Do NOT edit the plan file itself.

To-do's from the plan have already been created. Do not create them again. Mark them as in_progress as you work, starting with the first one. Don't stop until you have completed all the to-dos.

---

**Cursor**

Plan Tasks 1–5 implement kar raha hoon. Pehle backend folder aur todo state check karta hoon, phir Django project se shuru karunga.

Stale todos purane layout ke hain. Attached plan ke paanch tasks implement karunga, aur `backend/` abhi empty hai.

---

**User**

Implement the plan as specified, it is attached for your reference. Do NOT edit the plan file itself.

To-do's from the plan have already been created. Do not create them again. Mark them as in_progress as you work, starting with the first one. Don't stop until you have completed all the to-dos.

Implement the plan as specified, it is attached for your reference. Do NOT edit the plan file itself.

To-do's from the plan have already been created. Do not create them again. Mark them as in_progress as you work, starting with the first one. Don't stop until you have completed all the to-dos.

