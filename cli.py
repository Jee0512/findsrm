"""Quick terminal chat:  python cli.py"""
from src.pipeline import RAG

rag = RAG()
print("Ask about SRMIST MCA regulations or academic calendar. Type 'quit' to exit.")
while True:
    try:
        q = input("\n? ").strip()
    except EOFError:
        break
    if not q or q in ("quit", "exit"):
        if q in ("quit", "exit"):
            break
        continue
    out = rag.ask(q)
    print("->", out["answer"])
    if out["sources"]:
        refs = [f"{s['title']} (p.{s['page']}, {s['chunk_id']})" for s in out["sources"]]
        print("   sources:", "; ".join(refs))
