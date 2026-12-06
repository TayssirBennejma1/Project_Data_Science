import glob
import os
import re

import yaml
from langchain_core.documents import Document
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

FRONT_MATTER = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.S)


def load_documents(kb_dir):
    docs = []
    for path in sorted(glob.glob(os.path.join(kb_dir, "*.md"))):
        with open(path, encoding="utf-8") as f:
            raw = f.read()
        m = FRONT_MATTER.match(raw)
        if not m:
            raise ValueError(f"{path}: missing YAML front matter")
        meta = yaml.safe_load(m.group(1))
        meta = {k: (", ".join(map(str, v)) if isinstance(v, list) else v) for k, v in meta.items()}
        meta["file"] = os.path.basename(path)
        docs.append(Document(page_content=m.group(2).strip(), metadata=meta))
    return docs


def chunk_documents(docs, cfg):
    size, overlap = cfg["chunk_size"], cfg["chunk_overlap"]
    splitter = RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=overlap,
                                              separators=["\n\n", "\n", ". ", " ", ""])
    chunks = []
    for doc in docs:
        if cfg["chunking"] == "fixed":
            pieces = [(None, t) for t in splitter.split_text(doc.page_content)]
        else:
            md = MarkdownHeaderTextSplitter([("#", "h1"), ("##", "h2")], strip_headers=True)
            pieces = []
            for sec in md.split_text(doc.page_content):
                section = sec.metadata.get("h2") or sec.metadata.get("h1") or ""
                for t in splitter.split_text(sec.page_content):
                    pieces.append((section, t))
        for i, (section, text) in enumerate(pieces):
            meta = dict(doc.metadata, chunk_id=f"{doc.metadata['doc_id']}-{i:02d}", chunk_index=i)
            if section is not None:
                meta["section"] = section
                text = f"[{doc.metadata['title']} > {section}]\n{text}"
            chunks.append(Document(page_content=text, metadata=meta))
    return chunks
