Mission AQ12-V2 third-cycle: explicit anchor migration; PR #105 additive
anchor_migration/ only, previous branch head 779341a9f10ac4d692aac83c2412cf5c57ffa107;
main inspected b5a2ec877391b710e84a3487b6f91e3673b2d107.
Claim issue #1 comment 8244630540. Manual pin originally authored/reviewed in
AQ12-V2; SHA-256 043f03924c02fa280b9fcdc6560924974e931afba703f305cb19ebb8570b7b53
and exact immutable source in prior #105 branch. The pin is checked before execution.
Retest via Python actual CLI and compare sample JSON. Eight unittest methods include
independent pinned compiler anchor oracle, 120-node chain oracle, malformed/hierarchy,
cycle, duplicate target/source, unknown ID, missing/altered pin, size bounds, and
same-title no inference cases. No browser integration, user data or deployment.
Integration lead should review and decide how to use inert redirect metadata.
