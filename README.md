# KeyDrop

**KeyDrop** is a secure, time-bound and view-limited secret-sharing backend built with **FastAPI**, **PostgreSQL**, and **Python TCP sockets**. It enables secret owners to encrypt sensitive credentials at rest, share them with specific registered users under strict expiration and view-count policies, revoke access immediately, and audit every access attempt with client IP tracking.

---

## Core Features

* **Authenticated Encryption at Rest:** Secret values are encrypted using **Fernet (AES-128-CBC + HMAC-SHA256)** before database storage and are decrypted only for the secret owner or during a valid recipient reveal. Lists, admin endpoints, and logs never expose plaintext values.
* **Time-Bound & View-Limited Sharing Grants:** Owners share secrets with registered users by specifying a UTC expiration timestamp (`expires_at`) and a strict view cap (`max_views >= 1`).
* **Concurrency-Safe Atomic View Counting:** Reveal requests execute a single conditional SQL `UPDATE` (`views_used < max_views`), preventing race conditions when simultaneous requests hit the final remaining view.
* **Instant Revocation & Soft Deletion:** Owners can revoke individual grants at any time or soft-delete a secret—immediately purging its encrypted ciphertext (`NULL`), revoking all active grants, and preserving historical audit logs.
* **Comprehensive IP Audit Trail:** Every reveal attempt (allowed or denied, along with denial reasons such as `NOT_RECIPIENT`, `REVOKED`, `EXPIRED`, or `VIEW_LIMIT`) is recorded with the requester's client IP and UTC timestamp.
* **Role-Based Access Control & Hardened Auth:** Uses `bcrypt` password hashing, HS256 JWTs stored in `HttpOnly` `SameSite=Strict` cookies, and role enforcement (`user` and `admin`).
* **Raw TCP Socket Diagnostics:** Includes custom standard-library client/server TCP socket utilities to demonstrate loopback (`127.0.0.1`) vs. all-interface (`0.0.0.0`) binding and `LOCAL` vs. `REMOTE` client detection across machines.

---

## Tech Stack

* **Backend Framework:** Python 3.12, FastAPI, Uvicorn, Pydantic v2
* **Database & ORM:** PostgreSQL 16, SQLAlchemy 2.0, `psycopg2`
* **Security & Cryptography:** `cryptography` (Fernet), `PyJWT` (HS256), `bcrypt`
* **Networking:** Python `socket` (standard library TCP/IPv4)

---

## Project Structure

```text
KeyDrop/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point, lifespan & routers
│   │   ├── config.py            # Environment configuration loader
│   │   ├── db.py                # SQLAlchemy engine, session & Base
│   │   ├── deps.py              # Auth & role dependencies (get_current_user, require_admin)
│   │   ├── security.py          # Bcrypt hashing & HS256 JWT helpers
│   │   ├── responses.py         # Standardized JSON response envelopes
│   │   ├── models/
│   │   │   ├── user.py          # User table model
│   │   │   └── sharing.py       # Secret, Grant & AccessAttempt models
│   │   ├── schemas/
│   │   │   ├── auth.py          # Auth request/response schemas
│   │   │   └── sharing.py       # Vault, grant & audit schemas
│   │   └── routers/
│   │       ├── auth.py          # Registration, login, logout, password management
│   │       ├── system.py        # Health check & client/server IP inspection
│   │       ├── admin.py         # Admin user management
│   │       ├── vault.py         # Encrypted secret CRUD & soft deletion
│   │       ├── grants.py        # Grant creation, revocation & atomic reveal
│   │       └── history.py       # Owner & admin access attempt logs
│   ├── scripts/
│   │   └── create_admin.py      # Interactive CLI script to provision admin accounts
│   ├── requirements.txt
│   └── .env.example
├── sockets/
│   ├── server.py                # TCP port 9000 listener (LOCAL/REMOTE classification)
│   └── client.py                # TCP client for interface binding verification
├── evidence/                    # Network captures, curl verification & test logs
└── README.md
