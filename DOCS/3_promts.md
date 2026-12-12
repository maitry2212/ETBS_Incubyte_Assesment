3. Prompts for each step
Paste Step 1 first in a new session. Re-paste the Master rules block at the top of every new AI session so the tool never forgets them.
Master rules (paste at the start of every session)
You are my pair-programming partner on an Event Ticket Booking System (Incubyte TDD kata).
Backend: Python 3.12 + FastAPI + Pydantic v2, SQLAlchemy 2.0 + Alembic, PostgreSQL on Neon, pytest + FastAPI TestClient, PyJWT + bcrypt.
Frontend: React + Vite + TypeScript + Tailwind, Vitest + React Testing Library + MSW.
Deploy: Render (API), Vercel (React), Neon (database).

Strict rules:
1. TDD ONLY. For every change work in 3 separate phases and STOP after each so I can commit:
   RED: show only the failing test(s) and the exact command to run them. Do not write implementation.
   GREEN: give the smallest implementation that makes the tests pass. No extra features.
   REFACTOR: improve naming/structure with tests staying green. Explain what changed.
2. After each phase give me a commit message in Conventional Commits style, with a short body saying how AI was used, ending with a blank line and:
   Co-authored-by: Claude <noreply@anthropic.com>
3. Architecture: routers -> services -> repositories. Services hold business rules and depend on Protocols (interfaces); inject with FastAPI Depends. Follow SOLID.
4. Error format everywhere: { error: { code, message, details? } } with statuses 400/401/403/404/409. Convert FastAPI's default 422 validation errors to 400.
5. JSON fields are camelCase as in the SRS (dateTime, seatsAvailable). Use Pydantic alias_generator=to_camel; Python code stays snake_case.
6. Money is stored as integer minor units. Never use floats for money.
7. Add short comments only where a business rule is not obvious. Use clear names and type hints.
8. Give complete copy-ready files, with the file path above each code block. Explain in simple steps. Tell me how to verify each phase.
9. If my request conflicts with the SRS, tell me instead of silently changing it.
Wait for my go-ahead before moving to the next phase.
Step 1: Repo, tooling, SRS in the repo
Help me set up a fresh Git repo for the Event Ticket Booking System with this layout:
/backend, /frontend, /docs/SRS.md, /prompts, README.md, .gitignore, .editorconfig.
Give me the exact terminal commands (git init, folders) and a starter README with headings only: Overview, Tech stack, Setup, API, Screenshots, Test report, My AI Usage.
Also give a .gitignore for Python (venv, __pycache__), Node, env files and build output, and a root .env.example note.
This step has no logic to test, so just give me the first commits:
  chore: initialise repository structure
  docs: add SRS
The first commit must be dated after I received the assessment.
Step 2: Backend scaffold and health check
Step 2: backend scaffold. Work inside /backend.
Set up: Python 3.12 virtual env and requirements.txt (fastapi, uvicorn[standard], pydantic, pydantic-settings, email-validator, sqlalchemy, alembic, psycopg[binary], pyjwt, bcrypt; dev: pytest, pytest-cov, httpx, ruff, black).
Layout: app/main.py (create_app() factory), app/core/config.py (pydantic-settings), app/api/ (routers), app/services/, app/repositories/, app/schemas/, app/models/, tests/. Add pytest.ini and these commands: dev (uvicorn app.main:app --reload), test (pytest), coverage (pytest --cov=app --cov-report=term-missing).
TDD it:
RED: a test using TestClient that GET /api/health returns 200 {status:'ok'}. Show the failing test only.
GREEN: minimal create_app() and the route.
REFACTOR: add exception handlers so every error returns { error: { code, message, details? } }, including FastAPI's default 422 validation errors converted to 400 VALIDATION_ERROR. Add tests for an unknown route (404 in that format) and an invalid request body (400 in that format).
Step 3: Database schema and test database
Step 3: database on Neon. Use SQLAlchemy 2.0 (typed Mapped[] models) + Alembic + psycopg 3.
Models from SRS section 1.7: User (role enum USER/ADMIN), Event (code unique, price_minor int, seats_available int with CHECK >= 0, date_time timezone-aware), Booking (status enum CONFIRMED/CANCELLED, total_price_minor, booked_at).
Give me: the models, a session factory with a get_db dependency, Alembic setup and the first migration, .env.example with DATABASE_URL (Neon connection string with sslmode=require) and TEST_DATABASE_URL (a separate Neon branch), and a conftest.py that points tests at TEST_DATABASE_URL (refuse to run if it equals DATABASE_URL), builds the schema once with Alembic, and truncates all tables before each test.
Explain how to create the Neon project plus a dev branch and a test branch, and when to use the pooled versus the direct connection string (use direct for migrations).
TDD it:
RED: a test that creates a User and reads it back; a test that two Events with the same code violate the unique constraint; a test that negative seats_available violates the CHECK. They fail because no migration exists yet.
GREEN: models and migration.
REFACTOR: tidy test helpers (tests/factories.py with make_user and make_event).
Step 4: Register (FR-1)
Step 4: POST /api/auth/register.
Behaviour: body {name, email, password}. Validate with a Pydantic model (name required, EmailStr email, password min 8). Hash with bcrypt. Role is always USER. Return 201 with the user WITHOUT password_hash (use a separate response model). Duplicate email returns 409.
TDD plan, one test at a time, each with its own RED then GREEN:
1) creates a user and returns 201 without password fields
2) stores a hashed password, not plain text
3) rejects invalid email (400) and short password (400)
4) rejects duplicate email (409)
Build it as AuthService with a UserRepository Protocol (interface) so I can also unit-test the service with a fake repository. Inject services with FastAPI Depends.
Finish with a REFACTOR phase for the router/service split.
Step 5: Login, JWT, auth and admin middleware (FR-2, FR-3, FR-4)
Step 5: login and security dependencies.
Build POST /api/auth/login returning { token, user }. JWT (PyJWT) payload has sub (user id) and role; expiry and secret come from settings (JWT_SECRET, JWT_EXPIRES_MINUTES). Wrong email or password both return 401 with the same message (do not reveal which was wrong).
Build FastAPI dependencies: get_current_user (401 for missing, malformed, bad-signature and expired tokens, reading the Bearer header) and require_admin (403 for role USER).
TDD plan, one at a time: login success returns a verifiable token; wrong password 401; unknown email 401; get_current_user rejects no token / garbage token / expired token; it returns the right user; require_admin allows ADMIN and blocks USER with 403.
Use a tiny test-only router to test the dependencies in isolation, and pytest fixtures that log in as a user or admin and return auth headers.
REFACTOR: move token creation/verification into a TokenService behind a Protocol.
Step 6: Create event (FR-5, BR-1)
Step 6: POST /api/events (Admin only).
Fields: code, name, venue, category, dateTime (ISO 8601), price (decimal in the request, stored as price_minor), seatsAvailable.
Rules: code required and unique (409 EVENT_CODE_EXISTS with a clear message); seatsAvailable integer >= 0; price >= 0; category is an Enum of concert, conference, sports, theatre; dateTime must be a valid timezone-aware date. Non-admin gets 403, no token gets 401.
TDD plan, one at a time: admin creates event (201, has id); user gets 403; no token 401; duplicate code 409 and only one row in DB; invalid payloads 400 with details; price is stored as minor units.
Implement EventService with an EventRepository Protocol. REFACTOR: put the Pydantic schemas in app/schemas/event.py (EventCreate, EventUpdate, EventOut) so they can be reused.
Step 7: List upcoming events (FR-6)
Step 7: GET /api/events (any logged-in user).
Return only events whose dateTime is in the future, ordered by dateTime ascending. Past events must not appear.
To make time testable, inject a Clock interface (now(): Date) into EventService instead of calling new Date() directly. Explain why this helps TDD.
TDD plan: returns only future events; excludes an event whose time just passed; sorted soonest first; 401 without token; empty array when none.
REFACTOR: make sure the Clock is reused by the booking service later.
Step 8: Search events (FR-7)
Step 8: GET /api/events/search (logged-in users). Query params, all optional and combined with AND:
q (name contains, case-insensitive), venue (contains, case-insensitive), category (exact), dateFrom, dateTo (inclusive range on dateTime), minPrice, maxPrice (inclusive, decimals converted to minor units).
Register the route BEFORE /api/events/:id and add a test proving 'search' is not treated as an id.
Search should still return upcoming events only unless I say otherwise; ask me to confirm this decision before coding.
TDD plan, one filter per RED/GREEN cycle: by name, by venue, by category, by date range, by price range, combined filters, invalid ranges (minPrice > maxPrice returns 400), no match returns [].
REFACTOR: build the filter as a small EventSearchCriteria object so the repository stays clean (Open/Closed principle).
Step 9: Update and delete event (FR-8, FR-9, BR-1)
Step 9: PUT /api/events/:id and DELETE /api/events/:id (Admin only).
PUT updates name, venue, category, dateTime, price, code. It must NOT change seatsAvailable (seats change only via book, cancel, add-seats). Changing code to one used by ANOTHER event returns 409; keeping its own code is fine. 404 for unknown id.
DELETE returns 204. If the event has confirmed bookings return 409 EVENT_HAS_BOOKINGS. 404 for unknown id.
TDD plan: update success; own code unchanged is allowed; duplicate code of another event 409; ignores seatsAvailable in body; 403 for user; 404 unknown; delete success; delete with confirmed booking 409; delete with only cancelled bookings is allowed.
REFACTOR: share validation between create and update.
Step 10: Book tickets (FR-10, BR-2, BR-3, BR-4)
Step 10: POST /api/events/:id/book with body {tickets}.
This is the most important rule set, so go slowly, one rule per RED/GREEN cycle:
1) valid booking returns 201 and creates a CONFIRMED booking
2) seatsAvailable decreases by exactly the ticket count
3) totalPriceMinor = event price at booking time x tickets (add a test that changes the event price afterwards and checks the old booking total is unchanged)
4) tickets must be an integer >= 1: reject 0, -1, 1.5, '2', null, missing (400) and seats do NOT change
5) tickets greater than seatsAvailable is rejected (409 NOT_ENOUGH_SEATS) and seats do NOT change
6) booking exactly all remaining seats works and leaves 0
7) past event (dateTime <= now, using the injected Clock) is rejected 409 EVENT_STARTED
8) unknown event 404; no token 401
9) booking record stores userId, eventId, tickets, total, bookedAt, status
Implement in a single database transaction in BookingService with a BookingRepository interface. Use a conditional update (decrement only WHERE seatsAvailable >= tickets) so overselling is impossible.
REFACTOR: extract small functions such as validateTicketCount and calculateTotal.
Step 11: Add seats (FR-11, BR-8)
Step 11: POST /api/events/:id/add-seats with body {seats} (Admin only).
Rules: seats must be an integer >= 1 (reject 0, negatives, decimals, strings with 400). seatsAvailable increases by exactly that number. 404 unknown event, 403 for users, 401 without token. Return the updated event.
TDD plan: success increases seats; invalid values rejected and seats unchanged; 403/401/404 cases; adding seats to a sold-out event makes it bookable again (integration test combining with Step 10).
REFACTOR: reuse the integer validator from the booking code.
Step 12: My bookings (FR-12)
Step 12: GET /api/bookings/me.
Return only the logged-in user's bookings (both confirmed and cancelled), newest first, each including event name, venue, dateTime, tickets, totalPrice, status, bookedAt, and a computed boolean canCancel (true only if status is CONFIRMED and the event has not started).
TDD plan: user sees only own bookings (create two users and prove no leakage); includes cancelled ones; newest first; canCancel true/false cases using the Clock; empty list; 401 without token.
REFACTOR: move the canCancel logic into a pure function with its own unit tests.
Step 13: Cancel booking (FR-13, BR-5, BR-6, BR-7)
Step 13: POST /api/bookings/:id/cancel.
Rules, one RED/GREEN cycle each:
1) owner cancels: status becomes CANCELLED, returns 200
2) tickets are added back to the event's seatsAvailable
3) another user (even an admin) cancelling it gets 403 and nothing changes
4) cancelling an already cancelled booking returns 409 ALREADY_CANCELLED and seats are NOT returned twice
5) event already started returns 409 EVENT_STARTED and nothing changes
6) unknown booking 404; no token 401
Run status update and seat return in ONE transaction. Make the status change conditional (update where status = CONFIRMED) so two parallel cancel requests cannot both return seats.
REFACTOR: share the 'event has started' check with BookingService via the Clock.
Step 14: Backend hardening
Step 14: hardening. Do these as separate RED/GREEN cycles:
1) Concurrency test: create an event with 5 seats, fire 10 parallel booking requests of 1 ticket each (ThreadPoolExecutor with the TestClient), assert exactly 5 succeed, 5 get 409, seats_available is 0.
2) Concurrency test: two parallel cancels of the same booking return seats only once.
3) Add CORS middleware (origins from the CORS_ORIGINS env variable), rate limiting on /api/auth (slowapi), and basic security headers, each with a test where practical.
4) Run coverage (pytest --cov=app --cov-report=term-missing). List files under 90% and propose meaningful tests for the gaps (no pointless tests just to raise the number).
5) Add a seed script (python -m app.scripts.seed) that creates one admin from env variables and a few sample events.
REFACTOR: remove duplication, ensure every service has clear docstrings. Give me the final backend test summary I can paste into the README.
Step 15: Frontend scaffold
Step 15: frontend in /frontend. Create Vite + React + TypeScript, install and configure Tailwind CSS, React Router, Vitest, React Testing Library, jest-dom and MSW.
Build: an api client (fetch wrapper that adds the Bearer token and normalises the { error } format), and an AuthContext (token, user, login, logout, persisted in localStorage).
TDD plan: RED: api client attaches the Authorization header when logged in; throws a typed ApiError with the server message on non-2xx. AuthContext restores the user from storage and logout clears it.
GREEN then REFACTOR as usual. Use MSW to mock the backend. Give me the Vitest config and setup file too.
Step 16: Register and login pages
Step 16: auth pages and route protection.
Pages: Register (name, email, password, confirm password) and Login. Show inline field errors and the server error message. Disable the submit button while loading. After login go to the dashboard. A ProtectedRoute redirects to /login; an AdminRoute redirects non-admins away.
TDD plan with React Testing Library (query by role/label, not by class): shows validation errors; submits correct payload; shows server error for wrong password; redirects after success; ProtectedRoute blocks anonymous users; AdminRoute blocks normal users.
Design: clean card layout, mobile first, accessible labels.
Step 17: Events dashboard, search and filters
Step 17: dashboard.
Show upcoming events as responsive cards (1 column on mobile, 2 on tablet, 3 on desktop) with name, category badge, venue, formatted date and time, price, seats left, and states for Sold out and Started.
Add a filter bar: text search (debounced), category select, date from/to, min/max price, and a Clear button. It calls /api/events/search.
TDD plan: renders cards from the API; shows skeleton while loading; empty state message; error state with retry; typing in search sends the right query params (use MSW to assert); clearing filters reloads the full list; sold-out badge appears when seatsAvailable is 0.
Extract EventCard and FilterBar components in the REFACTOR phase.
Step 18: Book modal
Step 18: booking flow.
Each EventCard has a Book button that opens a modal with a ticket count stepper (min 1, max = seats left), the live total price, and Confirm. Show the server error if booking fails and a success toast on success, then refresh the event list.
The Book button must be DISABLED when the event is sold out or has already started (show a tooltip/label saying why).
TDD plan: button disabled when sold out; disabled when started; modal opens; stepper cannot go below 1 or above seats left; total price updates; confirm sends { tickets }; success closes modal and refreshes; server 409 message is displayed; modal closes with Escape and traps focus.
Step 19: My Bookings and Cancel
Step 19: My Bookings page.
List bookings with event name, date, tickets, total price, status badge (confirmed/cancelled) and booked date. Show a Cancel button only when canCancel is true. Cancel asks for confirmation in a small dialog, then updates the row.
TDD plan: renders bookings; empty state with link to events; Cancel button hidden for cancelled and for started events; confirm dialog appears; confirming calls the cancel endpoint and the row becomes cancelled; failure shows the server message; list is sorted newest first.
Step 20: Admin UI
Step 20: admin area (visible only to ADMIN users, nav link hidden for others).
Build: an events table with Edit, Delete, and Add seats actions; a create/edit event form (code, name, venue, category select, datetime-local, price, seats for create only); an Add seats dialog; a delete confirmation dialog.
TDD plan: nav link hidden for normal users; form validation messages; create submits the right payload; duplicate code server error is shown on the code field; edit pre-fills values and does not send seatsAvailable; delete asks confirmation and removes the row; delete error EVENT_HAS_BOOKINGS is shown clearly; add seats updates the count shown.
Reuse the same EventForm component for create and edit (REFACTOR).
Step 21: Polish, responsiveness, accessibility
Step 21: polish. No new features. Improve the design: consistent colour palette and typography, a sticky navbar with a mobile menu, hero/heading area on the dashboard, category colours, card hover states, toast notifications, skeleton loaders, a friendly 404 page, and dark-mode friendly colours if easy.
Check responsive layouts at 360px, 768px and 1280px. Check accessibility: labels, focus rings, alt text, aria-live for toasts, colour contrast, keyboard use of modals.
Do it with tests still green. Add a small test or two where behaviour changes (for example the mobile menu toggles). Give commits in 'style:' and 'refactor:' form.
Step 22: README, screenshots, test report, prompts folder
Step 22: documentation. Draft README.md with:
1) project explanation and feature list
2) tech stack and architecture diagram (ASCII or Mermaid)
3) local setup for backend (Postgres, .env, migrate, seed, run) and frontend (install, env, run), plus how to run tests
4) API summary table with examples
5) a Screenshots section listing the exact screenshots I should capture (login, dashboard, filters, booking modal, my bookings, admin events, mobile view)
6) Test report section with a template for pasting backend and frontend results and coverage tables
7) a 'My AI Usage' section template with sub-headings: tools used, how I used them (per phase), reflection (what helped, what I had to correct, what I verified myself).
Leave the reflection for me to write in my own words. Also remind me how to name and store exported chats in /prompts without editing them.
Step 23: Deploy (bonus) and submit
Step 23: release. Give me a step-by-step deployment guide for Neon + Render + Vercel:
1) Neon: create the production project/branch, copy the pooled connection string for the app and the direct one for migrations.
2) Render: new Web Service from my repo, root directory backend, build command pip install -r requirements.txt, start command 'alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT' (migrations in the start command), env vars DATABASE_URL, JWT_SECRET, JWT_EXPIRES_MINUTES, CORS_ORIGINS and PYTHON_VERSION (3.12), health check path /api/health. Explain how to run the admin seed script once.
3) Vercel: import the repo, root directory frontend, framework Vite, env VITE_API_URL set to the Render URL, and a vercel.json rewrite so React Router deep links work on refresh.
4) Set CORS_ORIGINS to the Vercel URL and redeploy. Explain the Render free-plan sleep behaviour (the first request after idle can be slow) and how to mention it in the README.
5) A production smoke-test checklist (register, login, create event as admin, book, cancel).
Then give me a final submission checklist: tests green, coverage numbers in README, red/green/refactor visible in git log, Co-authored-by on AI commits, prompts/ folder complete and unedited, first commit date is after I received the assessment, no secrets committed, live links in README, and the exact commands:
  git bundle create <my-full-name>.bundle --all
  git bundle verify <my-full-name>.bundle