# Source tree

Each path is relative to the repository root. The release contains 133 files. Git metadata and runtime files are excluded.

## Tracked paths

|File|Purpose|
|---|---|
|[.env.example](../.env.example)|Example shell settings without secrets|
|[.gitignore](../.gitignore)|Exclude runtime files and build artifacts|
|[ARCHITECTURE.md](../ARCHITECTURE.md)|Boundaries, relationships, workflows and diagram index|
|[DECISIONS.md](../DECISIONS.md)|Five explicit trade-offs and measurements|
|[PROJECT_STATUS.md](../PROJECT_STATUS.md)|Sixteen-phase implementation and verification record|
|[README.md](../README.md)|Start, run and navigate the submission|
|[REQUIREMENTS.md](../REQUIREMENTS.md)|Original scope and grading weights|
|[SECURITY.md](../SECURITY.md)|Credential policy, field inventory and trust limits|
|[TEST_RESULTS.md](../TEST_RESULTS.md)|Grouped evidence, reproduction steps and measurements|
|[deploy/hosted.env](../deploy/hosted.env)|Hosted Bash environment template|
|[deploy/pythonanywhere_wsgi.py](../deploy/pythonanywhere_wsgi.py)|Managed WSGI entry point template|
|[deploy/ubuntu.txt](../deploy/ubuntu.txt)|Lab-only Gunicorn pin|
|[docs/DEMO.md](../docs/DEMO.md)|Live demonstration, controlled failure and offline fallback|
|[docs/HOSTING.md](../docs/HOSTING.md)|PythonAnywhere setup, budget, checks and rollback|
|[docs/PENDING.md](../docs/PENDING.md)|External actions and observation form|
|[docs/PERMISSIONS.md](../docs/PERMISSIONS.md)|Per-route roles, methods, field visibility and exports|
|[docs/RECOVERY.md](../docs/RECOVERY.md)|Operator provisioning, backup, isolated recovery and rotation|
|[docs/SecureVault-defense.pptx](../docs/SecureVault-defense.pptx)|Fourteen editable slides with presenter notes|
|[docs/SecureVault-design.pdf](../docs/SecureVault-design.pdf)|Three-page security design note|
|[docs/THREATS.md](../docs/THREATS.md)|Three risk ratings and mitigations|
|[docs/TRACEABILITY.md](../docs/TRACEABILITY.md)|Assignment and feature mapping to tests and evidence|
|[docs/TREE.md](../docs/TREE.md)|File inventory and private installation layout|
|[docs/TROUBLESHOOTING.md](../docs/TROUBLESHOOTING.md)|Symptom-based recovery steps|
|[docs/VIVA.md](../docs/VIVA.md)|Sixty oral defense questions and answers|
|[docs/WINDOWS.md](../docs/WINDOWS.md)|PowerShell, VS Code, ZIP and GitHub steps|
|[docs/design.html](../docs/design.html)|Editable source for the design note|
|[docs/diagrams/architecture.dot](../docs/diagrams/architecture.dot)|Editable source for architecture|
|[docs/diagrams/architecture.svg](../docs/diagrams/architecture.svg)|Rendered diagram of architecture|
|[docs/diagrams/authentication.dot](../docs/diagrams/authentication.dot)|Editable source for authentication|
|[docs/diagrams/authentication.svg](../docs/diagrams/authentication.svg)|Rendered diagram of authentication|
|[docs/diagrams/data-flow.dot](../docs/diagrams/data-flow.dot)|Editable source for data flow|
|[docs/diagrams/data-flow.svg](../docs/diagrams/data-flow.svg)|Rendered diagram of data flow|
|[docs/diagrams/entities.dot](../docs/diagrams/entities.dot)|Editable source for entities|
|[docs/diagrams/entities.svg](../docs/diagrams/entities.svg)|Rendered diagram of entities|
|[docs/diagrams/lifecycle.dot](../docs/diagrams/lifecycle.dot)|Editable source for lifecycle|
|[docs/diagrams/lifecycle.svg](../docs/diagrams/lifecycle.svg)|Rendered diagram of lifecycle|
|[docs/diagrams/network.dot](../docs/diagrams/network.dot)|Editable source for network|
|[docs/diagrams/network.svg](../docs/diagrams/network.svg)|Rendered diagram of network|
|[docs/evidence/arp.txt](../docs/evidence/arp.txt)|Offline detector outcomes|
|[docs/evidence/auditor.png](../docs/evidence/auditor.png)|Local Chromium evidence for auditor security overview|
|[docs/evidence/benchmark.txt](../docs/evidence/benchmark.txt)|Fifteen warm trials on two populated accounts|
|[docs/evidence/browser.txt](../docs/evidence/browser.txt)|Four dashboard and browser checks|
|[docs/evidence/certificate.txt](../docs/evidence/certificate.txt)|Local certificate trust and hostname verification|
|[docs/evidence/customer1.png](../docs/evidence/customer1.png)|Local Chromium evidence for customer overview|
|[docs/evidence/deploy.txt](../docs/evidence/deploy.txt)|Local deployment profile checks and HSTS warning|
|[docs/evidence/home.png](../docs/evidence/home.png)|Local Chromium evidence for public landing page|
|[docs/evidence/it1.png](../docs/evidence/it1.png)|Local Chromium evidence for IT security overview|
|[docs/evidence/officer1.png](../docs/evidence/officer1.png)|Local Chromium evidence for officer overview|
|[docs/evidence/phone-case.png](../docs/evidence/phone-case.png)|Local Chromium evidence for mobile case|
|[docs/evidence/phone.png](../docs/evidence/phone.png)|Local Chromium evidence for mobile dashboard|
|[docs/evidence/restart-clean.txt](../docs/evidence/restart-clean.txt)|Independent recovery after a clean archive install|
|[docs/evidence/restart.txt](../docs/evidence/restart.txt)|Initial isolated restore and rotation output|
|[docs/evidence/scale.txt](../docs/evidence/scale.txt)|Ten trials with 500 synthetic profiles|
|[docs/evidence/setup.txt](../docs/evidence/setup.txt)|Dependency, migration and seed checks|
|[docs/evidence/tests.txt](../docs/evidence/tests.txt)|Sanitized Django test names and results|
|[docs/training/consent.md](../docs/training/consent.md)|Private voluntary participation form|
|[docs/training/debrief.md](../docs/training/debrief.md)|Post-exercise discussion and safeguards|
|[docs/training/lesson.html](../docs/training/lesson.html)|Offline awareness destination without collection|
|[docs/training/report.md](../docs/training/report.md)|Proposed message, methodology and pending results|
|[lab/README.md](../lab/README.md)|Three-machine setup, observation and rollback|
|[lab/cert.sh](../lab/cert.sh)|Generate isolated CA and vault.test certificate|
|[lab/conflict.csv](../lab/conflict.csv)|Synthetic contradictory ARP observations|
|[lab/firewall.sh](../lab/firewall.sh)|UFW rules for the isolated Ubuntu server|
|[lab/nginx.conf](../lab/nginx.conf)|TLS edge, static alias and socket proxy|
|[lab/normal.csv](../lab/normal.csv)|Synthetic baseline ARP observations|
|[lab/securevault.service](../lab/securevault.service)|Restricted service identity and Gunicorn socket|
|[lab/server.env](../lab/server.env)|Lab environment variables|
|[lab/watch.py](../lab/watch.py)|Passive time-window detector for observation CSV|
|[manage.py](../manage.py)|Django management entry point|
|[requirements.txt](../requirements.txt)|Pinned runtime dependencies including Windows time zones|
|[static/app.css](../static/app.css)|Responsive light and dark presentation|
|[static/app.js](../static/app.js)|Theme persistence, menu, scoped charts and calculator|
|[static/logo.svg](../static/logo.svg)|Original shield mark|
|[static/vault.svg](../static/vault.svg)|Original landing illustration|
|[static/vendor/bootstrap.LICENSE](../static/vendor/bootstrap.LICENSE)|Redistribution terms for bootstrap|
|[static/vendor/bootstrap.min.css](../static/vendor/bootstrap.min.css)|Local Bootstrap 5 style foundation|
|[static/vendor/chart.js.LICENSE](../static/vendor/chart.js.LICENSE)|Redistribution terms for chart.js|
|[static/vendor/chart.umd.min.js](../static/vendor/chart.umd.min.js)|Local dashboard chart library|
|[static/vendor/inter-latin-wght-normal.woff2](../static/vendor/inter-latin-wght-normal.woff2)|Local variable typeface for Inter|
|[static/vendor/inter.LICENSE](../static/vendor/inter.LICENSE)|Redistribution terms for inter|
|[static/vendor/lucide.LICENSE](../static/vendor/lucide.LICENSE)|Redistribution terms for lucide|
|[static/vendor/lucide.min.js](../static/vendor/lucide.min.js)|Local icon library|
|[static/vendor/manrope-latin-wght-normal.woff2](../static/vendor/manrope-latin-wght-normal.woff2)|Local variable typeface for Manrope|
|[static/vendor/manrope.LICENSE](../static/vendor/manrope.LICENSE)|Redistribution terms for manrope|
|[templates/base.html](../templates/base.html)|Shared header, theme, sidebar, alerts and footer|
|[templates/case.html](../templates/case.html)|Case, decision, receipts and installment statement|
|[templates/codes.html](../templates/codes.html)|One-time enrollment or invitation display|
|[templates/error.html](../templates/error.html)|Safe error screen|
|[templates/files.html](../templates/files.html)|Permission-scoped file links|
|[templates/form.html](../templates/form.html)|Shared validated forms and private enrollment|
|[templates/home.html](../templates/home.html)|Public landing page and fictional calculator|
|[templates/operations.html](../templates/operations.html)|IT status, assignments and independent review|
|[templates/pages.html](../templates/pages.html)|Accessible pagination with query retention|
|[templates/workspace.html](../templates/workspace.html)|Role dashboards, filtered lists, profiles and event views|
|[tools/browser_check.py](../tools/browser_check.py)|Disposable development Chromium checks and screenshots|
|[tools/check_package.py](../tools/check_package.py)|Inspect staged contents or ZIP for known sensitive items|
|[tools/diagrams.py](../tools/diagrams.py)|Generate editable DOT and rendered SVG diagrams|
|[tools/print_note.py](../tools/print_note.py)|Print the editable design note and check footer clearance|
|[tools/restore_check.py](../tools/restore_check.py)|Validate recovered records and sample plaintext exclusions|
|[tools/test.txt](../tools/test.txt)|Optional Playwright pin for local tooling|
|[vault/__init__.py](../vault/__init__.py)|Python package marker for module discovery|
|[vault/accounts.py](../vault/accounts.py)|Registration, password flow, TOTP, recovery and throttling|
|[vault/audit.py](../vault/audit.py)|Event links, HMAC chain and authenticated checkpoints|
|[vault/control.py](../vault/control.py)|Auditor and IT views with two-person account changes|
|[vault/crypto.py](../vault/crypto.py)|Envelope encryption, key loading, signatures and verification|
|[vault/guard.py](../vault/guard.py)|Route guard, scope, headers, rollback and errors|
|[vault/lending.py](../vault/lending.py)|Private images, transitions, schedules, payments and notices|
|[vault/management/__init__.py](../vault/management/__init__.py)|Python package marker for module discovery|
|[vault/management/commands/__init__.py](../vault/management/commands/__init__.py)|Python package marker for module discovery|
|[vault/management/commands/backup.py](../vault/management/commands/backup.py)|Encrypted data snapshot and separate key recovery kit|
|[vault/management/commands/benchmark.py](../vault/management/commands/benchmark.py)|Synthetic crypto and officer workflow timing|
|[vault/management/commands/crypto_demo.py](../vault/management/commands/crypto_demo.py)|Round trip, digest, signature and changed-copy demonstration|
|[vault/management/commands/integrity.py](../vault/management/commands/integrity.py)|Verify audit history, create or compare anchors|
|[vault/management/commands/issue.py](../vault/management/commands/issue.py)|Operator invitations and verified password tickets|
|[vault/management/commands/reset_dev.py](../vault/management/commands/reset_dev.py)|Guarded erasure for disposable developer data|
|[vault/management/commands/seed.py](../vault/management/commands/seed.py)|Fictional staff, cases, documents and optional larger population|
|[vault/management/commands/staff.py](../vault/management/commands/staff.py)|Stage an inactive staff member outside hosted mode|
|[vault/migrations/0001_initial.py](../vault/migrations/0001_initial.py)|First database migration including the custom user|
|[vault/migrations/__init__.py](../vault/migrations/__init__.py)|Python package marker for module discovery|
|[vault/models.py](../vault/models.py)|Relational schema and invariants|
|[vault/provision.py](../vault/provision.py)|Explicit initialization and version rotation|
|[vault/reports.py](../vault/reports.py)|In-memory paginated loan PDFs|
|[vault/settings.py](../vault/settings.py)|Environment profiles and framework security settings|
|[vault/tests/__init__.py](../vault/tests/__init__.py)|Python package marker for module discovery|
|[vault/tests/test_controls.py](../vault/tests/test_controls.py)|Provisioning, validation, field and substitution checks|
|[vault/tests/test_lending.py](../vault/tests/test_lending.py)|Decision, money, concurrency guard and ownership rules|
|[vault/tests/test_matrix.py](../vault/tests/test_matrix.py)|Four-role route and method checks|
|[vault/tests/test_recovery.py](../vault/tests/test_recovery.py)|Race, chain change and backup round-trip checks|
|[vault/tests/test_security.py](../vault/tests/test_security.py)|Encryption, signature and audit primitives|
|[vault/tests/test_web.py](../vault/tests/test_web.py)|Session, access, reporting and workflow integration tests|
|[vault/urls.py](../vault/urls.py)|Explicit route list|
|[vault/views.py](../vault/views.py)|Customer, officer, shared dashboard and theme handlers|
|[vault/wsgi.py](../vault/wsgi.py)|Django WSGI application|

## Separate runtime home

```text
SV_HOME/
  vault.sqlite3       Accounts, encrypted fields, server sessions and events
  keys/               Private mode marker, Django secret, audit key and current ID
    <version>/        RSA pairs, public copies and wrapped AES key
  files/              Encrypted UUID-named document bodies
  static/             Public assets only, created by collectstatic
  checkpoint          Optional authenticated audit anchor
  backup.bin          Optional default encrypted data snapshot
```

Place the separate encrypted key recovery kit and independent checkpoint copies under different custody.
