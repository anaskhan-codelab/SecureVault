# Enforcement plan

One mandatory role per account. Each request checks its role, session version and record relationship inside the same database transaction. Deny by default. Client fields cannot supply an actor, owner or role. Customers never grant access. An IT account cannot read financial content. Assignment is centralized on the customer profile. See the route table below for exact scope.
