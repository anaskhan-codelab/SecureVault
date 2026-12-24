# Design and boundaries

A customer owns a profile. Its current officer assignment governs all live cases. Each submitted request has a frozen snapshot, supporting documents and at most one signed decision. Only approval opens a loan. Installments define the amounts due. Receipts form the only source of paid totals. Derive balance and lateness when reading.

Treat a stolen login, an exposed record and an altered decision as the first three risks. A single SQLite writer keeps decision, loan, notices and audit entries together on modest machines. The network cannot reach SQLite. Client-side code is untrusted. Place keys outside the checkout. Restrict observation to event metadata and isolated lab traffic.

## From the browser to storage

![Components](docs/diagrams/architecture.svg)

|Boundary|Data crossing it|Authority and plaintext|
|---|---|---|
|Browser to TLS edge|Password, TOTP, cookies, forms, PNG, account views and authorized exports|Browser and edge can see content. TLS ends at Nginx or the managed HTTPS proxy. Development HTTP stays on loopback.|
|Edge to WSGI|Sanitized host and scheme, request body, response bytes|Local Unix socket in Ubuntu or provider-managed WSGI. Only a trusted edge may set forwarded protocol.|
|Django to ORM|Account, session, scope, ciphertext, indexes, event references|Django holds keys in its service account and decrypts authorized rows. A machine operator or hosting provider with process access is trusted.|
|Service to private files|Versioned wrapped keys, encrypted images, encrypted snapshots|No public mapping for the private home. A separate static-only directory is the sole exception for public assets.|
|Service to monitor|Authenticated checkpoint and sanitized ARP observations|The monitor keeps earlier checkpoint copies under independent custody. It never needs application private keys.|

![Data flow](docs/diagrams/data-flow.svg)

## State and relationships

![Entities](docs/diagrams/entities.svg)

The first migration selects vault.User with one role, one theme and a revocation epoch. Device is one-to-one. Several hashed Recovery entries may belong to one user. Ticket may represent an invitation with no account. Attempt holds short-window counters. Change stores proposer, reviewer, target and target epoch. Policy row 1 controls intake. KeyVersion stores the signing public key fingerprint on first encryption with a version.

Profile uses its customer’s ID as the primary key. A single officer may serve many profiles. Registration selects the least-loaded active officer, breaking ties by ID. No assignment means no submission. IT may reassign the whole portfolio, with immediate scope changes on the next request. Historical decisions keep the original officer. Notices stay with their original recipients and are filtered by current scope.

Application, Decision and Loan share an ID through one-to-one relationships. Protected foreign keys preserve references. Unique request UUIDs prevent duplicate application and payment writes. Unique pairs identify installments and unique triples suppress repeated notifications. Indexed states, timestamps, references and foreign keys support small queues. EventItem links a batch event to each record returned. Verification covers these links.

![Workflow](docs/diagrams/lifecycle.svg)

An application freezes its amount, term, income, employment and purpose on submission. Add up to two more documents while pending. Start review to freeze documents. A reason is mandatory for either final action. A rejection ends that request. Corrections require a separate application and a recorded explanation. Leave submitted records and receipts intact. There is no payment reversal tool, so reconcile errors with the operator before any further simulated entry.

One SVC equals 100 minor units. Accept 100.00–50,000.00 SVC over one to twelve intervals. No interest, fees or late penalty. Convert validated decimals to integer cents. Divide using whole cents and place the remainder in the last installment. Example of 100.03 over three intervals gives 33.34, 33.34 and 33.35. The first date is 30 UTC days after approval, then every 30 days. Pay the oldest debt first, allow partial and early amounts, reject zero, duplicate and excess payments. A positive remainder after its due date is overdue. A zero balance closes the loan. The statement recomputes principal less receipts, verifies dates and sums, and checks closure. UTC is used throughout.

New submissions, transitions and receipts create notices in the transaction. The customer overview checks recent loans. Notifications checks all open loans for unpaid installments due within three days or already overdue. The database prevents duplicate reminders. No email or timer is necessary.

![Authentication](docs/diagrams/authentication.svg)

## Availability and scale

SQLite IMMEDIATE transactions acquire the write reservation before processing concurrent changes. State-conditional updates and unique rows provide additional protection. A lock wait times out after 12 seconds. Logged reads also need a writer. A single worker and a small staff are a reasonable demonstration target. A few hundred passive profiles do not measure concurrent loan processing. Move to PostgreSQL with row locking, a serialized audit head, bounded exports and monitored backups when sustained writers or multiple application hosts become necessary.

![Isolated lab](docs/diagrams/network.svg)

The three-machine plan and testing sequence are in [lab/README.md](lab/README.md). Editable DOT sources sit beside every SVG under [docs/diagrams](docs/diagrams).
