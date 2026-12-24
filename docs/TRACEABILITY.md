# Requirements and evidence matrix

The original three-page PDF governs rows P1–P9. The supplied development brief adds rows C1–C10 and A1–A18. Rubric codes are D for design 25%, R for correctness and robustness 25%, E for trade-offs 20%, H for the human exercise 10% and J for justification and communication 20%. Multiple rows can support the same criterion. They are not separate marks.

Test IDs link to [observed results](../TEST_RESULTS.md). The [live runbook](DEMO.md) supplies the demonstration steps. **Local** means implemented with local evidence. **Prepared** means artifacts are available and the stated live action remains pending. Files are relative to the repository root. Paths starting with commands/ in this table refer to vault/management/commands/.

## Original CSC232 assignment

|ID · grade|Stakeholder and risk|Chosen approach and location|Alternative rejected and accepted cost|Test and demo evidence|Status|
|---|---|---|---|---|---|
|P1 D R · credentials|All users, takeover|Argon2id, TOTP and recovery in vault/accounts.py, vault/settings.py|Password alone makes theft sufficient. Users need a device and spare codes.|T02 T03 B01 · step 2|Local. Physical M01 pending|
|P2 D R · storage and transport|Customers, disclosure|AES-GCM and RSA-OAEP in vault/crypto.py and vault/provision.py. TLS in lab/nginx.conf|Direct RSA is size-limited. Host can access plaintext and keys.|T07 R01 N01 · steps 7, 11|Local cryptography. N02 pending|
|P3 D R · integrity and sessions|Officers, false decisions and stolen cookies|PSS in vault/lending.py, server sessions in vault/guard.py|Plain digest can be replaced. Shared service must be trusted.|T03 T06 T07 · steps 2, 8|Local|
|P4 D R · access control|Four roles, insider browsing|Role and current relationship in vault/guard.py, vault/control.py, docs/PERMISSIONS.md|DAC permits delegation. MAC adds label administration. Reassignment changes all case access.|T04 T09 · steps 4, 9, 10|Local|
|P5 D R · network and endpoints|IT, interception and endpoint malware|Three VMs, local CA, UFW, screen lock and passive conflict rule in lab/README.md, cert.sh, firewall.sh, watch.py|Flat access exposes internal services. Two claims within ten seconds may miss sparse events.|N01 · step 11, docs/evidence/arp.txt|Prepared. N02 N03 pending|
|P6 H · team awareness|Teammates, deceptive urgency|Opt-in local exercise, consent, report and debrief in docs/training/|External targeting would harm others. Advance notice can bias results.|E01 · step 12|Prepared. No consent or results claimed|
|P7 E · review|All stakeholders, misplaced priorities|Scored three scenarios in docs/THREATS.md with controls and residual risks|A generic checklist obscures the actual risks. Ranking remains qualitative.|T02 T04 T07 T08 · step 13|Documented|
|P8 E · five trade-offs and adverse operation|All stakeholders, unsafe or unusable controls|Reasoned choices in DECISIONS.md. Isolated failure in vault/tests/test_web.py|Blocking the entire system for one bad record harms availability. Other records still require checking.|T07 M00 · steps 4, 8, 13|Local. M02 pending|
|P9 J · deliverables|Team and class, unsupported claims|docs/design.html, docs/SecureVault-design.pdf, docs/SecureVault-defense.pptx, docs/DEMO.md and docs/VIVA.md|A slide-only claim is difficult to reproduce. Live proof takes preparation.|3 PDF pages, 14 native slides with notes, 60 viva answers|Files prepared. D01 pending|

## Customer additions

|ID · grade|Stakeholder and risk|Chosen approach and location|Alternative rejected and accepted cost|Test and demo evidence|Status|
|---|---|---|---|---|---|
|C1 R · profile|Customer, exposed identity|vault/views.py profile, vault/lending.py identity|Clear identity simplifies lookup but leaks. Search by fictional alias instead.|T04 B01 · step 3|Local|
|C2 R · apply|Customer, forged owner or terms|vault/views.py Apply and apply, vault/lending.py submit|Browser-supplied owner is untrusted. Submitted terms cannot be edited.|T05 · step 3|Local|
|C3 R · status|Customer, stale updates|vault/views.py applications, templates/workspace.html|Duplicated status pages drift. Refresh to see live state.|T05 B01 · step 5|Local|
|C4 R · loans|Customer, missing history|vault/views.py applications with state=loans, templates/case.html|Overwriting a final application loses context. Old rows take space.|T05 T06 · step 6|Local|
|C5 R · payments|Customer, double posting|vault/lending.py pay and statement, vault/models.py Receipt|A mutable paid total can drift. Reading receipts takes work.|T05 T06 · step 6|Local|
|C6 R · schedule|Customer, cent errors and lateness|vault/lending.py schedule and statement|Floating point can drift. Fixed 30-day dates differ from calendar months.|T06 T05 · step 6|Local|
|C7 R · documents|Customer, public attachments|vault/lending.py clean_image and attach, vault/views.py download|Public media paths bypass scope. PNG only limits document choice.|T04 T05 · step 3|Local|
|C8 R · notices|Customer, missed due dates|vault/lending.py notify and reminders, vault/views.py notices|Scheduled email needs a worker. Reminders appear on visits.|T05 · step 6|Local|
|C9 R · contact edit|Customer, changed identity or role|vault/views.py Edit and profile|Saving arbitrary form fields permits escalation. Identity changes need review.|T04 T05 · step 3|Local|
|C10 R · statements|Customer, exposed PDF|vault/reports.py statement_pdf and vault/views.py statement|Public cached files persist. Generating each PDF costs time.|T04 T05 · step 6|Local|

## Staff, engineering and deployment additions

|ID · grade|Stakeholder and risk|Chosen approach and location|Alternative rejected and accepted cost|Test and demo evidence|Status|
|---|---|---|---|---|---|
|A1 D J · schema and diagrams|Maintainer, inconsistent state|vault/models.py, vault/migrations/0001_initial.py, docs/diagrams/|One table would duplicate facts. Relationships require joins.|T01 T06 · ARCHITECTURE.md|Local|
|A2 R · repeatable seed|Instructor, shared password and accidental deletion|commands/seed.py and commands/reset_dev.py|Default passwords spread. Private first login takes setup.|T01 T09 M00 · step 1|Local|
|A3 J R · landing page, local assets and calculator|Visitor, broken offline page|templates/home.html, static/app.js, static/vendor/|Remote CDNs fail in isolation. Local copies need updates.|B01 · docs/evidence/home.png|Local|
|A4 J R · two themes, navigation and mobile|All users, unreadable screens or mixed settings|templates/base.html, static/app.css, static/app.js, vault/views.py theme|One shared browser preference crosses accounts. Database writes add latency.|T05 B01 · docs/evidence/phone.png|Local. W01 pending|
|A5 R · four dashboards, charts and search|All users, aggregate data leaks|vault/views.py dashboard and rows, vault/control.py events_for|Global counts expose portfolios. Scoped queries cost additional reads.|B01 T04 · steps 3, 9, 10|Local|
|A6 R · officer workflow|Officer, unauthorized decisions|vault/lending.py transition, vault/views.py decide and payment|One-click final decisions skip review. Explicit review adds a step.|T06 T07 · steps 5, 6|Local|
|A7 R · auditor export|Compliance, personal data in reports|vault/control.py verify, safe, export|Unrestricted exports expose amounts. Auditor must rely on case IDs.|T08 T09 · step 9|Local|
|A8 R · IT and provisioning|IT, self-promotion|vault/control.py administer, commands/staff.py, commands/issue.py|Direct superuser management bypasses separation. Two people must be available.|T09 · step 10|Local|
|A9 R · reset and throttling|Account holder, recovery bypass|vault/accounts.py reset, replace, limits and accept|Unverified email lacks identity assurance. In-person issuance requires staff.|T02 T03 · step 2|Local. M01 pending|
|A10 R · duplicates and concurrency|Officer, double issue|vault/models.py unique constraints, vault/lending.py conditional transition|Checking in JavaScript races. SQLite serializes writes.|T06 · test_concurrent|Local|
|A11 R · chain and checkpoints|Auditor, erased access records|vault/audit.py and commands/integrity.py|DB-only evidence cannot establish tail loss. External copy needs operator action.|T08 R01 · step 9|Local. Physical transfer M02 pending|
|A12 R · rotation and recovery|Operator, loss of keys or data|commands/backup.py, vault/provision.py, tools/restore_check.py|Copying a live file risks inconsistency. Separate archives need two custodians or stores.|R01 · docs/RECOVERY.md|Local|
|A13 D R · Windows|Student, hard-to-repeat install|docs/WINDOWS.md and requirements.txt|Global packages conflict. A virtual environment uses extra disk.|T01 · setup log|Prepared. W01 pending|
|A14 D R · Ubuntu|IT, exposed app port|lab/securevault.service, lab/nginx.conf, deploy/ubuntu.txt|Direct runserver lacks a hardened edge. A private socket needs correct ownership.|N01 P01 · step 11|Local components. N02 pending|
|A15 D R · hosted|Presenter, accidental public signup|deploy/pythonanywhere_wsgi.py, deploy/hosted.env, docs/HOSTING.md|Sharing lab data increases exposure. One worker and monthly renewal limit availability.|T02 P01 · hosted checklist|Prepared. H01 pending|
|A16 E · measurements|Officer, unacceptable delay|commands/benchmark.py, docs/evidence/benchmark.txt and scale.txt|Unmeasured assumptions hide costs. Warm synthetic samples exclude users and network.|M00 · step 13|Local. M02 pending|
|A17 J · evidence and release|Team, unsupported claims and secret leaks|tools/check_package.py, TEST_RESULTS.md, PROJECT_STATUS.md, docs/TREE.md|Raw working copies can expose state. A clean archive excludes private data.|T01 B01 R01 · clean extract and file checks|Local package|
|A18 J · GitHub delivery|Owner, public exposure or missing history|Private destination and bundle, docs/WINDOWS.md|Public upload risks accidental disclosure. Publishing requires repository access.|G01 · remote identity and branch verification|Blocked during build|
