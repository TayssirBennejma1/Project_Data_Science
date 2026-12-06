import re

from langchain_chroma import Chroma
from rank_bm25 import BM25Okapi
from langchain_core.documents import Document

from .common import get_embeddings
from .knowledge_base import chunk_documents, load_documents

TOKEN = re.compile(r"[a-z0-9]+(?:[._][a-z0-9]+)*")
STOP = set("a an the of to in on for and or is are be by with as at from that this it its what which how "
           "why when does do can i we you their there between than into each per".split())


def tokenize(text):
    return [t for t in TOKEN.findall(text.lower()) if t not in STOP]


def collection_name(cfg):
    return f"{cfg['collection']}_{cfg['chunking']}"


def build_index(cfg, verbose=True):
    docs = load_documents(cfg["kb_dir"])
    chunks = chunk_documents(docs, cfg)
    store = Chroma(collection_name=collection_name(cfg), embedding_function=get_embeddings(cfg),
                   persist_directory=cfg["chroma_dir"], collection_metadata={"hnsw:space": "cosine"})
    store.delete_collection()
    store = Chroma(collection_name=collection_name(cfg), embedding_function=get_embeddings(cfg),
                   persist_directory=cfg["chroma_dir"], collection_metadata={"hnsw:space": "cosine"})
    store.add_documents(chunks, ids=[c.metadata["chunk_id"] for c in chunks])
    if verbose:
        lens = [len(c.page_content) for c in chunks]
        print(f"Loaded {len(docs)} documents -> {len(chunks)} chunks "
              f"(strategy={cfg['chunking']}, size={cfg['chunk_size']}, overlap={cfg['chunk_overlap']}, "
              f"avg {sum(lens) / len(lens):.0f} chars)")
        print(f"Embedded with '{cfg['embedding_model']}' and stored in ChromaDB "
              f"collection '{collection_name(cfg)}' at {cfg['chroma_dir']}")
    return store


def match_filter(meta, flt):
    if not flt:
        return True
    for key, cond in flt.items():
        if key == "$and":
            if not all(match_filter(meta, c) for c in cond):
                return False
        elif key == "$or":
            if not any(match_filter(meta, c) for c in cond):
                return False
        else:
            val = meta.get(key)
            if not isinstance(cond, dict):
                cond = {"$eq": cond}
            for op, ref in cond.items():
                ok = {"$eq": lambda: val == ref, "$ne": lambda: val != ref,
                      "$gt": lambda: val is not None and val > ref, "$gte": lambda: val is not None and val >= ref,
                      "$lt": lambda: val is not None and val < ref, "$lte": lambda: val is not None and val <= ref,
                      "$in": lambda: val in ref, "$nin": lambda: val not in ref}[op]()
                if not ok:
                    return False
    return True


class Retriever:
    def __init__(self, cfg):
        self.cfg = cfg
        self.store = Chroma(collection_name=collection_name(cfg), embedding_function=get_embeddings(cfg),
                            persist_directory=cfg["chroma_dir"], collection_metadata={"hnsw:space": "cosine"})
        data = self.store.get()
        if not data["ids"]:
            raise RuntimeError("The vector store is empty: run `python main.py ingest` first.")
        self.chunks = [Document(page_content=t, metadata=m) for t, m in zip(data["documents"], data["metadatas"])]
        self.bm25 = BM25Okapi([tokenize(c.metadata.get("title", "") + " " + c.page_content) for c in self.chunks])

    def semantic(self, query, k, flt=None):
        res = self.store.similarity_search_with_score(query, k=k, filter=flt or None)
        return [(d, 1 - dist) for d, dist in res]

    def keyword(self, query, k, flt=None):
        scores = self.bm25.get_scores(tokenize(query))
        idx = [i for i in sorted(range(len(scores)), key=lambda i: -scores[i])
               if scores[i] > 0 and match_filter(self.chunks[i].metadata, flt)]
        return [(self.chunks[i], float(scores[i])) for i in idx[:k]]

    def hybrid(self, query, k, flt=None):
        c, rk = self.cfg["candidates"], self.cfg["rrf_k"]
        fused, by_id = {}, {}
        for weight, results in ((self.cfg["hybrid_weight_semantic"], self.semantic(query, c, flt)),
                                (self.cfg["hybrid_weight_bm25"], self.keyword(query, c, flt))):
            for rank, (doc, _) in enumerate(results, 1):
                cid = doc.metadata["chunk_id"]
                by_id[cid] = doc
                fused[cid] = fused.get(cid, 0.0) + weight / (rk + rank)
        best = sorted(fused, key=lambda i: -fused[i])[:k]
        return [(by_id[i], fused[i]) for i in best]

    def search(self, query, k=None, mode=None, flt=None):
        k, mode = k or self.cfg["top_k"], mode or self.cfg["retrieval_mode"]
        return {"semantic": self.semantic, "bm25": self.keyword, "hybrid": self.hybrid}[mode](query, k, flt)
