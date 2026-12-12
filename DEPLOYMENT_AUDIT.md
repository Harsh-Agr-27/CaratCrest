# CaratCrest — deployment audit (Vercel + Supabase)

Date: 2026-12-12 · Branch audited: `arena/0d9ea555-caratcrest` @ `b53efac` (== `main`)
Live URL: `https://caratcrest.vercel.app` · Vercel project `prj_ebhNohO2Fui0cbZcLPoKGbKmN4kc`
(root dir `CaratCrest`, framework `django`) · Supabase project `cozyuemnunsusdulmkuw`

## TL;DR

The deployment **builds and boots**, but production is misconfigured in a few places that will
cause runtime 500s / broken pages, and there is one live data-exposure risk in Supabase.

| # | Severity | Finding | Fixed here? |
|---|----------|---------|-------------|
| 1 | **Critical** | `DATABASE_URL` must be the Supabase **shared pooler** URL. Vercel has no IPv6 egress; `db.<ref>.supabase.co` resolves to **IPv6 only** → every DB-backed page dies. | config only (README updated) |
| 2 | **High** | `DJANGO_SECRET_KEY` is a *sensitive* Vercel env var and its value could **not be decrypted** by the connector — if it is empty the app silently falls back to the **insecure key committed in `settings.py`**. | config only (README updated) |
| 3 | **High** | No auth in front of the app + all domain tables readable by Supabase's `anon` role via the Data API = **your loan ledger is world-readable** with the public anon key. | no (needs decision) |
| 4 | **Medium** | No `migrate` step anywhere in the Vercel flow. The schema works today by luck; the next model change 500s production. | doc |
| 5 | **Medium** | Python runtime not pinned (build log warns) while `requirements.txt` pins Django 6.1.4, which **requires Python ≥ 3.12**. | ✅ `.python-version` |
| 6 | **Medium** | A **diagnostic middleware commits + a production deploy that dumped 500 tracebacks** to the browser (`debug500.py`, branch `arena/a5a8f8f2-caratcrest`, deployed as production & aliased). Not on `main`, never cleaned up. | flagged (outside this branch) |
| 7 | **Low** | No `.gitignore`; `db.sqlite3` (143 KB), `__pycache__/*.pyc` committed. `db.sqlite3` is a data-leak/confusion vector (currently empty). | ✅ `.gitignore` |
| 8 | **Low** | `settings.py` says "SQLite by default" but **raised** unless `DATABASE_URL`/`DATABASE_ENGINE` was set; also ignored the `DB_ENGINE` the README documents; error message named a different variable. | ✅ fixed |
| 9 | **Low** | No `DEFAULT_AUTO_FIELD`, but migrations create `BigAutoField` → `makemigrations` always wants a no-op `0003`. | ✅ fixed |
| 10 | **Low** | Missing security hardening: `SECURE_HSTS_SECONDS`, `SECURE_SSL_REDIRECT` (`check --deploy` W004/W008). CSRF/cookies are correctly set for HTTPS. | no |
| 11 | **Info** | Django admin is exposed at `/admin/` with no superuser created (`auth_user` is empty). | no |

---

## Evidence

### 1. Supabase direct endpoint is IPv6-only → must use the pooler
Resolved from a network that mirrors Vercel's IPv4-only egress:

```
db.cozyuemnunsusdulmkuw.supabase.co:5432     -> 2406:da14:311:1502:…  (v6 only)
aws-0-ap-northeast-1.pooler.supabase.com:6543 -> 35.79.125.133, 52.68.3.1, … (v4)
TCP connect db.…supabase.co:5432             -> OSError: Network is unreachable
TCP connect aws-0-…pooler.supabase.com:6543  -> connected
```
Supabase's docs list Vercel as an IPv4-only client ("Most services are IPv6 compatible… a few
prominent ones only accept IPv4: Retool, Vercel"). Use
`postgresql://postgres.<ref>:<pw>@aws-0-ap-northeast-1.pooler.supabase.com:6543/postgres`.
The settings already detect port `6543` and disable server-side cursors / `CONN_MAX_AGE` — that part
is correct.

### 2. Secret key cannot be verified
`list_env_vars` shows `DJANGO_SECRET_KEY` as `type: sensitive`; `get_env_var` returns
`"value": null, "decrypted": false`, so its value cannot be read back through the API.
`settings.py` does:

```python
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY") or os.getenv("SECRET_KEY", "django-insecure-10+ngn…")
```

i.e. an empty/misnamed variable silently ships the public fallback key. If it *is* set but shorter
than 50 chars, `manage.py check --deploy` also warns (W009). `SESSION_COOKIE_SECURE` /
`CSRF_COOKIE_SECURE` only apply when `DEBUG` is off, which the current env achieves — but a rotated
secret invalidates all sessions, so set it once and keep it.

### 3. `anon` can read the loan tables
```
anon  GRANT on public.loans_mortgage   : REFERENCES, TRIGGER, TRUNCATE  (+ default table ACL)
anon  GRANT on public.loans_repaidloan : REFERENCES, TRIGGER, TRUNCATE  (+ default table ACL)
RLS on loans_mortgage / loans_repaidloan : disabled
```
New tables created by the `postgres` role by default grant **ALL** to `anon`/`authenticated` when
they have no explicit ACL, and RLS is off, so the Supabase Data API (`/rest/v1/loans_mortgage`)
returns the ledger to anyone holding the public anon key — including customer names, weights and
loan amounts. The Django app itself doesn't need the Data API, so either revoke it or keep the
`public` schema out of the API. No SELECT appears in `role_table_grants` for `anon`, which suggests
the grants are inherited rather than table-level — worth confirming with `select * from
pg_default_acl` before you rely on it, but `curl` the `/rest/v1/` endpoint with the anon key to be
sure.

### 4. No migrations on deploy
The Vercel build log only shows `collectstatic` + bytecode compile. There is no build step, no
`vercel.json`, no cron and no `migrate` invocation, so `loans.0001/0002` were applied manually on
2026-12-09. Also note `AppConfig` (no `default_auto_field`) and no `DEFAULT_AUTO_FIELD` meant
`makemigrations` would have generated a spurious `0003` — fixed below.

### 5. Runtime version
Build log: *"No Python version specified in `.python-version`, `pyproject.toml`, or `Pipfile.lock`.
Using python version: 3.12 … The default will change in the future."* `Django==6.1.4` itself needs
≥ 3.12, so the pin isn't just cosmetic.

### 6. Diagnostic middleware was deployed to production
Commit `feb894e` ("TEMP: add debug 500 middleware to diagnose runtime error") on branch
`arena/a5a8f8f2-caratcrest` adds `CaratCrest/debug500.py`, first in `MIDDLEWARE`, which returns the
**full traceback** to the browser on any unhandled exception. That commit was deployed **to
production** (`dpl_3uwmKvwoBX2efbXz6iEfXk8qS8Ac`, PROMOTED, aliased to `caratcrest.vercel.app`) and
the branch is still live (`feb894e`). It is not merged into `main` and `main`'s `settings.py` is
clean, but any redeploy of that branch re-exposes internals. Delete the branch and redeploy `main`.

### 7–9. Repository hygiene / local setup bugs
* No `.gitignore`: `CaratCrest/db.sqlite3` and `*.pyc` files are tracked.
* `DB_ENGINE` (README) vs `DATABASE_ENGINE` (code) mismatch; default was `postgresql` even though the
  README says SQLite is the default; the error message printed `DB_ENGINE` while reading
  `DATABASE_ENGINE`.
* `DEFAULT_AUTO_FIELD` missing → phantom migration.

### 10–11. Hardening
`manage.py check --deploy` (DEBUG=False): `security.W004` (no HSTS), `security.W008` (no
`SECURE_SSL_REDIRECT`). Fine behind Vercel's edge, but cheap to add. `/admin/` is reachable and
there are zero auth users, so it is currently just a redirect to the admin login.

---

## What changed on this branch

* `CaratCrest/.python-version` → `3.12` (pins the Vercel runtime).
* `.gitignore` → ignores `__pycache__`, `.env*`, `*.sqlite3`, `staticfiles/`, editor noise.
* `CaratCrest/CaratCrest/settings.py`
  * `DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"` (matches existing migrations;
    `makemigrations --check` is now clean).
  * DB fallback now honours `DB_ENGINE` **and** `DATABASE_ENGINE`, defaults to SQLite when no DB env
    is set (as the README claims), and the error message names the right variable.
  * Comment documenting the Vercel ↔ Supabase IPv6/pooler requirement.
* `CaratCrest/README.md` → new *Deployment (Vercel + Supabase)* section: required env vars, the
  pooler requirement, "migrations are manual", why `vercel.json` is deliberately absent.

Verified locally with Django 5.2 against the same sources (Python 3.12 isn't installable in this
sandbox; the only 3.12-only surface is `MAILERS`, which is inert here):
`manage.py check` clean, `makemigrations --check` clean, `manage.py test loans` → 4/4 OK,
`collectstatic` + `DEBUG=False` page renders return 200 with hashed static URLs.

## Recommended next steps (not done — need your go-ahead)

1. **Check/repair `DATABASE_URL`** in Vercel → Supabase → Connect → *Transaction pooler* (port 6543,
   user `postgres.cozyuemnunsusdulmkuw`). Then redeploy `main` and load `/`, **not** the debug branch.
2. **Confirm `DJANGO_SECRET_KEY`** is set and ≥50 chars (`vercel env pull` locally, or paste a fresh
   `python -c "import secrets;print(secrets.token_urlsafe(64))"` value).
3. **Close the Data API path**: `revoke all on all tables in schema public from anon, authenticated;`
   (and check `pg_default_acl` / disable the Data API if unused).
4. **Add authentication** in front of the app, or at minimum put it behind Vercel Deployment
   Protection (`ssoProtection` is already `all_except_custom_domains` — the custom domain bypasses it).
5. **Pick a migration strategy**: a one-off `python manage.py migrate` from a machine that can reach
   the pooler after each schema change (simplest), or an idempotent startup-migrate guarded by an
   advisory lock. I'd start with the former and document it.
6. **Delete `arena/a5a8f8f2-caratcrest`** (debug middleware) and remove `db.sqlite3` + `*.pyc` from
   git (`git rm --cached`), since `.gitignore` is now in place.
7. Optional: `SECURE_HSTS_SECONDS`, `SECURE_SSL_REDIRECT`; create a superuser if `/admin/` is needed.
