"""Shared RAG helpers: index documents into Chroma and answer with a local Ollama LLM.

Setup (once):
    install Ollama from https://ollama.com
    ollama pull nomic-embed-text
    ollama pull llama3.2:3b        # or a bigger model if your GPU has more memory
"""
import os

import chromadb
import ollama

HERE = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.path.join(HERE, "chroma_db")
EMBED_MODEL = os.environ.get("NGN_EMBED_MODEL", "nomic-embed-text")
CHAT_MODEL = os.environ.get("NGN_CHAT_MODEL", "llama3.2:3b")

SYSTEM = (
    "You are a 5G network operations assistant for a student testbed (Open5GS core, srsRAN gNB, srsUE). "
    "Answer in simple English. Use ONLY the provided context and alert data; if they do not contain the answer, "
    "say you are not sure. Cite sources as [source: file]. You only SUGGEST actions; a human decides."
)


def collection():
    client = chromadb.PersistentClient(path=DB_DIR)
    return client.get_or_create_collection("ngn_docs")


def embed(texts):
    return ollama.embed(model=EMBED_MODEL, input=texts)["embeddings"]


def retrieve(question, k=5):
    col = collection()
    if col.count() == 0:
        return []
    res = col.query(query_embeddings=embed([question]), n_results=min(k, col.count()))
    return [{"text": d, "source": m["source"]} for d, m in zip(res["documents"][0], res["metadatas"][0])]


def answer(question, extra_context="", use_rag=True, k=5):
    chunks = retrieve(question, k) if use_rag else []
    ctx = "\n\n".join(f"[source: {c['source']}]\n{c['text']}" for c in chunks)
    prompt = f"Context documents:\n{ctx or '(none)'}\n\nAlert / log data:\n{extra_context or '(none)'}\n\nQuestion: {question}"
    r = ollama.chat(model=CHAT_MODEL, messages=[{"role": "system", "content": SYSTEM},
                                                {"role": "user", "content": prompt}])
    return r["message"]["content"], [c["source"] for c in chunks]
