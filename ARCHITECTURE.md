# Design and boundaries

A customer owns a profile. Its current officer assignment governs all live cases. Each submitted request has a frozen snapshot, supporting documents and at most one signed decision. Only approval opens a loan. Installments define the amounts due. Receipts form the only source of paid totals. Derive balance and lateness when reading.

Treat a stolen login, an exposed record and an altered decision as the first three risks. A single SQLite writer keeps decision, loan, notices and audit entries together on modest machines. The network cannot reach SQLite. Client-side code is untrusted. Place keys outside the checkout. Restrict observation to event metadata and isolated lab traffic.
