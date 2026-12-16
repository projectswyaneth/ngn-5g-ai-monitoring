import glob, json, os, re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DOCS = "learn/docs"
CHUNK, OVERLAP = 900, 150        # characters per chunk, and how much they overlap

def read_pdf(path):
    from pypdf import PdfReader
    out = []
    for page in PdfReader(path).pages:
        try: out.append(page.extract_text() or "")
        except Exception: pass
    return "\n".join(out)

def read_any(path):
    if path.lower().endswith(".pdf"):
        return read_pdf(path)
    return open(path, encoding="utf-8", errors="ignore").read()

# ---- 1. load every document ------------------------------------------------
chunks, sources = [], []
paths = sorted(glob.glob(f"{DOCS}/*"))
if not paths:
    raise SystemExit(f"Put documents in {DOCS} first")

for p in paths:
    text = read_any(p)
    text = re.sub(r"\s+", " ", text).strip()     # squash whitespace
    name = os.path.basename(p)
    # split into overlapping chunks so an answer is never cut in half
    for i in range(0, len(text), CHUNK - OVERLAP):
        piece = text[i:i + CHUNK]
        if len(piece) > 200:
            chunks.append(piece)
            sources.append(f"{name}#{i//(CHUNK-OVERLAP)}")
    print(f"  {name:55} {len(text):>8} chars")

print(f"\n{len(chunks)} chunks from {len(paths)} documents")

# ---- 2. build the index ----------------------------------------------------
vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=1, max_df=0.8)
M = vec.fit_transform(chunks)
print("vocabulary:", len(vec.vocabulary_))

def retrieve(question, k=4):
    q = vec.transform([question])
    scores = cosine_similarity(q, M)[0]
    top = np.argsort(scores)[::-1][:k]
    return [(sources[i], round(float(scores[i]), 3), chunks[i]) for i in top if scores[i] > 0]

# ---- 3. try it -------------------------------------------------------------
for q in ["What is a PFCP Session Deletion Request?",
          "What is the N4 interface between SMF and UPF?",
          "What security threats affect the 5G core control plane?"]:
    print("\n" + "=" * 70)
    print("Q:", q)
    for src, score, text in retrieve(q, 2):
        print(f"\n  [{src}]  score {score}")
        print("  " + text[:300].strip() + "...")

json.dump({"chunks": chunks, "sources": sources},
          open("learn/rag_index.json", "w"))
print("\nSaved learn/rag_index.json")