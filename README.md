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
```

---

## Database Schema

| Table | Key Columns | Purpose |
| :--- | :--- | :--- |
| **`users`** | `id`, `name`, `email`, `password_hash`, `role`, `is_active`, `created_at` | Stores registered accounts (`user` or `admin`) and active status. |
| **`secrets`** | `id`, `owner_id`, `title`, `secret_encrypted`, `created_at`, `deleted_at` | Stores Fernet ciphertext; `secret_encrypted` is wiped on deletion. |
| **`grants`** | `id`, `secret_id`, `recipient_id`, `expires_at`, `max_views`, `views_used`, `revoked_at`, `created_at` | Defines per-recipient access policies and tracks consumed views. |
| **`access_attempts`** | `id`, `grant_id`, `user_id`, `client_ip`, `allowed`, `reason`, `attempted_at` | Immutable audit log of every reveal attempt and outcome. |

---

## API Endpoints (`/api/v1`)

### Authentication & System
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/auth/register` | Public | Register a new `user` account |
| `POST` | `/auth/login` | Public | Authenticate and set `HttpOnly` JWT cookie |
| `POST` | `/auth/logout` | Authenticated | Clear session cookie |
| `GET` | `/auth/me` | Authenticated | Get current user profile and role |
| `PATCH` | `/auth/password` | Authenticated | Verify old password and update to new password |
| `GET` | `/health` | Public | Check server IP and live PostgreSQL connectivity |
| `GET` | `/whoami` | Public | Inspect `client_ip`, `server_ip`, and `local`/`remote` status |

### Secrets Vault, Grants & Audit History
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/secrets` | Authenticated | Encrypt and store a new secret |
| `GET` | `/secrets` | Authenticated | List owned active secrets (metadata only, no values) |
| `GET` | `/secrets/{id}` | Owner | Decrypt and retrieve a single owned secret |
| `PATCH` | `/secrets/{id}` | Owner | Update secret title or re-encrypt new secret value |
| `DELETE` | `/secrets/{id}` | Owner | Soft-delete secret, purge ciphertext, and revoke grants |
| `POST` | `/secrets/{id}/grants` | Owner | Share secret with a recipient (`expires_at`, `max_views`) |
| `GET` | `/grants/received` | Authenticated | List grants shared with the current user (no values) |
| `PATCH` | `/grants/{id}` | Owner | Revoke an active grant (`{"revoked": true}`) |
| `POST` | `/grants/{id}/reveal` | Recipient | Atomically consume 1 view, log IP, and return decrypted secret |
| `GET` | `/secrets/{id}/attempts` | Owner | View full access attempt history (persists after deletion) |
| `GET` | `/admin/attempts` | Admin | View system-wide access attempt logs (no secret values) |
| `GET` | `/admin/users` | Admin | List all registered users |
| `PATCH` | `/admin/users/{id}` | Admin | Enable or disable a user account |

---

## Getting Started

### 1. Prerequisites
* **Python 3.12+**
* **PostgreSQL 16+**

### 2. Database Setup
Log into PostgreSQL (`psql`) as a superuser and create the application role and database:
```sql
CREATE USER keydrop WITH PASSWORD 'your-db-password';
CREATE DATABASE keydrop OWNER keydrop;
```

### 3. Backend Installation & Environment
```bash
git clone https://github.com/anonymous12145/KeyDrop
cd KeyDrop

# Create and activate a Python 3.12 virtual environment
python3.12 -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate

# Install dependencies
cd backend
pip install -r requirements.txt
```

Create `backend/.env` (based on `.env.example`) with generated cryptographic keys:
```bash
cat << EOF > .env
DATABASE_URL=postgresql+psycopg2://keydrop:your-db-password@127.0.0.1:5432/keydrop
JWT_SECRET=$(python -c "import secrets; print(secrets.token_hex(32))")
JWT_EXPIRE_MINUTES=20
FERNET_KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
COOKIE_SECURE=false
SERVER_IP=127.0.0.1
EOF
```

### 4. Run the API Server
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Interactive API documentation is available at `[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)`.

*(Optional)* Provision an administrator account:
```bash
python -m scripts.create_admin
```

---

## TCP Socket Verification

The `sockets/` module demonstrates interface binding behavior on port `9000`:
```bash
# Terminal 1 (Server: bind to 127.0.0.1 for local-only, or 0.0.0.0 for LAN access)
python sockets/server.py 0.0.0.0

# Terminal 2 (Client: connect to target server IP)
python sockets/client.py <SERVER_IP>
```
The server inspects the peer address on `accept()` and responds with `LOCAL` if the client connects from `127.0.0.1` or the server's own interface IP, and `REMOTE` otherwise.
