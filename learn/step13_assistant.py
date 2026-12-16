import json
import numpy as np, requests
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

MODEL = "qwen2.5:1.5b"
OLLAMA = "http://localhost:11434/api/generate"

idx = json.load(open("learn/rag_index.json"))
chunks, sources = idx["chunks"], idx["sources"]
vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=1, max_df=0.8)
M = vec.fit_transform(chunks)
print(f"index: {len(chunks)} chunks\n")

def retrieve(q, k=4):
    s = cosine_similarity(vec.transform([q]), M)[0]
    top = [i for i in np.argsort(s)[::-1][:k] if s[i] > 0.02]
    return [(sources[i], round(float(s[i]), 3), chunks[i]) for i in top]

def ask_llm(prompt):
    r = requests.post(OLLAMA, json={"model": MODEL, "prompt": prompt, "stream": False,
                                    "options": {"temperature": 0.2}}, timeout=300)
    return r.json()["response"].strip()

def answer(question, use_rag=True):
    if not use_rag:
        return ask_llm(f"Answer in 3 sentences.\n\nQuestion: {question}"), []
    hits = retrieve(question)
    if not hits:
        return "Nothing relevant in the documents.", []
    context = "\n\n".join(f"[{i+1}] {t}" for i, (_, _, t) in enumerate(hits))
    prompt = ("You are a 5G core network security assistant. Answer ONLY from the "
              "passages below. If they do not contain the answer, say so plainly. "
              "Cite the passage numbers you used, like [1].\n\n"
              f"PASSAGES:\n{context}\n\nQUESTION: {question}\n\nANSWER (3 sentences max):")
    return ask_llm(prompt), hits

QUESTIONS = [
    "Which 5G network functions does the N4 interface connect?",
    "What does a PFCP Session Deletion attack do to subscribers?",
    "How was this dataset captured and with what software?",
]
for q in QUESTIONS:
    print("=" * 72)
    print("Q:", q)
    a_rag, hits = answer(q, True)
    a_raw, _ = answer(q, False)
    print("\n  WITH RAG:\n   ", a_rag.replace("\n", "\n    "))
    print("    sources:", ", ".join(s for s, _, _ in hits))
    print("\n  WITHOUT RAG (model alone):\n   ", a_raw.replace("\n", "\n    "))
    print()

try:
    alerts = json.load(open("results/alerts.json"))
except Exception:
    alerts = []
if alerts:
    a = alerts[0]
    print("=" * 72)
    print("EXPLAINING A REAL ALERT FROM OUR DETECTOR")
    print(json.dumps({k: a[k] for k in ("time", "interface", "detector",
                                        "type", "confidence")}, indent=2))
    q = (f"A {a['detector']} detector flagged {a['type']} on the {a['interface']} "
         f"interface with confidence {a['confidence']}. Explain what is happening "
         "and what an operator should check.")
    out, hits = answer(q, True)
    print("\n" + out)
    print("\nsources:", ", ".join(s for s, _, _ in hits))