import os

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_config(path=None, **overrides):
    with open(path or os.path.join(ROOT, "config.yaml"), encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg.update({k: v for k, v in overrides.items() if v is not None})
    for key in ("kb_dir", "chroma_dir", "sqlite_db"):
        if not os.path.isabs(cfg[key]):
            cfg[key] = os.path.join(ROOT, cfg[key])
    return cfg


def get_embeddings(cfg):
    from langchain_ollama import OllamaEmbeddings
    return OllamaEmbeddings(model=cfg["embedding_model"], base_url=cfg["ollama_base_url"])


def get_llm(cfg):
    from langchain_ollama import ChatOllama
    return ChatOllama(model=cfg["llm_model"], temperature=cfg["temperature"], base_url=cfg["ollama_base_url"])
