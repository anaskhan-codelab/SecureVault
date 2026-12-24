# Enforcement plan

One mandatory role per account. Each request checks its role, session version and record relationship inside the same database transaction. Deny by default. Client fields cannot supply an actor, owner or role. Customers never grant access. An IT account cannot read financial content. Assignment is centralized on the customer profile. See the route table below for exact scope.

## Route matrix

C means customer, O means officer, A means auditor, I means IT. All means any active fully authenticated role. Scope F allows C on owned records and O on currently assigned records. The assignment belongs to the profile, including its whole case history. Unlisted combinations are forbidden. Every state-changing form uses POST and Django CSRF. GET may record evidence, generate due reminders and refresh an active session.

|Path|Method|Who|Visible fields or operation|
|---|---|---|---|
|/|GET|Public|Fictional public site and local calculator|
|/register/|GET, POST|Anonymous|Customer credentials, name and fictional ID. Hosted also consumes an invitation|
|/login/|GET, POST|Anonymous|Password challenge only|
|/mfa/|GET, POST|Pending attempt|Enrollment QR or factor prompt. Verified enrollment shows recovery codes once|
|/reset/|GET, POST|Anonymous with valid ticket for completion|Set a validated password. Existing factor retained|
|/replace/|GET, POST|All|Own password and existing factor required before new enrollment|
|/logout/|POST|All|Terminate own session|
|/theme/|POST|All|Own light or dark value only|
|/dashboard/|GET|All|F totals and recent cases for C and O. A and I see security counts and recent alerts. Only A sees linked references|
|/profile/|GET, POST|C|Own name, ID, account, contact and assignment. Write only phone and address|
|/customers/|GET|O|Assigned accounts by username|
|/customers/{id}/|GET, POST|F|Same profile fields. POST limited to C on self|
|/applications/|GET|F, A|F searches IDs, username, status, amounts and balances within scope. A sees final case ID, outcome, officer ID, timestamp and verification only|
|/apply/|GET, POST|C|Create for self with frozen terms and one PNG|
|/case/{id}/|GET|F|Terms, purpose, employment, income, document links, outcome, officer, reason and any schedule|
|/case/{id}/decision/|POST|O|Start review or finalize assigned case with reason|
|/case/{id}/payment/|POST|O|Record a positive payment within assigned outstanding amount|
|/case/{id}/statement/|GET|F|Verified approved loan, installments, balances and receipts|
|/case/{id}/statement.pdf|GET|F|Same financial data as a private PDF|
|/case/{id}/upload/|POST|C|Add to own pending request|
|/documents/|GET|F|Document links within scope|
|/files/{uuid}/|GET|F|Authorized PNG inline or attachment with ?save=1|
|/notices/|GET|F|Recipient’s currently accessible messages and UTC time|
|/events/|GET|A, I|A sees event IDs, action, actor, outcome, UTC and linked record IDs. I sees login, IT, alert and denied events without record links|
|/events/export/|POST|A|Verified filtered event metadata in spreadsheet-safe CSV|
|/events/verify/|POST|A|Check chain and available local checkpoint. Log outcome|
|/operations/|GET|I|Username, role, status, assignment, change requests, SQLite quick check, intake and default backup timestamp|
|/operations/change/|POST|I|Invitation, intake toggle, assignment, proposed status or staff role change and independent review|

Shared enforcement lives in [guard.py](../vault/guard.py), [urls.py](../vault/urls.py), [views.py](../vault/views.py), [accounts.py](../vault/accounts.py) and [control.py](../vault/control.py). Ordinary users have no Django admin, SQL console, key view or static directory for uploaded files.

## Delegation and checks

Discretionary access control (DAC) would let an owner choose recipients. Mandatory access control (MAC) would compare centrally assigned labels and clearances. Role-based access control (RBAC) expresses job duties directly. A second relationship check prevents one officer or customer from browsing another portfolio. A hidden button is just navigation.

One IT account can reassign to an existing active officer and manage intake. Staff role and account state changes require a different active IT reviewer within one day. Neither participant may be the target. Customer roles are fixed. Reassign an officer’s customers before changing their role. Changes invalidate previous sessions and stale proposals. Collusion remains possible. Keep both IT identities under separate custody. Password issuance requires a separately trusted operator at the machine.
