"""Reads every PDF / .md / .txt in assistant/docs/, splits it into chunks, embeds and stores them in Chroma.

Usage: python assistant/build_index.py
Run again whenever you add documents (it rebuilds the index).
"""
import glob
import os
import sys

from pypdf import PdfReader

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rag  # noqa: E402

CHUNK_WORDS, OVERLAP = 400, 60


def read(path):
    if path.lower().endswith(".pdf"):
        return "\n".join(p.extract_text() or "" for p in PdfReader(path).pages)
    return open(path, encoding="utf-8", errors="ignore").read()


def chunks(text):
    words = text.split()
    step = CHUNK_WORDS - OVERLAP
    for i in range(0, max(len(words), 1), step):
        piece = " ".join(words[i:i + CHUNK_WORDS])
        if len(piece) > 50:
            yield piece


def main():
    docs = sorted(glob.glob(os.path.join(rag.HERE, "docs", "**", "*.*"), recursive=True))
    docs = [d for d in docs if d.lower().endswith((".pdf", ".md", ".txt"))]
    import chromadb
    client = chromadb.PersistentClient(path=rag.DB_DIR)
    try:
        client.delete_collection("ngn_docs")
    except Exception:
        pass
    col = client.get_or_create_collection("ngn_docs")
    n = 0
    for path in docs:
        name = os.path.relpath(path, os.path.join(rag.HERE, "docs"))
        parts = list(chunks(read(path)))
        for b in range(0, len(parts), 32):
            batch = parts[b:b + 32]
            col.add(ids=[f"{name}-{b + i}" for i in range(len(batch))], documents=batch,
                    embeddings=rag.embed(batch), metadatas=[{"source": name}] * len(batch))
        n += len(parts)
        print(f"{name}: {len(parts)} chunks")
    print(f"Indexed {n} chunks from {len(docs)} documents into {rag.DB_DIR}")


if __name__ == "__main__":
    main()
