Stack decision (one choice, so every prompt stays consistent)
Layer
Choice
Why
Backend
Python 3.12 + FastAPI
Allowed by the kata, typed, free interactive API docs at /docs
Validation
Pydantic v2
Request and response models, clear field errors
Database
PostgreSQL on Neon (serverless)
Real hosted DB, free tier, branches give you a separate test DB
ORM and migrations
SQLAlchemy 2.0 + Alembic (psycopg 3 driver)
Typed models, versioned schema
Backend tests
pytest + FastAPI TestClient (httpx) + pytest-cov
API-level and unit-level TDD, coverage report
Auth
JWT (PyJWT) + bcrypt
Token auth as required
Frontend
React + Vite + TypeScript + Tailwind CSS
Kata requires React, Tailwind, HTML5, CSS3
Frontend tests
Vitest + React Testing Library + MSW
Component TDD with a mocked API
Deploy
Render (API) + Vercel (React) + Neon (database)
All have f