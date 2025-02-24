"""Graph nodes: plan → (search × N) → write."""

from __future__ import annotations

from typing import Any

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from .search import fetch_page_text, search_web
from .state import ResearchState

CHAT_MODEL = "claude-haiku-4-5-20251001"


def _llm(temperature: float = 0) -> ChatAnthropic:
    return ChatAnthropic(model=CHAT_MODEL, temperature=temperature)


def _text(content: Any) -> str:
    """Normalize an Anthropic response's content to a plain string."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict):
                parts.append(block.get("text", ""))
            else:
                parts.append(str(block))
        return "".join(parts)
    return str(content)


def plan_node(state: ResearchState) -> dict:
    topic = state["topic"]
    sys_msg = (
        "You design tight research plans. Given a topic, list 4-6 specific, "
        "non-overlapping sub-questions whose answers together would explain the "
        "topic. Output one question per line. No numbering, no commentary."
    )
    msg = _llm(temperature=0.2).invoke(
        [SystemMessage(sys_msg), HumanMessage(f"Topic: {topic}")]
    )
    questions = [
        line.strip(" -•\t")
        for line in _text(msg.content).splitlines()
        if line.strip()
    ][:6]
    return {"plan": questions, "iteration": 0}


def search_node(state: ResearchState) -> dict:
    plan = state.get("plan", [])
    iteration = state.get("iteration", 0)
    if iteration >= len(plan):
        return {"iteration": iteration}
    query = plan[iteration]
    results = search_web(query, max_results=5)
    pages = []
    for r in results[:3]:
        url = r.get("href") or r.get("link")
        text = fetch_page_text(url) or r.get("body", "")
        pages.append({"url": url, "title": r.get("title", ""), "text": text})

    block = "\n\n".join(
        f"[{i + 1}] {p['title']}\n{p['url']}\n{p['text']}"
        for i, p in enumerate(pages)
    )
    sys_msg = (
        "You summarize search results into concise findings. "
        "Cite sources by their bracket number, e.g. [1]. Do not invent facts."
    )
    user = (
        f"Sub-question: {query}\n\n"
        f"Sources:\n{block}\n\n"
        "Write 4-8 sentences answering the sub-question, citing [n] inline."
    )
    msg = _llm(temperature=0).invoke([SystemMessage(sys_msg), HumanMessage(user)])
    finding = {
        "query": query,
        "summary": _text(msg.content),
        "sources": [p["url"] for p in pages if p["url"]],
    }
    return {"findings": [finding], "iteration": iteration + 1}


def should_continue(state: ResearchState) -> str:
    iteration = state.get("iteration", 0)
    plan = state.get("plan", [])
    max_iterations = state.get("max_iterations", 6)
    if iteration >= len(plan) or iteration >= max_iterations:
        return "write"
    return "search"


def write_node(state: ResearchState) -> dict:
    topic = state["topic"]
    findings = state.get("findings", [])

    blocks: list[str] = []
    all_sources: list[str] = []
    seen: set[str] = set()
    for f in findings:
        blocks.append(f"### {f['query']}\n{f['summary']}")
        for src in f["sources"]:
            if src and src not in seen:
                seen.add(src)
                all_sources.append(src)
    notes = "\n\n".join(blocks)
    src_lines = "\n".join(f"[{i + 1}] {url}" for i, url in enumerate(all_sources))

    sys_msg = (
        "You write clear, well-organized research reports in markdown. "
        "Use only the supplied notes. Do not invent facts. "
        "Where notes cite [n], renumber to match the supplied source list. "
        "End with a 'Sources' section that lists every URL used."
    )
    user = (
        f"Topic: {topic}\n\n"
        f"Source numbering:\n{src_lines}\n\n"
        f"Notes:\n{notes}\n\n"
        "Write the final report. Start with a `# title`, include a brief "
        "Introduction, thematic sections (synthesize across sub-questions — "
        "don't just list them), a short Conclusion, and a Sources section."
    )
    msg = _llm(temperature=0.3).invoke([SystemMessage(sys_msg), HumanMessage(user)])
    return {"report": _text(msg.content)}
