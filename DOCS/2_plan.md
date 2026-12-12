2. Project creation plan
2.1 The TDD loop used in every step
 RED          write ONE failing test      -> commit  test(scope): ...  (tests fail)
 GREEN        smallest code that passes   -> commit  feat(scope): ... (tests pass)
 REFACTOR     clean up, tests stay green  -> commit  refactor(scope): ...
Every AI-assisted commit ends with a blank line and: Co-authored-by: Claude <noreply@anthropic.com>
2.2 Step list
#
Step
Layer
Done when
1
Repo, tooling, master rules
Setup
Monorepo with backend/ and frontend/, first commit
2
Backend scaffold, pytest, health endpoint
Backend
One passing pytest test
3
Database schema and test DB
Backend
Migration runs, test DB resets between tests
4
Register
Backend
FR-1 tests green
5
Login and JWT, auth and admin middleware
Backend
FR-2, FR-3, FR-4 green
6
Create event (unique code)
Backend
FR-5, BR-1 green
7
List upcoming events
Backend
FR-6 green
8
Search events
Backend
FR-7 green
9
Update and delete event
Backend
FR-8, FR-9, BR-1 green
10
Book tickets
Backend
FR-10, BR-2, BR-3, BR-4 green
11
Add seats
Backend
FR-11, BR-8 green
12
My bookings
Backend
FR-12 green
13
Cancel booking
Backend
FR-13, BR-5, BR-6, BR-7 green
14
Hardening: concurrency, coverage, cleanup
Backend
NFR-1, NFR-2 met
15
Frontend scaffold, Tailwind, API client, auth context
Frontend
Vitest runs, app boots
16
Register and login pages, protected routes
Frontend
Auth flow tests green
17
Events dashboard, search and filters
Frontend
FR-6, FR-7 UI green
18
Book modal with ticket count
Frontend
Button disabled rules tested
19
My Bookings and Cancel
Frontend
FR-12, FR-13 UI green
20
Admin UI: event CRUD and add seats
Frontend
FR-8, FR-9, FR-11 UI green
21
UI polish, responsive, accessibility
Frontend
Looks good at 360px and 1280px
22
README, screenshots, test report, prompts folder
Docs
All deliverables present
23
Deploy (bonus) and submit
Release
Live links or git bundle verified
Suggested pace: backend steps 2 to 14 first (the part graded most heavily for TDD), then the frontend.