from langchain_core.messages import HumanMessage, SystemMessage

from .common import get_llm

SYSTEM = (
    "You are an assistant for a Big Data / Industry 4.0 engineering course. "
    "Answer the question using ONLY the context passages below. "
    "Cite the passages you used with their id in square brackets, e.g. [KB04]. "
    "If the answer is not in the context, say \"I don't know based on the knowledge base.\" "
    "Be concise (at most 6 sentences)."
)


def format_context(results):
    blocks = []
    for doc, _ in results:
        m = doc.metadata
        blocks.append(f"[{m['doc_id']}] {m['title']} (category: {m['category']}, year: {m['year']}, "
                      f"source: {m['source']})\n{doc.page_content}")
    return "\n\n---\n\n".join(blocks)


class RAG:
    def __init__(self, cfg, retriever):
        self.cfg, self.retriever, self.llm = cfg, retriever, get_llm(cfg)

    def answer(self, question, mode=None, flt=None, k=None):
        results = self.retriever.search(question, k=k, mode=mode, flt=flt)
        if not results:
            return {"answer": "No document matches this query/filter.", "sources": [], "results": []}
        msgs = [SystemMessage(SYSTEM),
                HumanMessage(f"Context:\n{format_context(results)}\n\nQuestion: {question}")]
        reply = self.llm.invoke(msgs).content
        sources = []
        for doc, _ in results:
            m = doc.metadata
            s = f"{m['doc_id']} - {m['title']} ({m['source']}, {m['year']})"
            if s not in sources:
                sources.append(s)
        return {"answer": reply, "sources": sources, "results": results}
