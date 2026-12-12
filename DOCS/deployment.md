# Deployment Guide (Neon + Render + Vercel)

Follow these steps in order to deploy the **Backend** on **Render** (connected to **Neon PostgreSQL**) and the **Frontend** on **Vercel**.

---

## 1. Prerequisites
- Code pushed to a GitHub repository (including `backend/`, `frontend/`, and `frontend/vercel.json`).
- A **Neon** PostgreSQL database (copy your pooled connection string with `sslmode=require`).
- Accounts on [Render](https://render.com) and [Vercel](https://vercel.com).

> **Important:** Do **not** commit `backend/.env`. Set all secrets as environment variables directly in Render and Vercel.

---

## 2. Deploy Backend on Render

1. Log in to **Render** and click **New + -> Web Service**.
2. Connect your GitHub repository.
3. Configure the service settings:
   - **Name:** `etbs-backend` (or any name)
   - **Root Directory:** `backend`
   - **Runtime:** `Python 3`
   - **Build Command:**
     ```bash
     pip install -r requirements.txt
     ```
   - **Start Command:**
     ```bash
     uvicorn app.main:app --host 0.0.0.0 --port $PORT
     ```
   - **Health Check Path:** `/api/health`
   - **Instance Type:** `Free` (or paid)

4. Add **Environment Variables** in Render:

   | Key | Value |
   | --- | --- |
   | `DATABASE_URL` | Your Neon pooled connection string (`postgresql://...sslmode=require`) |
   | `JWT_SECRET` | A strong random secret (at least 32 characters) |
   | `JWT_EXPIRES_MINUTES` | `120` |
   | `CORS_ORIGINS` | `http://localhost:5173` *(you will update this after deploying Vercel)* |
   | `ADMIN_NAME` | `Admin User` |
   | `ADMIN_EMAIL` | Your admin email (e.g. `admin@etbs.com`) |
   | `ADMIN_PASSWORD` | A strong admin password |
   | `PYTHON_VERSION` | `3.12.7` |

5. Click **Create Web Service** and wait for the deploy to finish.
   - `app/main.py` automatically runs `init_db()` on startup to create any missing tables in Neon.
6. Verify the backend is live by opening:
   ```text
   https://<your-render-service>.onrender.com/api/health
   ```
   Expected response:
   ```json
   {"status":"ok"}
   ```
7. *(Optional)* Seed the admin user and sample events from Render's **Shell** tab (or once locally against the same Neon `DATABASE_URL`):
   ```bash
   python -m app.seed
   ```

---

## 3. Deploy Frontend on Vercel

1. Log in to **Vercel** and click **Add New... -> Project**.
2. Import the same GitHub repository.
3. Configure the project settings:
   - **Framework Preset:** `Vite`
   - **Root Directory:** `frontend`
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
4. Add **Environment Variable** in Vercel:

   | Key | Value |
   | --- | --- |
   | `VITE_API_URL` | `https://<your-render-service>.onrender.com` *(no trailing slash)* |

   > `frontend/vercel.json` is already included so React Router routes (`/login`, `/events`, `/bookings`, `/admin`) work on page refresh without 404 errors.

5. Click **Deploy** and copy your Vercel URL (e.g. `https://your-app.vercel.app`).

---

## 4. Connect Frontend & Backend (CORS)

1. Go back to **Render -> Your Backend Service -> Environment**.
2. Update `CORS_ORIGINS` to include your Vercel URL (comma-separated if keeping localhost):
   ```text
   https://your-app.vercel.app,http://localhost:5173
   ```
3. Save changes (Render automatically redeploys with the updated environment variable).

---

## 5. Post-Deployment Smoke Test

1. Open `https://your-app.vercel.app`.
2. **Register** a new user and verify you are redirected to `/events`.
3. **Book** tickets for a sample event and confirm `seatsAvailable` decreases.
4. Open **My Bookings** and **Cancel** the booking; confirm seats are returned.
5. **Log in as Admin** (using `ADMIN_EMAIL` / `ADMIN_PASSWORD`), open **Admin**, and test creating, editing, adding seats to, and deleting an event.

> **Note on Render Free Tier:** Free Render services sleep after ~15 minutes of inactivity, so the very first request after idle can take 30–50 seconds to wake up.
