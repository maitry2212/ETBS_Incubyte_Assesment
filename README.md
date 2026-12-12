# Event Ticket Booking System (ETBS)

Simple full-stack Event Ticket Booking System built with **FastAPI + SQLAlchemy + Neon PostgreSQL** and **React + TypeScript + Tailwind CSS**.

## Tech Stack
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0, Pydantic v2, PyJWT, bcrypt, psycopg3 (Neon PostgreSQL)
- **Frontend:** React 19, Vite, TypeScript, Tailwind CSS, React Router
- **Testing:** `pytest` (backend + Neon DB CRUD + concurrency) and `vitest` + React Testing Library (frontend)

## Setup & Run

### 1. Backend
```powershell
cd backend
.\.venv\Scripts\python.exe -m app.seed   # creates admin@etbs.com / Admin123! and sample events
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```
API runs at `http://localhost:8000` (docs at `/docs`, health at `/api/health`).

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```
App runs at `http://localhost:5173` (proxies `/api` to `http://localhost:8000`).

## Tests
```powershell
# Backend (from backend/)
.\.venv\Scripts\pytest.exe -v

# Frontend (from frontend/)
npm test
npm run build
```

## API Summary
- `POST /api/auth/register` · `POST /api/auth/login` · `GET /api/auth/me`
- `GET /api/events` · `GET /api/events/search`
- `POST /api/events` · `PUT /api/events/{id}` · `DELETE /api/events/{id}` · `POST /api/events/{id}/add-seats` *(Admin)*
- `POST /api/events/{id}/book` · `GET /api/bookings/me` · `POST /api/bookings/{id}/cancel`
