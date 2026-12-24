# Verification record

**Local run on 24 December 2026 UTC** · Linux x86-64 · CPython 3.12.14 · Django 5.2.20 · SQLite 3.53.1 · cryptography 51.0.1. Dates and environment apply to all local rows. Pending rows have no observation date. The source ZIP at commit 6ed3461 was extracted under a fresh path. Runtime packages came from a separate clean virtualenv. The following documentation changes do not affect the app.

**47 tests passed, 0 failures, 0 errors, 0 skips in 9.835 seconds.** The [sanitized output](docs/evidence/tests.txt) identifies individual tests. The table groups related assertions. Each Django class gets isolated fixtures and temporary keys. Some authorization tests inject an authenticated session using Django’s test client. Authentication itself has dedicated end-to-end tests. The browser harness completes the actual password and OTP forms with disposable local keys.

|ID · requirement|Environment and preconditions|Procedure|Expected|Observed and status|Evidence|
|---|---|---|---|---|---|
|T01 · clean installation|Linux, empty private directory|pip check, init, migrate, check, makemigrations --check --dry-run, seed, integrity --checkpoint|Clean setup, no drift|Pass. No broken requirements or check issues. 53 events before checkpoint and 12 cases readable|[setup](docs/evidence/setup.txt)|
|T02 · credentials|Django LoginTests and Controls|Register with and without invite, weak password, expired ticket, reset, replace device, invalid OTP and recovery reuse|Strong password, single-use invitation and factor required|Pass. Expired and reused values rejected. Reset retains existing MFA|[authentication](vault/tests/test_web.py)|
|T03 · session|Django LoginTests|Modify cookie, age clocks, submit failures through throttle, expire pending, attempt CSRF and GET logout|Deny stale sessions and unsafe forms. Permit correct login after cooldown|Pass. A fresh client succeeds. CSRF-less POST denied|[tests](docs/evidence/tests.txt)|
|T04 · route authorization|Four roles, two customers and two officers|Matrix, Controls and Routes test scoped lists, records, files, statements, report actions, hidden fields and costs of reassignment|403 outside scope, deny event and working authorized access|Pass. Role matrix, event links, direct URLs and reassignment assertions succeeded|[matrix](vault/tests/test_matrix.py) · [controls](vault/tests/test_controls.py)|
|T05 · customer workflow|Django Routes with assigned owner|Post validated forms and PNG, edit profile, track decision, view statement, PDF, notices, history, schedule and downloads|Protected fields fixed, PDF and PNG signatures valid, one reminder|Pass. Payment left 700.03 SVC. Duplicate reminder suppressed. Bad image and oversized inputs refused|[web](vault/tests/test_web.py)|
|T06 · lending|Django Lending and Resilience|Race approvals and payments, replay tokens, split 100.03, reject amendment, try overpayment and pay in full|One loan and receipt per successful request. Final outcome immutable|Pass. Competing request refused, exact cent split and closure verified|[lending](vault/tests/test_lending.py) · [concurrency](vault/tests/test_recovery.py)|
|T07 · cryptography|Django Security, Controls, Routes|Swap envelope and signature, change key, damage tag and decision, attempt payment, then open unaffected profile|Invalid data rejected, failure confined|Pass. Untrusted case blocked with 409 and alert, independent profile returned 200|[crypto](vault/tests/test_security.py) · [web](vault/tests/test_web.py)|
|T08 · audit and resilience|Disposable event chain|Change outcome, remove linked detail, reorder events, truncate anchored tail, simulate logging failure and absent keys|Verification or export refuses damage. Required write failure rolls back|Pass. Bad chain blocks export and required write failure returns 503 with original state intact|[recovery](vault/tests/test_recovery.py) · [web](vault/tests/test_web.py)|
|T09 · IT and audit|Two IT accounts and a separate target|Propose staff role, attempt own review, accept separately, check revocation, change intake, filter auditor CSV|No self-promotion. Stale changes rejected, restricted data excluded|Pass. Second approval and invalidation worked. Hosted destructive reset refused|[controls](vault/tests/test_controls.py) · [web](vault/tests/test_web.py)|
|B01 · responsive UI|Chromium 1440×920 and 390×844, fresh developer seed|Sign in to all four portals, change theme, load details and statement, verify audit and open operations|Valid pages, no JS errors, viewport fits and preference persists|Pass. Seven screenshots saved from initial run. Extracted-copy rerun passed on loopback port 8764|[browser](docs/evidence/browser.txt) · [screens](docs/DEMO.md)|
|R01 · backup and restart|Linux, seeded home and two independent passphrases|Save, verify, archive keys, restore and recover to empty path. Start separate processes before and after rotation|Old records, files, signatures, enrolled devices and chain readable. No selected plaintext marker found|Pass. Both runs read 2 profiles, 12 cases and 12 documents. Modified sample rejected|[initial](docs/evidence/restart.txt) · [clean run](docs/evidence/restart-clean.txt)|
|P01 · deployment profiles|Local lab and hosted settings with independent external homes|check --deploy, collectstatic, import WSGI and use trusted proxy scheme in Django client|Redirect, HTTPS login, Secure CSRF, HSTS, matching assets|Pass with W021 only in each profile. Fourteen assets. No preload requested for temporary names|[profile log](docs/evidence/deploy.txt)|
|N01 · local network components|Local OpenSSL, Gunicorn and synthetic CSV|Check shell syntax, generate test chain, verify hostname, run WSGI through Unix socket, read fixtures|Valid SAN, HTTP 200 at socket, 0 then 1 alerts|Pass. Temporary CA worked. This does not establish browser trust or packet capture|[certificate](docs/evidence/certificate.txt) · [fixtures](docs/evidence/arp.txt)|
|M00 · timings|Cloud guest with 2 and 500 profiles|Run benchmark with 15 and 10 measured trials|Record median and p95 for nine operations|Pass. All nine reported for both sets|[base](docs/evidence/benchmark.txt) · [scale](docs/evidence/scale.txt)|
|W01, M01 · devices|Windows, phone and authenticator|Follow [Windows installation](docs/WINDOWS.md) and real enrollment|Desktop and handheld access with private QR|Pending|[register](docs/PENDING.md)|
|N02, N03, M02 · real lab|Isolated three VMs|Run [lab guide](lab/README.md) and repeat benchmark|Trusted HTTPS, filtered ports, recorded ARP, timed human approval|Pending|[register](docs/PENDING.md)|
|H01 · hosted|Authorized account|Follow [deployment guide](docs/HOSTING.md), reload and check quota|Persistent statement and restricted signups|Pending|[register](docs/PENDING.md)|
|E01, D01 · people|Volunteers and class|Obtain consent before exercise, debrief, present and demonstrate|Actual retained observations and live defense|Pending|[report](docs/training/report.md)|
|G01 · publication|Connected GitHub account|Create private repository via CLI and API|Remote branch matches local main|Blocked. GitHub declined creation with HTTP 403|[handoff](docs/WINDOWS.md)|

## Reproduction

Run `python manage.py test -v 2` in the source root. A single class can be selected with `python manage.py test vault.tests.test_matrix.Matrix -v 2`. For the optional browser run use a disposable copy and private home. Install `python -m pip install -r tools/test.txt` and Chromium. On Linux set `umask 077` and redirect the **initial** seed to `"$SV_HOME/seed.credentials"`. Start the loopback-only developer server on port 8765 with --insecure. In a second terminal with the same environment run `python tools/browser_check.py "$SV_HOME/seed.credentials"`. This uses local test secrets, enrolls accounts and rewrites screenshots. Use only on developer data. Securely retire the disposable home after testing.

The profile test used local Django requests and an actual local Gunicorn socket. A simulated scheme header does not validate a provider proxy, HTTPS wire traffic or an installed firewall. The restart test used the operations in [RECOVERY.md](docs/RECOVERY.md), with separate random passphrases supplied directly to the test process.

## Performance

An AMD EPYC 9V74 cloud guest reported five logical CPUs, a four-core quota and a 16 GiB memory limit. The benchmark warms each operation once and reports the median and nearest-rank 95th percentile in milliseconds. With 15 samples, p95 is effectively the slowest measurement. One warm process uses cached key objects. Approval includes rollback. Browser wait, TLS, human review and parallel users are excluded.

|Operation|Median ms|p95 ms|
|---|---:|---:|
|Argon2id password verification|154.96638|265.71197|
|AES-GCM encrypt 1 KiB|0.00131|0.00431|
|AES-GCM decrypt 1 KiB|0.00085|0.00138|
|RSA-3072 OAEP wrap|0.04319|0.36476|
|RSA-3072 OAEP unwrap|0.82890|2.12469|
|RSA-3072 PSS sign|1.08710|1.54604|
|RSA-3072 PSS verify|0.11600|0.70542|
|Officer dashboard|41.84424|61.92525|
|Approval including rollback|15.75462|25.63286|

Run `python manage.py benchmark --trials 15` on a fresh seed. For the scale run use a different private directory, initialize, migrate, run `python manage.py seed --customers 500` and `python manage.py benchmark --trials 10`. The second run had two populated portfolios. Faster numbers on a different run may reflect scheduling or cache effects. See [decisions](DECISIONS.md) for interpretation.
