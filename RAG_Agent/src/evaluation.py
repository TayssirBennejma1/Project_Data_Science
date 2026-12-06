import json
import os

from .common import ROOT


def load_eval_set(path=None):
    with open(path or os.path.join(ROOT, "data", "eval_questions.json"), encoding="utf-8") as f:
        return json.load(f)


def rank_of_first_hit(results, gold):
    for rank, (doc, _) in enumerate(results, 1):
        if doc.metadata["doc_id"] in gold:
            return rank
    return None


def evaluate_retrieval(retriever, questions, modes=("semantic", "bm25", "hybrid"), k=4):
    table = {}
    for mode in modes:
        per_type = {}
        for item in questions:
            r = rank_of_first_hit(retriever.search(item["q"], k=k, mode=mode), item["gold"])
            for t in ("all", item["type"]):
                s = per_type.setdefault(t, {"n": 0, "hit1": 0, "hitk": 0, "mrr": 0.0})
                s["n"] += 1
                s["hit1"] += int(r == 1)
                s["hitk"] += int(r is not None)
                s["mrr"] += (1 / r) if r else 0
        table[mode] = {t: {"Hit@1": s["hit1"] / s["n"], f"Hit@{k}": s["hitk"] / s["n"], "MRR": s["mrr"] / s["n"],
                           "n": s["n"]} for t, s in per_type.items()}
    return table


def print_retrieval_table(table, k):
    print(f"\n{'Mode':<10}{'Questions':<12}{'n':>4}{'Hit@1':>9}{f'Hit@{k}':>9}{'MRR':>8}")
    print("-" * 52)
    for mode, groups in table.items():
        for t in ("all", "keyword", "semantic"):
            if t in groups:
                g = groups[t]
                print(f"{mode:<10}{t:<12}{g['n']:>4}{g['Hit@1']:>9.2f}{g[f'Hit@{k}']:>9.2f}{g['MRR']:>8.3f}")
        print("-" * 52)


def keyword_score(answer, keywords):
    a = answer.lower()
    return sum(kw.lower() in a for kw in keywords) / len(keywords)


def evaluate_answers(rag, questions, modes=("semantic", "hybrid")):
    scores = {m: [] for m in modes}
    for item in questions:
        print(f"\nQ: {item['q']}")
        for mode in modes:
            out = rag.answer(item["q"], mode=mode)
            s = keyword_score(out["answer"], item["keywords"])
            scores[mode].append(s)
            docs = [d.metadata["doc_id"] for d, _ in out["results"]]
            print(f"  [{mode:8s}] relevance={s:.2f} retrieved={docs}\n      {out['answer'][:300].strip()}")
    print("\nMean answer relevance (expected keywords present):")
    for m in modes:
        print(f"  {m:<10}{sum(scores[m]) / len(scores[m]):.2f}")
    return scores
