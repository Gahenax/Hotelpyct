# CONTRACT: ChechyLegis (GAHENAX-GOLD-1.1)

## Public API Routes
| Method | Path | Description | Access |
|--------|------|-------------|--------|
| GET | /health | System health check | Public |
| GET | /api/v1/hotel/rooms | List all active rooms | Public |
| GET | /api/v1/hotel/rooms/{slug} | Room details & door state | Auth |
| POST | /api/v1/reception/checkin | User login & session creation | Public |
| GET | /api/v1/reception/me | Current user profile | Auth |
| GET | /api/v1/reception/keys/mine | User's active room keys | Auth |
| POST | /api/v1/hotel/rooms/{slug}/enter | Request entry to a room | Auth + Key |
| POST | /api/v1/frontdesk/keys/issue | Issue a new room key | Admin |

## Database Schema (Summary)
**Table: hotel_rooms**
- slug (Unique, Index)
- name, floor, type, tagline
- description_short, description_long
- tags (JSON), requirements (JSON), services (JSON)
- access_policy (JSON)
- existing_url

**Table: hotel_guests**
- email (Unique, Index)
- name, role, password_hash

**Table: hotel_room_keys**
- guest_id, room_id, plan, status, expires_at

**Table: hotel_entry_logs**
- guest_id, room_id, action, allow, reason, ip, ts

## Project Layout
- `/app`: Backend (FastAPI)
- `/static`: Frontend assets
- `/hotel_lobby`: Unified Lobby UI (served at /)
- `gahenax_hub.html`: Entry point (served at /lobby)

## Audit Format
All critical actions (entry attempts, key issuance) must be logged in `hotel_entry_logs` with a Boolean `allow` flag and a deterministic `reason`.
