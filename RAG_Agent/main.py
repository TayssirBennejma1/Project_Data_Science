import argparse
import os
import sys
import warnings

warnings.filterwarnings("ignore")
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.common import load_config

AGENT_DEMO = [
    "What was the OEE of machine M1 on 2026-11-30? Get the formula from the knowledge base and the data from the database.",
    "Which defect type had the highest total count on line L1 during the week? Then search the knowledge base to describe what this defect looks like on steel.",
    "In Kafka, what is the ISR and what happens with acks=all?",
    "Compute 18848 / 19271 * 100, rounded to 2 decimals.",
    "Using the formulas of the knowledge base: a machine ran 1200 hours with 4 failures and a mean time to repair of 6 hours. What are its MTBF and availability?",
]


def build_filter(a):
    conds = []
    if getattr(a, "category", None):
        conds.append({"category": a.category})
    if getattr(a, "level", None):
        conds.append({"level": a.level})
    if getattr(a, "min_year", None):
        conds.append({"year": {"$gte": a.min_year}})
    return None if not conds else conds[0] if len(conds) == 1 else {"$and": conds}


def show_results(results):
    for i, (doc, score) in enumerate(results, 1):
        m = doc.metadata
        print(f"  {i}. [{m['chunk_id']}] score={score:.4f} | {m['title']} | section: {m.get('section', '-')} "
              f"| category={m['category']} level={m['level']} year={m['year']}")


def cmd_ingest(cfg, a):
    from src.factory_db import build
    from src.retrieval import build_index
    build_index(cfg)
    build(cfg["sqlite_db"])


def cmd_ask(cfg, a):
    from src.rag import RAG
    from src.retrieval import Retriever
    flt = build_filter(a)
    rag = RAG(cfg, Retriever(cfg))
    out = rag.answer(a.question, mode=a.mode, flt=flt)
    print(f"\nRetrieval mode: {a.mode or cfg['retrieval_mode']} | filter: {flt}")
    show_results(out["results"])
    print(f"\nANSWER:\n{out['answer']}\n\nSOURCES:")
    for s in out["sources"]:
        print("  -", s)


def cmd_eval(cfg, a):
    from src.evaluation import evaluate_answers, evaluate_retrieval, load_eval_set, print_retrieval_table
    from src.retrieval import Retriever
    retr = Retriever(cfg)
    qs = load_eval_set()
    print(f"Evaluation set: {len(qs)} questions | embeddings: {cfg['embedding_model']} | chunking: {cfg['chunking']}")
    print_retrieval_table(evaluate_retrieval(retr, qs, k=cfg["top_k"]), cfg["top_k"])
    if a.answers:
        from src.rag import RAG
        evaluate_answers(RAG(cfg, retr), qs)


def cmd_compare_chunking(cfg, a):
    from src.evaluation import evaluate_retrieval, load_eval_set, print_retrieval_table
    from src.retrieval import Retriever, build_index
    qs = load_eval_set()
    for strategy in ("fixed", "markdown"):
        c = dict(cfg, chunking=strategy)
        print(f"\n=== Chunking strategy: {strategy} ===")
        build_index(c)
        print_retrieval_table(evaluate_retrieval(Retriever(c), qs, modes=("semantic", "hybrid"), k=c["top_k"]), c["top_k"])


def cmd_metadata_demo(cfg, a):
    from src.rag import RAG
    from src.retrieval import Retriever
    retr = Retriever(cfg)
    rag = RAG(cfg, retr) if a.answers else None
    cases = [
        ("How does replication work and what is the default replication factor?", None,
         "No filter: chunks from HDFS, Kafka and Cassandra are mixed -> ambiguous context"),
        ("How does replication work and what is the default replication factor?", {"category": "streaming"},
         "Filter category=streaming: only Kafka -> precise, unambiguous context"),
        ("How does replication work and what is the default replication factor?", {"category": "storage"},
         "Filter category=storage: HDFS / Cassandra only"),
        ("How should industrial sensor data be stored and processed?", None,
         "No filter: all levels/years allowed (here the intermediate time-series document dominates)"),
        ("How should industrial sensor data be stored and processed?",
         {"$and": [{"year": {"$gte": 2025}}, {"level": "beginner"}]},
         "Filter year>=2025 AND level=beginner: recent introductory material only (freshness + audience)"),
    ]
    for q, flt, why in cases:
        print(f"\n{'=' * 100}\nQ: {q}\nFilter: {flt}\n-> {why}")
        results = retr.search(q, mode="hybrid", flt=flt)
        show_results(results)
        if rag:
            out = rag.answer(q, mode="hybrid", flt=flt)
            print(f"\nANSWER:\n{out['answer']}\nSOURCES (from metadata): " + "; ".join(out["sources"]))


def cmd_agent(cfg, a):
    from src.agent import Agent
    from src.retrieval import Retriever
    agent = Agent(cfg, Retriever(cfg))
    questions = [a.question] if a.question else AGENT_DEMO
    for q in questions:
        agent.run(q)
        print("\n" + "=" * 100)


def cmd_chat(cfg, a):
    from src.agent import Agent
    from src.retrieval import Retriever
    agent = Agent(cfg, Retriever(cfg))
    print("Agent ready (tools: knowledge_base_search, sql_query, calculator). Type 'exit' to quit.")
    while True:
        q = input("\nYou> ").strip()
        if q.lower() in ("exit", "quit", ""):
            break
        agent.run(q)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--llm"); p.add_argument("--embed"); p.add_argument("--k", type=int)
    p.add_argument("--chunking", choices=["fixed", "markdown"])
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ingest")
    s = sub.add_parser("ask"); s.add_argument("question")
    s.add_argument("--mode", choices=["semantic", "bm25", "hybrid"])
    s.add_argument("--category"); s.add_argument("--level"); s.add_argument("--min-year", type=int)
    s = sub.add_parser("eval"); s.add_argument("--answers", action="store_true")
    sub.add_parser("compare-chunking")
    s = sub.add_parser("metadata-demo"); s.add_argument("--answers", action="store_true")
    s = sub.add_parser("agent"); s.add_argument("question", nargs="?")
    sub.add_parser("chat")
    a = p.parse_args()
    cfg = load_config(llm_model=a.llm, embedding_model=a.embed, top_k=a.k, chunking=a.chunking)
    {"ingest": cmd_ingest, "ask": cmd_ask, "eval": cmd_eval, "compare-chunking": cmd_compare_chunking,
     "metadata-demo": cmd_metadata_demo, "agent": cmd_agent, "chat": cmd_chat}[a.cmd](cfg, a)


if __name__ == "__main__":
    main()
