# Security controls and limits

Use fictional records throughout. Report faults privately to the instructor and operator with time, request path, event ID and expected behavior. Never attach cookies, QR codes, secrets or raw databases.

## Login and session policy

Django’s Argon2id encoding stores algorithm parameters, a unique salt and a one-way verification result. A salt prevents equal passwords from yielding identical encodings. Verification repeats the costly calculation. There is no password decryption key. The measured parameters were 102400 KiB, two passes and eight lanes. New passwords have a 12-character minimum with numeric, common and similarity checks. Use a password manager.

The initial password creates a five-minute pending attempt tied to account ID, epoch and session. A QR image is generated locally. Verify the current six-digit code before binding. A new account remains vulnerable to theft of its first password until enrollment. Enroll privately immediately. Subsequent 30-second TOTP codes tolerate one step either side and must advance the last accepted step. Keep devices synchronized. Six independent 96-bit recovery strings are displayed once. Their SHA-256 digests support one-use deletion. High random entropy makes this suitable for codes. Human passwords need the slower password hasher.

In vault/accounts.py each stage tracks five failures per identity and forty per immediate peer in a fixed 600-second window. Correct password or factor clears that identity bucket. The peer window persists. Password reset has a shared five-failure ticket bucket. Throttled requests do not extend the clock. Generic feedback reduces account discovery. Shared proxies and coordinated retries can deny access temporarily. Avoid trusting arbitrary forwarding headers. Tune ATTEMPTS and COOLDOWN in vault/settings.py after measuring. This is no substitute for edge abuse controls.

Authenticated sessions use an opaque cookie and a database row, a fresh session after MFA, a 15-minute idle timeout, eight-hour absolute limit and epoch revocation. POST logout flushes the session. Strict SameSite and HttpOnly apply to both cookies. Secure is enabled on both HTTPS profiles. A host with a private Unix socket or a trusted provider must overwrite the scheme header. HSTS runs for one hour with subdomains on dedicated demo hosts. Preload is intentionally off. Django escapes templates, checks CSRF and blocks framing. The app requests no-store, same-origin referrers and a self-only script policy. A stolen live session remains useful until invalidation.

## Data inventory

|Record and field|Storage|Reason and disclosure|
|---|---|---|
|User.username, role, active, theme, epoch and login timestamps|Clear, fictional account aliases|Authentication, directory, policy and display. Avoid real names in handles. Inherited email and personal name fields stay empty|
|User.password|Salted Argon2id or unusable|Django verification only|
|Profile.personal|AES-GCM containing name, identity, phone and address|Owner and assigned officer|
|Profile.user and officer|Clear identifiers|Ownership and assignment filters|
|Application.details|AES-GCM containing amount, duration, income, employment and purpose|Owner and assigned officer. Service uses the frozen snapshot for signing|
|Application.id, customer, token, state and submitted|Clear metadata|Queue, relationships and idempotency reveal existence, time and status|
|Decision.reason|AES-GCM|Reason visible to owner and assigned officer|
|Decision.outcome, officer, decided, version, signature|Clear evidence|Masked audit register and verification. Signature hides no content by itself|
|Loan.decision and closed, Installment.loan, number and due|Clear metadata|Relationship and due checks expose timing|
|Installment.amount and Receipt.details|AES-GCM including paid amount and generated receipt reference|Authorized statements and allocation|
|Receipt.loan, officer, token, paid|Clear metadata|Uniqueness and attribution reveal payment frequency|
|Document UUID, case, time|Clear metadata|Lookup only. Name discarded. Re-encoded PNG sealed under its UUID and case|
|Notice recipient, case, category, time|Clear compact status|Deduplication and delivery. No amounts or identity numbers|
|Device.secret and pending enrollment seed|AES-GCM|Authenticator verification only. Device step counter is clear|
|Recovery, Ticket, Attempt|SHA-256 lookup digests and clear timing/counters|Single-use checks and limiting. Low-entropy account aliases are guessable|
|Django sessions|Signed server-side session data, including IDs and times|Protect DB like a secret. Signed data is readable. Encrypted seed remains sealed|
|Events, linked references, policies, changes|Clear identifiers, event labels, UTC, outcomes and chain values|Restricted accountability. No user-entered reasons, credentials or tokens|
|KeyVersion|Version and public fingerprint|Inventory. Actual secrets live outside SQLite|
|Data archive and key kit|Separately passphrase-protected AES-GCM envelopes|Database snapshot excludes sessions and tickets. The data copy includes referenced documents and local checkpoint if present. Separate kit covers private key files|

## Keys and signatures

Provision only once into an empty external home. Unix uses 0700 directories and 0600 key material. Apply Windows ACLs as described in the Windows guide. A 32-byte random AES key is stored wrapped using RSA-3072 OAEP with SHA-256 and MGF1-SHA-256. The public key wraps, the private key unwraps. Only the small key requires RSA. Symmetric encryption uses the same secret to seal and open large payloads. Each envelope contains a version, then Base64 of fresh random 12-byte nonce, ciphertext and 16-byte authentication tag. The version and purpose-specific record context are authenticated as associated data. Never reuse a nonce with a key. Random collision risk is negligible at this teaching scale. A changed tag or swapped field blocks use.

A distinct RSA-3072 pair signs canonical UTF-8 JSON with PSS, SHA-256, MGF1-SHA-256 and 32 bytes of salt. The private key signs. The public key verifies. See `signed_data` and `validate` in vault/lending.py for schema, customer, application, terms, SVC currency, fee, officer, outcome, reason, UTC timestamp and key ID. Both final outcomes are signed. Lists flag failed validation, case and payment operations fail closed and unrelated cases remain usable. This is a service attestation. Authenticated events support officer attribution. The shared service key cannot prove a human personally signed.

Use `python manage.py crypto_demo` for a harmless illustration. A raw SHA-256 digest alone could be replaced alongside a record. PSS requires the signing key. TLS uses certificate verification and encrypted authenticated sessions to cover transport to the edge. It cannot protect an unlocked browser.

## Audit and operational limits

Event MAC input includes domain, ordered ID, previous MAC, UTC, actor or anonymous marker, action, outcome and sorted linked record IDs. Fixed action names and restricted reference characters avoid untrusted log text. Access filters run before decryption. Views record returned IDs and authorized exports. SQLite serializes appends with IMMEDIATE transactions. A failed required write rolls back the business action. Denials are recorded after rollback when logging remains available. A complete storage outage may leave no application evidence. Monitor availability separately.

HMAC-SHA-256 uses a separate private key. Checkpoints help detect tail deletion only through the latest independently retained sequence. A compromised host can read unencrypted key files, cached plaintext and secrets, fabricate future records or suppress logging. Protect the operator, encrypt disks, restrict the runtime account and keep checkpoints elsewhere. Row authentication cannot detect every historical deletion or whole-system rollback. Restore verification and reconciliation remain necessary.

PNG validation decodes and re-encodes pixels, strips metadata and bounds size. It cannot certify absence of malware. Apply OS updates and endpoint scanning. Rejected transactions can leave an unreferenced encrypted file. Compare UUIDs offline before any cleanup. Keep reports in encrypted user storage and destroy them after the exercise. Platform logs might include URLs, so search only for fictional IDs. Keep event history intact during assessment. Archive the complete verified chain, restrict access to the operator and auditor, then retire the whole test environment under the course retention policy. See [recovery](docs/RECOVERY.md) for rotation and loss procedures.
