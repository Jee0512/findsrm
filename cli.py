"""Quick terminal chat:  python cli.py"""
from src.pipeline import RAG

rag = RAG()
print("Ask about attendance, exams, grading, project, fees, leave. Type 'quit' to exit.")
while (q := input("\n? ").strip()) not in ("quit", "exit"):
    out = rag.ask(q)
    print("->", out["answer"])
    if out["sources"]:
        print("   sources:", ", ".join(out["sources"]))
