import ast
import math
import operator
import sqlite3
from typing import Optional

from langchain_core.tools import tool

from .factory_db import SCHEMA

_STATE = {}


def init_tools(cfg, retriever):
    _STATE.update(cfg=cfg, retriever=retriever)
    return [knowledge_base_search, sql_query, calculator]


@tool
def knowledge_base_search(query: str, category: Optional[str] = None) -> str:
    """Search the Big Data / Industry 4.0 knowledge base (HDFS, MapReduce, Spark, Kafka, NoSQL, data lakes,
    Lambda/Kappa, IIoT protocols, predictive maintenance, steel defect inspection, data governance,
    OEE formulas and KPIs, time-series databases). Use it for definitions, concepts and formulas.
    Optional `category` filter, one of: storage, processing, streaming, architecture, industrial_iot,
    industrial_analytics, governance."""
    flt = {"category": category} if category else None
    results = _STATE["retriever"].search(query, mode="hybrid", flt=flt)
    if not results:
        return "No relevant passage found."
    return "\n\n".join(f"[{d.metadata['doc_id']}] {d.metadata['title']}:\n{d.page_content}" for d, _ in results)


@tool
def sql_query(query: str) -> str:
    """Run a read-only SQLite SELECT query on the steel plant production database and return the rows.
    Use it for any question about the plant's actual machines, production counts, stop times or defect counts.
    Schema:
    """
    q = query.strip().rstrip(";")
    if not q.lower().startswith(("select", "with")) or ";" in q:
        return "Error: only a single SELECT query is allowed."
    try:
        con = sqlite3.connect(f"file:{_STATE['cfg']['sqlite_db']}?mode=ro", uri=True)
        cur = con.execute(q)
        cols = [c[0] for c in cur.description]
        rows = cur.fetchmany(50)
        con.close()
    except Exception as e:
        return f"SQL error: {e}"
    if not rows:
        return "Query returned no rows."
    return " | ".join(cols) + "\n" + "\n".join(" | ".join(str(v) for v in r) for r in rows)


sql_query.description += SCHEMA


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow, ast.Mod: operator.mod, ast.USub: operator.neg, ast.UAdd: operator.pos,
        ast.FloorDiv: operator.floordiv}
_FUNCS = {"sqrt": math.sqrt, "log": math.log, "log10": math.log10, "exp": math.exp, "abs": abs,
          "round": round, "min": min, "max": max, "pi": math.pi, "e": math.e}


def _eval(node):
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    if isinstance(node, ast.Name) and node.id in _FUNCS:
        return _FUNCS[node.id]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS:
        return _FUNCS[node.func.id](*[_eval(a) for a in node.args])
    raise ValueError(f"unsupported expression element: {ast.dump(node)[:60]}")


@tool
def calculator(expression: str) -> str:
    """Evaluate an arithmetic expression exactly, e.g. '(960-75)/960 * 0.82 * 0.97' or 'sqrt(2)*100'.
    Supports + - * / ** % // and sqrt, log, log10, exp, abs, round, min, max, pi."""
    try:
        return str(_eval(ast.parse(expression.replace("^", "**").replace("×", "*"), mode="eval")))
    except Exception as e:
        return f"Calculator error: {e}"
