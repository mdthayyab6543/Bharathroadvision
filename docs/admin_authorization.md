# Phase 9: Administrator Portal & Role-Based Authorization Guide

## 1. Overview
Phase 9 adds an administrative management system to the AI-Based Pothole Detection and Geo-Spatial Road Maintenance Mapping System without disturbing Phase 1–8 capabilities.

The administrator system provides:
- **Secret-Key Administrator Authorization** with constant-time cryptographic validation.
- **HttpOnly JWT Session Management** with automatic expiration, CSRF mitigation, and Origin validation.
- **Unique Imagery Moderation**:
  - Image browsing and full-size inspection via authenticated file streaming.
  - Image approval and rejection (with mandatory rejection reasons).
  - Safe soft-deletion preventing unauthorized viewing while preserving historical records.
- **Road Maintenance Status Tracking**:
  - Independent status management for each pothole detection: `PENDING`, `IN_PROGRESS`, `COMPLETED`.
  - Engineering maintenance notes and update timestamps.
- **Audit Logging**:
  - Real-time logging of logins, logouts, image approvals, rejections, soft deletions, and repair updates into `admin_activity_logs`.
- **Public Uploads Protection**:
  - Direct unauthenticated access to `/uploads` is disabled by default.
  - Public image inspection in Dashboard, Records, and Map views uses `/api/detections/{id}/image` with soft-delete checks and traversal containment.

---

## 2. Environment Configuration & Secrets Management

Administrative secrets are configured in `.env` at the project root (never committed to version control).

### Generating Fresh Secrets
Generate cryptographically strong secrets locally in PowerShell:
```powershell
# Set random 32-byte URL-safe secrets
$adminSecret = [System.Convert]::ToBase64String([System.Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
$sessionSecret = [System.Convert]::ToBase64String([System.Security.Cryptography.RandomNumberGenerator]::GetBytes(32))

# Write to .env
Set-Content -Path ".env" -Value @"
ADMIN_SECRET_KEY=$adminSecret
ADMIN_SESSION_SECRET=$sessionSecret
ADMIN_SESSION_EXPIRE_MINUTES=60
ENVIRONMENT=development
ALLOW_PUBLIC_UPLOADS=false
"@
```

### Configuration Variables
| Variable | Description | Default |
|---|---|---|
| `ADMIN_SECRET_KEY` | Master secret key required to log in to `/admin/login` | *Required* |
| `ADMIN_SESSION_SECRET` | Secret key used to sign session JWTs | *Required* |
| `ADMIN_SESSION_EXPIRE_MINUTES` | Session validity duration in minutes | `60` |
| `ENVIRONMENT` | Environment flag (`development` or `production`) | `development` |
| `ALLOW_PUBLIC_UPLOADS` | Set to `true` to mount public static `/uploads` (deprecated) | `false` |

---

## 3. Database Schema & Migration

### Schema Architecture
1. **`uploaded_images`** (Unique Image Metadata):
   - `id` INTEGER PRIMARY KEY AUTOINCREMENT
   - `image_filename` TEXT NOT NULL
   - `image_path` TEXT NOT NULL
   - `review_status` TEXT NOT NULL DEFAULT 'PENDING_REVIEW'
   - `reviewed_at` TEXT
   - `rejection_reason` TEXT
   - `deleted_at` TEXT
   - `uploaded_at` TEXT NOT NULL

2. **`pothole_records`** (Detection-Level & Maintenance):
   - `image_id` INTEGER REFERENCES `uploaded_images(id)` ON DELETE SET NULL
   - `maintenance_status` TEXT NOT NULL DEFAULT 'PENDING'
   - `maintenance_note` TEXT
   - `maintenance_updated_at` TEXT
   - Bounding boxes, confidence, visual severity, GPS coordinates, timestamps.

3. **`admin_activity_logs`** (Audit Trail):
   - `id` INTEGER PRIMARY KEY AUTOINCREMENT
   - `admin_action` TEXT NOT NULL
   - `entity_type` TEXT NOT NULL
   - `entity_id` INTEGER
   - `performed_at` TEXT NOT NULL
   - `details` TEXT

### Running Database Migration on the Live Database
To migrate the live database when authorized:
```powershell
.\.venv\Scripts\python.exe -c "from backend.migrations.migrate_admin_phase9 import apply_migration_to_db; from backend.config import DB_PATH; res = apply_migration_to_db(DB_PATH); print('Migration successful:', res)"
```

---

## 4. Starting the Application

### Backend Startup (FastAPI)
```powershell
# Open terminal 1
Set-Location "C:\Users\Mohammed_Thayyab\Desktop\craftmen"
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
FastAPI runs at `http://127.0.0.1:8000`. Swagger API docs are available at `http://127.0.0.1:8000/docs`.

### Frontend Startup (Vite + React)
```powershell
# Open terminal 2
Set-Location "C:\Users\Mohammed_Thayyab\Desktop\craftmen\frontend"
npm run dev
```
Vite application opens at `http://localhost:5173`.

---

## 5. Security & Authentication Architecture
1. **Constant-Time Verification**: Admin logins use `hmac.compare_digest` to eliminate timing attacks.
2. **HttpOnly Cookies**: Session tokens cannot be accessed by client-side JavaScript or XSS vectors. `SameSite=Lax` (and `Secure` in production) prevents CSRF.
3. **Origin Header Enforcement**: All mutating actions (`POST`, `PATCH`, `DELETE`) require a valid `Origin` or `Referer` matching `CORS_ORIGINS`.
4. **Rate Limiting**: Brute-force protection limits IP addresses to 5 failed login attempts per minute.
5. **Path Traversal Containment**: All file streaming routes resolve canonical paths and ensure they remain inside authorized parent directories.
6. **Soft Deletion**: Images marked with `deleted_at` are immediately rejected with HTTP `410 Gone`.
