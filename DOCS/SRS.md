# Software Requirements Specification (SRS)
1.1 Purpose and scope
A full-stack web app where users browse and book tickets for upcoming events and admins manage events and seat capacity. It has a REST API, a database, and a React single-page app.
1.2 Actors
Actor
Can do
Visitor
Register, log in
User
Everything a visitor can, plus view/search events, book, view own bookings, cancel own booking
Admin
Everything a user can, plus create/update/delete events and add seats
1.3 System overview
+------------------+     HTTPS/JSON      +---------------------+    SQL (SSL)    +-------------+
| React SPA        |  ---------------->  | FastAPI (Python)    |  ------------>  | Neon        |
| Vite + Tailwind  |  <----------------  | routers > services  |  <------------  | PostgreSQL  |
| hosted on Vercel |   Bearer <token>    | > repositories      |                 +-------------+
+------------------+                     | hosted on Render    |
                                         +---------------------+
Backend layering (supports SOLID): routes/controllers (HTTP only) → services (business rules, unit-tested) → repositories (database access). Services depend on repository interfaces so they can be tested with fakes.
1.4 Functional requirements
ID
Requirement
FR-1
A visitor can register with name, email, password. Email must be unique. Password is stored hashed.
FR-2
A user can log in with email and password and receives a JWT.
FR-3
Protected endpoints reject missing/invalid/expired tokens with 401.
FR-4
Admin-only endpoints reject non-admins with 403.
FR-5
An admin can create an event: unique ID, unique event code, name, venue, category, date and time, ticket price, seats available.
FR-6
Any logged-in user can list all upcoming events (start time in the future), soonest first.
FR-7
Any logged-in user can search events by name, venue, category, date range and price range (filters combine with AND, all optional).
FR-8
An admin can update an event's details.
FR-9
An admin can delete an event.
FR-10
A user can book N tickets for an event; seats available drop by N.
FR-11
An admin can add seats to an event; seats available rise by that amount.
FR-12
A user can list their own bookings.
FR-13
A user can cancel their own booking before the event starts; seats are returned.
FR-14
The SPA offers register/login, event dashboard, search and filters, a Book flow with ticket count, My Bookings with Cancel, and an admin area for event CRUD and add-seats.
1.5 Business rules
ID
Rule
BR-1
Event code is unique. Create or update with an existing code is rejected (409, clear message).
BR-2
Tickets must be a whole number ≥ 1 and ≤ seats available. Otherwise reject with a clear error and seats available must not change.
BR-3
An event whose date and time have passed cannot be booked.
BR-4
A booking stores: user, event, tickets, total price (price at time of booking × tickets), booked-at timestamp, status (confirmed or cancelled).
BR-5
Only the booking's owner can cancel it, and only before the event starts.
BR-6
Cancelling sets status to cancelled and adds the tickets back to seats available.
BR-7
A booking cannot be cancelled twice.
BR-8
Seats added must be a whole number ≥ 1.
1.6 API specification
Method and path
Auth
Body / query
Success
POST /api/auth/register
none
name, email, password
201 user (no password)
POST /api/auth/login
none
email, password
200 token + user
POST /api/events
Admin
code, name, venue, category, dateTime, price, seatsAvailable
201 event
GET /api/events
User
none
200 upcoming events
GET /api/events/search
User
q, venue, category, dateFrom, dateTo, minPrice, maxPrice
200 events
PUT /api/events/:id
Admin
event fields
200 event
DELETE /api/events/:id
Admin
none
204
POST /api/events/:id/book
User
tickets
201 booking
POST /api/events/:id/add-seats
Admin
seats
200 event
GET /api/bookings/me
User
none
200 bookings
POST /api/bookings/:id/cancel
User (owner)
none
200 booking
Route note: register /api/events/search before /api/events/:id, or FastAPI will treat search as an ID.
Error format (all endpoints): { error: { code: 'STRING_CODE', message: 'Human readable', details?: [...] } }
FastAPI note: by default FastAPI answers validation errors with status 422 and its own body. Register exception handlers so validation errors return 400 and every error uses the format above.
Status
Used for
400
Validation failure (bad ticket count, missing fields, bad date)
401
Missing or bad token, wrong login
403
Not admin, or cancelling someone else's booking
404
Event or booking not found
409
Business conflict (duplicate code or email, not enough seats, past event, already cancelled)
1.7 Data model
User     (id PK, name, email UNIQUE, passwordHash, role: USER|ADMIN, createdAt)
Event    (id PK, code UNIQUE, name, venue, category, dateTime, priceMinor INT, seatsAvailable INT >= 0, createdAt, updatedAt)
Booking  (id PK, userId FK, eventId FK, tickets INT >= 1, totalPriceMinor INT, bookedAt, status: CONFIRMED|CANCELLED)

User 1---* Booking *---1 Event
Prices are stored as integers in minor units (paise/cents) to avoid floating point errors. The API can expose them as decimals.
1.8 Non-functional requirements
ID
Requirement
NFR-1
Backend line coverage ≥ 90% (services ≥ 95%).
NFR-2
Booking and cancel run in a DB transaction. Seat decrement uses a conditional update (WHERE seatsAvailable >= n) so two users can never oversell the last seats.
NFR-3
Passwords hashed with bcrypt, never returned. JWT secret from environment variables.
NFR-4
Input validated on every endpoint.
NFR-5
UI is responsive (mobile first), keyboard accessible, shows loading and error states.
NFR-6
Clean code: SOLID, meaningful names, comments on non-obvious rules.
1.9 Assumptions (my decisions where the kata is silent)
Check these are fine with you; change them before you start building.
1.  Roles are USER and ADMIN. Register always creates a USER. The first admin is created by a seed script using env variables.
2.  Seats are changed only through book, cancel and add-seats. PUT updates other fields and cannot change seatsAvailable.
3.  Deleting an event that still has confirmed bookings is rejected with 409. Events with no confirmed bookings can be deleted.
4.  'Started' means dateTime <= now. Booking and cancelling are blocked from that moment.
5.  Booking responses and prices are in a single currency (INR), shown with a symbol in the UI.
6.  A user may book the same event more than once. Each booking is a separate record.
