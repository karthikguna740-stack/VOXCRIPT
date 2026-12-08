import os
from pathlib import Path
from crewai.tools import tool


def _load_corpus(knowledge_dir: str) -> list[tuple[str, str]]:
    base = Path(knowledge_dir)
    if not base.exists():
        return []
    docs: list[tuple[str, str]] = []
    for path in sorted(base.rglob("*")):
        if path.is_file() and path.suffix.lower() in {".txt", ".md", ".csv"}:
            try:
                content = path.read_text(encoding="utf-8", errors="ignore")
                docs.append((path.name, content))
            except OSError:
                continue
    return docs


@tool("AgenticRAGLookup")
def agentic_rag_lookup(query: str) -> str:
    """Search local reference notes, glossaries, and terminology guidelines for context matching the query."""
    knowledge_dir = os.getenv("KNOWLEDGE_DIR", "knowledge_base")
    corpus = _load_corpus(knowledge_dir)
    if not corpus:
        return "No local reference documents found in knowledge_base/. Proceed using the transcript directly."

    terms = [t.lower() for t in query.split() if len(t) > 2]
    scored: list[tuple[int, str, str]] = []

    for fname, text in corpus:
        chunks = [c.strip() for c in text.split("\n\n") if c.strip()]
        for chunk in chunks:
            low = chunk.lower()
            score = sum(low.count(term) for term in terms)
            if score > 0:
                scored.append((score, fname, chunk))

    scored.sort(key=lambda x: x[0], reverse=True)
    top_matches = scored[:4]

    if not top_matches:
        return "No matching reference passages found for this query."

    formatted = [f"[{fname} | score={score}]\n{chunk}" for score, fname, chunk in top_matches]
    return "\n\n---\n\n".join(formatted)