import importlib.metadata as md, sqlglot
e = sqlglot.transpile("SELECT a, b FROM t WHERE a > 1", read="postgres", write="duckdb")[0]
assert "SELECT" in e and "t" in e, e
ast = sqlglot.parse_one("SELECT x + 1 AS y FROM foo")
assert ast.find(sqlglot.exp.Column) is not None
print("PASS sqlglot", md.version("sqlglot"), "transpiled", e)
print("QUALIFICATION: full offline SQL parse/transpile on synthetic query")
