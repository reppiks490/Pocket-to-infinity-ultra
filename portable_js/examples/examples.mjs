// Runnable examples for all 12 portable JS tools.
// Browser: import { runExamples } from "./examples.mjs"; runExamples();
// Worker/Node: same import; results are plain JSON-shaped objects.
import { callTool } from "../worker.mjs";

export function runExamples() {
  const table = {
    headers: ["id", "group", "value", "denom"],
    rows: [[1, "A", 4, 2], [2, "B", 9, 3], [3, "A", null, 2], [4, "A", 6, 0]],
  };
  const diagram = {
    nodes: ["Shelf", "Bracket", "Bolt", "Panel", "Spare", "Trim"],
    edges: [["Bracket", "Shelf"], ["Shelf", "Bolt"], ["Bolt", "Bracket"], ["Panel", "Trim"]],
  };
  return {
    "table.filter_conditions": callTool("table.filter_conditions", {
      table, combine: "all",
      conditions: [
        { field: "group", op: "eq", value: "A" },
        { field: "value", op: "ge", value: 4 },
      ],
    }),
    "table.sort_stable": callTool("table.sort_stable", {
      table,
      keys: [{ field: "value", type: "number", direction: "desc", nulls: "last" }],
    }),
    "table.derive_numeric": callTool("table.derive_numeric", {
      table, left: "value", right: "denom", op: "divide",
      output: "ratio", zero_division: "null",
    }),
    "table.group_running_sum": callTool("table.group_running_sum", {
      table, group_by: ["group"], measure: "value", output: "total", missing: "skip",
    }),
    "table.group_rolling_summary": callTool("table.group_rolling_summary", {
      table, group_by: ["group"], measure: "value", output: "roll",
      missing: "skip", window: 2, min_periods: 1, statistic: "mean",
    }),
    "table.key_quality": callTool("table.key_quality", {
      table, key_columns: ["id"], required_columns: ["value"],
    }),
    "diagram.degree_summary": callTool("diagram.degree_summary", { diagram }),
    "diagram.components": callTool("diagram.components", { diagram }),
    "diagram.forest_summary": callTool("diagram.forest_summary", { diagram }),
    "diagram.adjacency_matrix": callTool("diagram.adjacency_matrix", { diagram }),
    "diagram.from_adjacency": callTool("diagram.from_adjacency", {
      nodes: ["A", "B", "C"],
      matrix: [[0, 1, 0], [1, 0, 1], [0, 1, 0]],
    }),
    "diagram.compare_structure": callTool("diagram.compare_structure", {
      before: diagram,
      after: { nodes: [...diagram.nodes, "Insert"], edges: [...diagram.edges, ["Insert", "Panel"]] },
    }),
  };
}
