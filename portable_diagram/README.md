# Abstract diagram tools
Six deterministic local operations for educational diagrams and product/component
relationships. Simple undirected graphs only. Input node order is preserved;
node labels are short abstract ASCII identifiers, maximum 128 nodes and 512
distinct edges. Duplicate undirected edges, loops, missing nodes, malformed
matrix values and nonliteral input are refused. No actual network exploration,
geographic routing, external retrieval, people matching or execution.

- degree_summary: per-label degree, isolated labels, handshake sum.
- components: connected partitions in first-input-order, including isolates.
- forest_summary: each connected component's edge count and cycle-space rank
  E−V+1; empty diagram is forest but not a tree; disconnected never tree.
- adjacency_matrix: symmetric binary matrix in supplied node order.
- from_adjacency: exact reverse conversion, zero diagonal, symmetry and edge cap.
- compare_structure: structural differences independent of input order or edge
  orientation, no inference of identity, causal relationship or equivalence.

The fixed local interface accepts explicit data only. It neither runs external
programs at caller-selected paths nor searches outside supplied diagram.
Use CPython standard library and the already reviewed unified endpoint.
