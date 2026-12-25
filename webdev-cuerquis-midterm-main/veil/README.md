# Veil: a privacy-first social network prototype

A social media app: HTML, CSS and vanilla JavaScript frontend with a FastAPI backend.

## Final project requirements
| Instruction | Where it is done |
|---|---|
| Continue the midterm frontend social media app | Same pages and design, now connected to an API |
| Use FastAPI | `backend/main.py` |
| Authentication | Register and log in, scrypt password hashes, JWT that expires in 1 hour |
| Authorization | Owner-only post deletion, `user` and `admin` roles |
| Documentation | This README, plus Swagger at `/docs` and ReDoc at `/redoc` |

## Run it
```
pip install -r requirements.txt
uvicorn backend.main:app --reload
```
Open http://localhost:8000 (opening `index.html` directly will not work).

To stay logged in across server restarts, set `VEIL_SECRET` to a long random string.
To make a registered user an admin: `python -m backend.main USERNAME`

## Authentication flow
1. `POST /api/register` or `POST /api/login` returns a JWT.
2. The browser keeps it in `sessionStorage` and sends `Authorization: Bearer <token>`.
3. The server checks the signature and expiry on every protected request.

## Endpoints and permissions
| Method and path | Purpose | Who |
|---|---|---|
| POST `/api/register`, `/api/login` | Get a token | Anyone |
| GET, PUT, DELETE `/api/me` | View, edit, erase own account | Logged in |
| GET `/api/me/export` | Download own data | Logged in |
| GET, POST `/api/posts` | Read feed, create post | Logged in |
| POST `/api/posts/{id}/like` | Like or unlike | Logged in |
| DELETE `/api/posts/{id}` | Delete a post | Author or admin |
| GET `/api/admin/users` | List users | Admin |

Errors: 401 not logged in, 403 not allowed, 404 not found, 409 username taken, 422 invalid input.

## Structure
`index.html` and `pages/` (screens), `src/` (CSS and JS), `assets/` (logo), `backend/` (API), `veil.db` (SQLite, created on first run), `build_pages.py` (regenerates the HTML).

## Limitations
No end-to-end encryption, rate limiting or server-side token revocation (logout discards the token in the browser). Use HTTPS if deployed. Accounts from the midterm version stay in the old browser storage and are not migrated.
