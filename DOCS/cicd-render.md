# Custom CI/CD Pipeline Guide: GitHub Actions -> Render (Backend Only)

This guide sets up a custom CI/CD pipeline using [backend-cicd.yml](file:///../.github/workflows/backend-cicd.yml) so that **Render only deploys when backend code changes are pushed to `main` and all backend tests pass**.

---

## How the Pipeline Works

1. **Path Filtering (`backend/**`)**:
   - Pushing changes only to `frontend/` or `DOCS/` does **not** trigger a Render backend deployment.
   - Pushing changes inside `backend/` to `main` triggers the workflow automatically.
2. **CI (`test` job)**:
   - Installs `backend/requirements.txt` on Python 3.12 and runs `pytest -v tests/test_health.py tests/test_api.py tests/test_models.py`.
   - If any test fails, deployment is blocked.
3. **CD (`deploy` job)**:
   - Runs only after `test` passes on `main` (skipped on Pull Requests).
   - Sends a `POST` request to your Render **Deploy Hook** URL stored in GitHub Secrets.

---

## Step 1: Turn Off Render's Built-In Auto-Deploy

By default, Render deploys on *every* commit to `main`—even if tests fail or only frontend files changed. Disable it so GitHub Actions controls deployments:

1. Open your **Render Dashboard** and select your backend Web Service (`etbs-backend`).
2. Go to **Settings -> Build & Deploy**.
3. Set **Auto-Deploy** to **`No`** (or **Off**) and save.

---

## Step 2: Copy Your Render Deploy Hook URL

1. In the same Render service, go to **Settings -> Build & Deploy**.
2. Scroll to **Deploy Hook** and copy the URL (looks like `https://api.render.com/deploy/srv-xxxxx?key=yyyyy`).

> **Keep this URL secret** — anyone with this URL can trigger a deploy of your service.

---

## Step 3: Add the Secret to GitHub

1. Open your repository on **GitHub**.
2. Go to **Settings -> Secrets and variables -> Actions**.
3. Click **New repository secret**:
   - **Name:** `RENDER_DEPLOY_HOOK_URL`
   - **Value:** Paste the Render Deploy Hook URL from Step 2.
4. Click **Add secret**.

---

## Step 4: Push the Workflow File

Commit and push [backend-cicd.yml](file:///../.github/workflows/backend-cicd.yml) to `main`:

```powershell
git add .github/workflows/backend-cicd.yml DOCS/cicd-render.md
git commit -m "ci: add custom GitHub Actions CI/CD pipeline for Render backend"
git push
```

---

## Step 5: Verify the Pipeline

1. Make a small edit inside `backend/` (or click **Run workflow** under **GitHub -> Actions -> Backend CI/CD to Render**).
2. Watch the **Actions** tab on GitHub:
   - `test` job runs `pytest` and passes.
   - `deploy` job triggers `POST $RENDER_DEPLOY_HOOK_URL`.
3. Open **Render -> Events / Logs** and confirm a new **Deploy Hook** deployment started automatically.
4. Make a test change in `DOCS/` or `frontend/` and push — verify **Backend CI/CD to Render** does **not** run.

---

## Optional: Also Run `test_neon_crud.py` in CI

If you want CI to also run `tests/test_neon_crud.py` against a test Neon branch:
1. Add a `DATABASE_URL` secret (pointing to a **test** Neon branch, not production) in **GitHub -> Settings -> Secrets and variables -> Actions**.
2. Update the test command in `.github/workflows/backend-cicd.yml` to:
   ```yaml
   - name: Run backend tests
     env:
       DATABASE_URL: ${{ secrets.DATABASE_URL }}
     run: pytest -v
   ```
