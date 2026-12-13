# Court Booking System — Design Document

## 1. Overview and scope

This system lets a community sports club rent courts by the hour across multiple venues while preventing double-bookings. Members browse court availability, place a temporary hold on a slot, confirm the hold into a booking, optionally book weekly recurring slots, and cancel bookings subject to a 24-hour refund rule. Staff can inspect weekly court utilization.

### Fixed API contract and supporting endpoints

| Method | Path | Purpose | Caller |
| --- | --- | --- | --- |
| `POST` | `/holds` | Create a single or recurring hold | Member |
| `POST` | `/holds/{id}/confirm` | Confirm a held single or recurring group | Member |
| `POST` | `/bookings/{id}/cancel` | Cancel an occurrence or future series | Member |
| `GET` | `/courts/{id}/availability` | View hourly slots and prices for a date range | Public |
| `GET` | `/staff/utilization` | View weekly utilization per court | Staff |
| `GET` | `/health` | Service and database health check | Ops / CI |

### Technology stack

- Python 3.11, FastAPI, Pydantic v2, pydantic-settings
- SQLAlchemy 2 (typed `Mapped[]` models) and Alembic
- PostgreSQL 15 (`btree_gist` exclusion constraint)
- pytest, ruff, mypy (`strict`), Docker Compose

### Explicit out of scope

- **Payment gateways**: No integration with card processors, bank transfers, or external checkout flows. Charges and refunds are recorded only as rows in an internal ledger table.
- **Real authentication**: No OAuth, JWTs, password login, or identity provider. Callers pass `X-Member-Id` or `X-Staff-Key` headers for basic identification. **This is not real security** and is intended only to separate member and staff roles until a real auth system is integrated.
- **Venue vendors**: The client brief names only *members* and *staff*. Third-party venue vendor accounts, portals, or payouts are out of scope.
- **Notifications**: No email, SMS, or push notifications for hold creation, expiry warnings, confirmations, or cancellations.

---

## 2. Assumptions

The client brief leaves several rules unspecified and contains one direct contradiction. Rather than inventing client facts, every item below is an engineering assumption pending client sign-off.

1. **Cap vs. recurring contradiction**: The brief states both that members may hold at most 3 active future bookings and that members may make weekly recurring bookings. If each weekly occurrence counted separately toward the cap, a recurring booking of 4 or more weeks (up to our assumed 8-week max) would exceed the cap on creation. **Decision**: A recurring series shares one `group_id` (equal to the hold ID) and counts as **1** active booking toward the cap.
2. **Holds vs. cap**: The brief does not state whether unconfirmed holds count toward the 3-booking cap. **Decision**: Both live `held` reservations (`expires_at > now`) and `confirmed` reservations count toward the cap of 3 distinct `group_id`s. Otherwise a member could lock unlimited slots with unconfirmed holds.
3. **Hold expiry vs. exclusion constraint**: An unconfirmed hold must never block a slot forever, yet a PostgreSQL partial exclusion constraint `WHERE (status IN ('held', 'confirmed'))` cannot include `expires_at > now()` because `now()` is not immutable and cannot appear in an index predicate. **Decision**: Use **lazy expiry**. At the start of a `POST /holds` transaction, any overlapping `held` rows with `expires_at <= now` are updated to `status = 'expired'` (`expires_at = NULL`) before inserting the new hold. `GET /courts/{id}/availability` is read-only and simply ignores `held` rows whose `expires_at <= now`. An optional background sweeper may tidy stale rows later, but correctness never depends on it.
4. **"Active future booking" definition**: **Decision**: A `group_id` counts as an active future booking if it has at least one row with `starts_at > now` whose status is `'confirmed'`, or whose status is `'held'` with `expires_at > now`. When enforcing the cap under the member lock, expired holds for that member (`status = 'held' AND expires_at <= now`) are marked `'expired'` (or excluded) so an uncleaned expired hold never blocks the member's own cap.
5. **Refund boundary**: The brief states "full refund with at least 24 hours' notice, otherwise none." **Decision**: "At least 24 hours" is evaluated inclusively (`starts_at - now >= 24 hours`) against each occurrence's start time. For a recurring series cancelled at the series level, each occurrence is judged independently against its own `starts_at`.
6. **Additional unstated defaults**: The brief does not specify hold TTL, allowed booking durations, booking horizon, recurrence horizon, operating hours, peak windows, prices, utilization formula, payment mechanism, timezone handling, or availability visibility. All defaults are documented in Section 3 and stored in the `settings` table (plus `venues` / `price_rules`) rather than hard-coded.

---

## 3. Numbers we assumed

Every parameter below except the two explicit brief numbers (cap = 3, refund window = 24 hours) is an engineering assumption. All parameters are stored in the `settings` table (`key`, `value`, `updated_at`) and read at runtime—never hard-coded in service logic. Venue-specific timezones and hourly rate rules live in `venues` and `price_rules`, initialized from `settings` defaults.

| Parameter | Assumed value | Why | Client question | Where it is stored |
| --- | --- | --- | --- | --- |
| Hold duration | 10 minutes (assumed, pending client) | Long enough to review and confirm; short enough to keep slots moving. | How long should a member have to confirm before the slot is released? | `settings` (`key='hold_duration_minutes'`) |
| Active-booking cap | 3; counts live `held` + `confirmed` future groups; recurring series = 1 (cap from brief; counting rules assumed, pending client) | Prevents slot hoarding while keeping weekly recurring series usable. | Do unconfirmed holds count toward the 3? Does a weekly series count as 1 booking or 1 per week? | `settings` (`key='max_active_bookings'`, `'cap_counts_holds'`, `'cap_counts_series_as_one'`) |
| Refund window | 24 hours; `>= 24h` gets 100% refund (window from brief; `>=` boundary assumed, pending client) | Matches "at least 24 hours" literally. | Is "at least 24 hours" measured to the occurrence start time? Is a partial refund tier wanted later? | `settings` (`key='refund_cutoff_hours'`) |
| Booking length & alignment | 1 to 3 whole hours, starting on the hour (assumed, pending client) | Matches "rents sports courts by the hour" and blocks full-day monopolization. | Minimum and maximum booking length? Are half-hour starts needed? | `settings` (`key='min_booking_hours'`, `'max_booking_hours'`, `'slot_minutes'`) |
| Booking horizon | 30 days ahead (assumed, pending client) | Standard community club window; limits speculative far-future holds. | How far ahead can members book? | `settings` (`key='booking_horizon_days'`) |
| Recurrence horizon | Max 8 weekly occurrences (assumed, pending client) | Covers ~2 months of regular play without locking courts indefinitely. | How long may a weekly series run? | `settings` (`key='max_recurrence_weeks'`) |
| Operating hours | 06:00–22:00 local time, daily, all courts (assumed, pending client) | Typical club operating day; gives 16 bookable hours per court per day. | Do courts or venues have different opening hours, or closed days? | `settings` (`key='operating_start_hour'`, `'operating_end_hour'`) |
| Peak hours | Weekdays 17:00–21:00 and weekends 08:00–12:00 local (assumed, pending client) | Placeholder matching typical after-work weekday and weekend morning demand. | What are the real peak windows, and do they differ by venue? | `price_rules` table (defaults in `settings`: `default_peak_windows`) |
| Hourly prices | Peak 600, off-peak 400 currency units/hour; snapshotted at hold time (assumed, pending client) | Placeholder prices; snapshotting protects existing bookings from later rate edits. | Real rates? Per venue, per court, or club-wide? Who may edit them, and may changes affect existing bookings? | `price_rules.hourly_rate_cents`, `reservations.price_cents` (defaults in `settings`) |
| Recurring cancellation cutoff | Each occurrence evaluated independently against 24h rule (assumed, pending client) | Avoids blocking cancellation of later weeks when the next occurrence is `< 24h` away. | Is each occurrence judged independently, or is a series cancelled under one deadline? | `settings` (`key='recurring_cancel_scope'`) |
| Utilization metric | Confirmed booked hours / operating hours per court per week, Mon–Sun venue local time (assumed, pending client) | Reflects actual confirmed court usage over the club's local calendar week. | Is this the metric staff want? Should late-cancelled bookings count toward utilization? | `settings` (`key='utilization_week_start_day'`, `'utilization_include_late_cancels'`) |
| Refund destination | Ledger entry only, no payment gateway (assumed, pending client) | Keeps payment processing out of scope while recording financial audit state. | Refund to original payment method or club credit? Is there a gateway? | `settings` (`key='refund_mode'`) & `ledger_entries` |
| Auth & roles | `X-Member-Id` header for members; `X-Staff-Key` header for staff (assumed, pending client) | Enables role separation in tests and scaffold without building an identity provider. | What identity system exists? May staff book or cancel on behalf of members? | `settings` (`key='auth_mode'`), env `STAFF_KEY` |
| Timezones | One IANA timezone per venue (assumed, pending client) | Supports venues in different timezones and keeps local wall-clock times accurate across DST. | Do all venues share one timezone, or can venues be in different timezones? | `venues.timezone` (default in `settings`: `default_timezone`) |
| Availability visibility | Public, no auth required (assumed, pending client) | Lets prospective and signed-in members browse open courts easily. | Should availability be public or restricted to authenticated members? | `settings` (`key='public_availability'`) |

---

## 4. Open questions for the client

Each question includes the default assumed today so development is not blocked while awaiting confirmation.

1. **Hold duration**: How long should a member have to confirm a hold before the slot is released? *(Default assumed: 10 minutes.)*
2. **Active-booking cap semantics**: Do unconfirmed holds count toward the 3-booking cap, and does a weekly recurring series count as 1 booking or 1 per occurrence? *(Default assumed: live holds count; a recurring series counts as 1.)*
3. **Refund cutoff details**: Is "at least 24 hours" measured to the start time of that occurrence (`>= 24h`), and will partial refund tiers be needed later? *(Default assumed: `>= 24h` to occurrence start time gets 100%, `< 24h` gets 0%.)*
4. **Booking length & slot granularity**: What are the minimum and maximum booking lengths, and are half-hour start times needed? *(Default assumed: 1 to 3 whole hours, starting on the hour.)*
5. **Booking horizon**: How many days in advance may members book? *(Default assumed: 30 days.)*
6. **Recurrence limit**: How many weekly occurrences may a recurring series contain? *(Default assumed: 8 weeks.)*
7. **Operating hours**: Do courts or venues have distinct opening hours, seasonal schedules, or closed days? *(Default assumed: 06:00–22:00 local time every day for all courts.)*
8. **Peak hour schedule**: What are the actual peak hour windows, and do they vary by venue? *(Default assumed: weekdays 17:00–21:00 and weekends 08:00–12:00 local time.)*
9. **Pricing & rate edits**: What are the real peak/off-peak rates, are they club-wide, per venue, or per court, and who may change them? *(Default assumed: per-venue rules with placeholder 600/400 units/hour; prices are snapshotted at hold time and never retroactively changed.)*
10. **Recurring cancellation deadline**: When cancelling a series, is each future occurrence judged independently against the 24h cutoff, or does one deadline govern the whole series? *(Default assumed: each occurrence judged independently.)*
11. **Utilization formula**: Is `confirmed hours / operating hours` (Mon–Sun in venue local time) the desired formula, and should late-cancelled bookings count as used? *(Default assumed: confirmed hours only, Mon–Sun venue local time, late-cancelled excluded.)*
12. **Refund destination**: Should refunds go back to an original payment method or to club credit? *(Default assumed: ledger entry only.)*
13. **Identity & staff delegation**: What identity system does the club use, and may staff create or cancel bookings on a member's behalf? *(Default assumed: `X-Member-Id` and `X-Staff-Key` headers; no delegation.)*
14. **Venue timezones**: Do all venues share a single timezone or can each venue have its own? *(Default assumed: one IANA timezone column per venue.)*
15. **Availability access**: Should availability browsing be public or restricted to logged-in members? *(Default assumed: public.)*
16. **Payment gateway**: Does a payment gateway exist (or is one planned), or are payments settled offline / via club credit? *(Default assumed: no gateway; ledger entries only.)*
17. **Notifications**: Does the club require email, SMS, or push notifications for confirmations, hold expiries, or cancellations? *(Default assumed: no notifications in scope.)*
18. **Venue vendors**: Do third-party "venue vendors" exist as actors in the system with their own logins or reports? *(Default assumed: out of scope; only members and staff exist.)*

---

## 5. Data model

All booking timestamps (`starts_at`, `ends_at`, `expires_at`, `created_at`, `confirmed_at`, `cancelled_at`) are stored in UTC (`TIMESTAMPTZ`).

### Tables

- **`venues`**: `id` (UUID PK), `name` (str), `timezone` (str, IANA name e.g. `America/New_York`), `created_at` (TIMESTAMPTZ).
- **`courts`**: `id` (UUID PK), `venue_id` (UUID FK -> `venues.id`), `name` (str), `is_active` (bool), `created_at` (TIMESTAMPTZ).
- **`members`**: `id` (UUID PK), `name` (str), `email` (str, unique), `created_at` (TIMESTAMPTZ). Also serves as the row-lock anchor (`SELECT ... FOR UPDATE`) for per-member cap checks.
- **`reservations`**: Single table storing one row per court occurrence across all lifecycle states:
  - `id` (UUID PK)
  - `group_id` (UUID, indexed; ties a single booking or recurring series together and equals the hold ID returned by `POST /holds`)
  - `court_id` (UUID FK -> `courts.id`, indexed)
  - `member_id` (UUID FK -> `members.id`, indexed)
  - `starts_at` (TIMESTAMPTZ, UTC)
  - `ends_at` (TIMESTAMPTZ, UTC)
  - `status` (enum/text: `'held'`, `'confirmed'`, `'cancelled'`, `'expired'`)
  - `expires_at` (TIMESTAMPTZ, nullable — set only while `status = 'held'`, cleared to `NULL` on transition)
  - `price_cents` (integer, snapshotted at hold creation time)
  - `created_at` (TIMESTAMPTZ)
  - `confirmed_at` (TIMESTAMPTZ, nullable)
  - `cancelled_at` (TIMESTAMPTZ, nullable)
- **`ledger_entries`**: Financial audit rows written in the same transaction as confirm or cancel:
  - `id` (UUID PK), `reservation_id` (UUID FK -> `reservations.id`), `member_id` (UUID FK -> `members.id`), `entry_type` (`'charge'` | `'refund'`), `amount_cents` (integer >= 0), `created_at` (TIMESTAMPTZ).
- **`price_rules`**: Per-venue hourly pricing windows:
  - `id` (UUID PK), `venue_id` (UUID FK -> `venues.id`), `weekday` (smallint 0=Mon..6=Sun), `start_hour_local` (smallint 0..23), `end_hour_local` (smallint 1..24), `is_peak` (bool), `hourly_rate_cents` (integer), `created_at` (TIMESTAMPTZ).
- **`settings`**: Runtime configuration key-value store:
  - `key` (text PK), `value` (text), `updated_at` (TIMESTAMPTZ).

### Exclusion constraint SQL (planned migration)

PostgreSQL enforces non-overlapping active bookings via a partial GiST exclusion constraint:

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;

ALTER TABLE reservations
  ADD CONSTRAINT no_overlapping_active_reservations
  EXCLUDE USING gist (
    court_id WITH =,
    tstzrange(starts_at, ends_at, '[)') WITH &&
  )
  WHERE (status IN ('held', 'confirmed'));
```

Using half-open bounds `'[)'` ensures adjacent bookings such as `10:00–11:00` and `11:00–12:00` share only an excluded endpoint and do not conflict.

---

## 6. How each guarantee is enforced

### G1. Never double-booked under concurrent requests

- **Mechanism**: The PostgreSQL exclusion constraint `no_overlapping_active_reservations` compares `(court_id, tstzrange(starts_at, ends_at, '[)'))` across all rows where `status IN ('held', 'confirmed')`. Before inserting a new hold, the transaction first runs lazy expiry on overlapping `held` rows (`expires_at <= now`), then executes `INSERT INTO reservations ...`.
- **Failure prevented**: Under 50 simultaneous `POST /holds` requests for the same court and time, PostgreSQL acquires index-level locks in the GiST index during `INSERT`. Exactly one transaction commits; the other 49 fail with PostgreSQL SQLSTATE `23P01` (`ExclusionViolation`), which the application maps to HTTP `409 Conflict` (`SLOT_TAKEN`). There is no `SELECT`-then-`INSERT` race window.

### G2. Retried or concurrent confirm never creates two bookings

- **Mechanism**: Confirm runs in a transaction that locks all rows for `group_id = :id` with `SELECT ... FROM reservations WHERE group_id = :id ORDER BY starts_at FOR UPDATE` and evaluates state against the injected `Clock` (`now`).
  - If already `confirmed`, it returns `200 OK` with the existing booking IDs without modifying rows or inserting a second ledger entry.
  - If `cancelled`, it returns `409 INVALID_STATE`.
  - If `expired` or `(held AND expires_at <= now)`, it marks any stale `held` rows `expired` and returns `410 HOLD_EXPIRED`.
  - If `held` and `expires_at > now`, it transitions all rows in the group to `confirmed`, sets `confirmed_at = now`, clears `expires_at = NULL`, and writes the charge `ledger_entries` in the same transaction.
- **Failure prevented**: If a client times out waiting for the response and retries `POST /holds/{id}/confirm`, or fires two concurrent confirms, the row lock serializes them. The first request commits the `held -> confirmed` transition and ledger entry; the second observes `status = 'confirmed'` and returns the exact same booking with HTTP `200 OK`, producing zero duplicate bookings and zero duplicate charges. In addition, re-POSTing an identical live hold (`POST /holds` with the same member, court, times, and recurrence) returns the existing live hold instead of failing or creating duplicates.

### G3. Failed multi-step operations leave no partial state

- **Mechanism**: Every write endpoint executes inside a single database transaction.
  - **Recurring holds**: All occurrences are inserted inside one outer transaction in ascending `starts_at` order (consistent lock acquisition order prevents deadlocks). Using per-row savepoints (`BEGIN/ROLLBACK TO SAVEPOINT`), the service can collect every conflicting date if one or more occurrences trigger `23P01`; if any conflict occurs, the entire outer transaction rolls back and returns `409 SLOT_TAKEN` with the conflicting dates.
  - **Confirm & Cancel**: Updating `reservations.status` and inserting `ledger_entries` share one transaction.
- **Failure prevented**: A conflict on week 5 of an 8-week series never leaves weeks 1–4 persisted in `reservations`. A database error while writing a charge or refund ledger entry rolls back the reservation status transition so reservations and ledger entries can never drift out of sync.

---

## 7. Request flows

### Hold (`POST /holds`)

1. Validate `X-Member-Id` header and request payload (`court_id`, `starts_at`, `duration_hours`, `recurrence_weeks`).
2. Read `now = clock.now()`, load policy limits from `settings`, and verify court exists and is active (`404 NOT_FOUND` if missing/inactive).
3. Validate alignment, duration (`min_booking_hours..max_booking_hours`), booking horizon (`<= booking_horizon_days`), operating hours (`06:00–22:00` in venue timezone), and recurrence limit (`1..max_recurrence_weeks`), returning `422 VALIDATION` on violations.
4. Open a transaction and lock the `members` row (`SELECT ... FROM members WHERE id = :member_id FOR UPDATE`).
5. Check for an existing live `held` group matching the exact `(member_id, court_id, starts_at, ends_at, recurrence_weeks)` with `expires_at > now`; if found, return it immediately (idempotent hold re-POST).
6. Mark any expired holds owned by this member as `expired`, then count distinct `group_id`s for this member with `status IN ('held', 'confirmed')` and `starts_at > now`. If count `>= max_active_bookings`, roll back and return `409 CAP_EXCEEDED`.
7. Mark any overlapping `held` rows on the target court(s) with `expires_at <= now` as `expired` (`expires_at = NULL`).
8. Compute hourly snapshotted `price_cents` per occurrence from `price_rules` (summing each hour).
9. Insert `reservations` rows in ascending `starts_at` order with shared `group_id`, `status = 'held'`, and `expires_at = now + hold_duration_minutes`. On any `23P01` exclusion violation, roll back and return `409 SLOT_TAKEN`.
10. Commit and return `201 Created` with `hold_id` (`group_id`), `expires_at`, total price, and occurrence list.

### Confirm (`POST /holds/{id}/confirm`)

1. Validate `X-Member-Id` and path UUID `id`. Read `now = clock.now()`.
2. Open a transaction and lock all rows matching `group_id = :id` ordered by `starts_at` (`FOR UPDATE`).
3. If none exist, return `404 NOT_FOUND`; if `member_id` does not match caller, return `403 FORBIDDEN`.
4. If all rows are already `confirmed`, return `200 OK` with the existing booking details (idempotent retry).
5. If any row is `cancelled`, return `409 INVALID_STATE`.
6. If any row is `expired` or `expires_at <= now`, update still-`held` rows in the group to `expired` (`expires_at = NULL`), commit, and return `410 HOLD_EXPIRED`.
7. Update all rows in the group to `status = 'confirmed'`, `confirmed_at = now`, `expires_at = NULL`, and insert corresponding `'charge'` rows into `ledger_entries`.
8. Commit and return `200 OK`.

### Cancel (`POST /bookings/{id}/cancel`)

1. Validate `X-Member-Id`, path UUID `id`, and query param `scope` (`occurrence` default, or `series`). Read `now = clock.now()`.
2. Open a transaction and look up occurrence `id` (`404 NOT_FOUND` if missing; `403 FORBIDDEN` if not owned by caller).
3. Identify target rows: `[id]` when `scope = occurrence`, or all future occurrences (`starts_at > now` or matching uncancelled group rows) in `group_id` ordered by `starts_at` when `scope = series`; lock them `FOR UPDATE`.
4. If target rows are already `cancelled`, return `200 OK` with the recorded cancellation and refund totals (idempotent retry).
5. Reject `expired` rows with `409 INVALID_STATE`. (Cancelling an active `held` row transitions it to `cancelled` with `0` refund and clears `expires_at`.)
6. For each `confirmed` target row, calculate refund: `price_cents` if `starts_at - now >= refund_cutoff_hours`, else `0`.
7. Update target rows to `status = 'cancelled'`, `cancelled_at = now`, `expires_at = NULL`, and insert `'refund'` rows into `ledger_entries` for refunded amounts within the same transaction.
8. Commit and return `200 OK`.

### Recurring (`POST /holds` with `recurrence_weeks > 1`)

1. Convert the requested start timestamp into the venue's IANA timezone (`zoneinfo.ZoneInfo`).
2. Step week-by-week (`+ 7 days` in local date/time for `week = 0..N-1`) so DST spring-forward/fall-back transitions preserve the same local wall-clock hour (e.g., 18:00 every Tuesday).
3. Convert each occurrence's local `[start, end)` to UTC `TIMESTAMPTZ`, verify each stays within operating hours and booking horizon, and compute each occurrence's `price_cents` independently (handling weekday/weekend or DST boundary shifts).
4. Execute steps 4–10 of the Hold flow in a single transaction, checking and inserting occurrences in ascending `starts_at` order. If any week conflicts, roll back the entire series and return `409 SLOT_TAKEN` listing the conflicting dates.

### Availability (`GET /courts/{id}/availability?from=&to=`)

1. Validate court `id` and `from`/`to` range (`422 VALIDATION` if `to < from` or invalid range).
2. Read `now = clock.now()`, load the court and its venue timezone (`404 NOT_FOUND` if missing/inactive), operating hours from `settings`, and `price_rules` for the venue.
3. Run a single read-only query for reservations on `court_id` overlapping `[from, to]` where `status = 'confirmed' OR (status = 'held' AND expires_at > now)`.
4. Generate hourly slots across operating hours in venue local time, convert each slot to UTC, mark `available = False` if it overlaps any blocking reservation (or is in the past `<= now`), and attach `price_cents` and `is_peak`.
5. Return the slot list without mutating database state.

---

## 8. Alternatives rejected

- **`SELECT`-then-`INSERT` in application code**: Leaves a race window between checking availability and inserting. Concurrent requests both read "free" and double-book the court.
- **In-process or Redis locks**: In-process locks (`asyncio.Lock` / `threading.Lock`) fail across multiple API workers or containers. Redis locks add an extra stateful infrastructure dependency and can disagree with PostgreSQL if a lock TTL expires while a slow DB transaction is still committing.
- **`SERIALIZABLE` isolation**: Prevents double-booking conceptually, but triggers frequent serialization errors (`40001`) even across non-overlapping transactions and forces retry loops throughout every write path.
- **Pre-generated slot rows with a unique key**: Creates millions of future rows as the horizon grows, makes variable-length (1–3 hour) or half-hour bookings awkward, and complicates operating-hour updates.
- **Background-job-only hold expiry**: Leaves expired holds blocking courts until the sweeper's next poll interval; if the background worker crashes or stalls, slots stay blocked indefinitely, violating the guarantee that holds never block forever.
- **Separate `holds` and `bookings` tables**: Duplicates overlap constraints across two tables, cannot enforce mutual exclusion between a hold in table A and a confirmed booking in table B using a single DB exclusion constraint, and requires moving rows between tables on confirm.

---

## 9. Testing strategy

All integration and concurrency tests run against **real PostgreSQL 15** (never SQLite, which lacks `tstzrange`, `btree_gist`, exclusion constraints, and row-level `SELECT ... FOR UPDATE`).

- **G1 — 50-way concurrent hold race**: Spawn 50 concurrent workers calling `POST /holds` for the identical court and hour; assert exactly 1 succeeds (`201`), 49 receive `409 SLOT_TAKEN`, and only 1 active row exists in `reservations`.
- **G2 — Retried and concurrent confirm**: Issue sequential retries and concurrent `POST /holds/{id}/confirm` calls on the same hold; assert all return `200` with identical booking IDs and exactly 1 charge row exists in `ledger_entries`. Also test confirming an expired hold (`410 HOLD_EXPIRED`) and a cancelled hold (`409 INVALID_STATE`).
- **G3 — Failure injection atomicity**: Inject a failure mid-series (after inserting occurrence `k` of a recurring hold, or during `ledger_entries` insert in confirm/cancel); assert the transaction rolls back cleanly with zero partial rows committed.
- **Fake `Clock` hold expiry**: Inject a controllable `Clock`, advance time past `hold_duration_minutes`, and verify `GET /courts/{id}/availability` shows the slot free immediately, a new `POST /holds` lazily expires the stale hold and succeeds, and confirming the expired hold returns `410 HOLD_EXPIRED`.
- **Active-booking cap race**: Seed a member with 2 active bookings and fire two concurrent `POST /holds` requests for different courts; assert the `members` row lock serializes them so one succeeds (reaching 3) and the other fails with `409 CAP_EXCEEDED`.
- **Policy & DST checks**: Verify exact 24h refund cutoff (`== 24h` refunds, `23h59m59s` gives `0`), cross-peak-boundary hourly pricing sums, and DST week-boundary recurring local times.

---

## 10. Risks and what we would change if requirements shift

### Key operational risk: multi-instance clock skew

Because services evaluate `now` via an injected application `Clock` (`datetime.now(UTC)`) rather than database `now()`, clock skew between multiple API containers could cause minor disagreement around the exact second a hold expires or crosses the 24-hour refund cutoff. This limitation will be tracked in `LIMITATIONS.md`; if multi-host skew becomes significant, we can synchronize hosts with NTP or switch the `Clock` implementation to query PostgreSQL `clock_timestamp()` once per request.

### Changes absorbed without code rewrites (`settings` & `price_rules`)

Expected mid-month client adjustments map directly to database rows rather than hard-coded constants:

- **Hold TTL changes** -> update `settings['hold_duration_minutes']`.
- **Cap policy changes** -> update `settings['max_active_bookings']`, `'cap_counts_holds'`, `'cap_counts_series_as_one'`.
- **Refund deadline changes** -> update `settings['refund_cutoff_hours']`, `'recurring_cancel_scope'`.
- **Duration / horizon / recurrence limits** -> update `settings['min_booking_hours']`, `'max_booking_hours'`, `'booking_horizon_days'`, `'max_recurrence_weeks'`.
- **Operating hours** -> update `settings['operating_start_hour']`, `'operating_end_hour'`.
- **Peak hours & rates** -> update `price_rules` rows; existing reservations keep their snapshotted `price_cents`.

### Changes requiring targeted extensions

- **Half-hour booking slots**: `tstzrange` already supports arbitrary timestamps; update `settings['slot_minutes'] = '30'` and adjust availability/pricing iteration to 30-minute increments.
- **Per-court schedules or holiday closures**: Add a `court_closures` / `operating_schedules` table queried alongside `reservations` in availability and hold validation.
- **Real payment gateway or partial refunds**: Add a `payment_intents` table and async webhook reconciliation while keeping `ledger_entries` as the immutable financial log.
- **Real authentication**: Replace header extraction in `app/deps.py` with JWT/OAuth token verification without altering service or database layers.
