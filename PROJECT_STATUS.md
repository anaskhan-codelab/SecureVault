# Build record

Run commands from the repository root after the README setup. Each row points to the next numbered step. TEST_RESULTS.md contains the final retest and outstanding environment checks.

|Phase|Work and affected paths|Check or reproduction|Observed / remaining work|Next|
|---|---|---|---|---|
|01|Read both inputs, linked rubric in REQUIREMENTS.md, initialized Git|pdfinfo and visual page review|Three pages, 100% rubric. GitHub creation denied to integration.|Design|
|02|ARCHITECTURE.md, docs/diagrams, docs/PERMISSIONS.md|python tools/diagrams.py|Six SVG and DOT pairs generated. Confirm actual IP plan in lab.|Foundation|
|03|vault/models.py, migration, settings, base template, static/vendor, requirements.txt|python -m vault.provision init then python manage.py migrate and check|Initial missing guard import corrected. All migrations applied, zero check issues. Device tests pending.|Sign-in|
|04|vault/accounts.py and guard.py|Login, MFA and reset requests in the integration suite|Handlers implemented. End-to-end checks follow route wiring.|Authorization|
|05|guard.route, profiles and cases|Inspect scope before any record load|Shared policy installed. Cross-account tests follow.|Keys|
|06|provision.py, crypto.py, tests/test_security.py|python manage.py test vault.tests.test_security|Envelope and PSS checks passed.|Events|
|07|audit.py, integrity command|python manage.py integrity --checkpoint then integrity|Chain and linked detail test passed. Independent monitor copy pending.|Records|
|08|lending.py, accounts.create_profile and submission tests|python manage.py test vault.tests.test_lending|Duplicates and different-officer cases rejected. Browser upload follows.|Decisions|
|09|lending.transition, statement, pay, reports.py|python manage.py test|8 passed including forged signature, final rejection and partial settlement. Auditor interface follows.|Network and dashboards|
|10|vault/views.py, control.py, lab/|python manage.py check, sh -n lab/firewall.sh, lab/watch.py|Django checks clean, fixtures produced 0 and 1 alerts. Live capture and firewall pending.|Ethics|
|11|docs/training, initial risks in ARCHITECTURE.md|Inspect offline lesson and proposed message|No forms or external destinations in lesson. Exercise awaits genuine consent.|Interface|
|12|static/app.*, templates/, tools/browser_check.py|Chromium at 1440×920 and 390×844|Fixed origin suppression. Dashboard and phone checks passed. See docs/evidence.|Product checks|
|13|vault/views.py, reports.py, control.py, management commands|Browser visited profile, applications, document list, cases, statement, auditor verification and IT directory|All returned successful pages. PDF bytes and file validation tested next.|Integration|
|14|deploy/, vault/tests, benchmark, backup, tools/restore_check.py|python manage.py test, check --deploy and benchmark|Initial 33-test run found a validator name and stale fixtures. All 33 passed after fixes. Restart and rotation read old data. Two local HTTPS configuration checks retain W021 deliberately. Actual deployments pending.|Reports and final coverage|
|15|docs/SecureVault-design.pdf, design.html, SecureVault-defense.pptx, THREATS.md, TRACEABILITY.md, DEMO.md, VIVA.md and evidence|Render note and slides, inspect presenter notes, follow docs/DEMO.md|3-page PDF and 14 editable slides, 60 viva answers and seven browser captures. Team exercise still needs consent.|Release checks|
|16|README.md, SECURITY.md, DECISIONS.md, TEST_RESULTS.md, setup guides, tools/check_package.py, tests/test_matrix.py and backup.py|Extract clean Git archive, install requirements, migrate, check drift, seed, run tests and browser harness, restore and rotate. Run python tools/check_package.py before publishing.|47 tests passed. Four browser portals passed. Verified certificate locally and served login through a Unix socket. Excluded temporary files from snapshots. Reviewed archive paths and resolved local links. GitHub creation remained unavailable.|Use docs/PENDING.md for GitHub, Windows, physical MFA, VMs, hosted and human checks.|
