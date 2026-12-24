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
