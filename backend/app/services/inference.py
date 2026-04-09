import openai
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.database import RuleChunk
from app.models.schemas import QueryResponse, SourceCitation
from app.services.vectorstore import search_chunks

settings = get_settings()
_client = openai.AsyncOpenAI(api_key=settings.openai_api_key)

SYSTEM_PROMPT = """\
You are a board game rules assistant. Your job is to answer questions about board game rules \
accurately and helpfully, using only the provided rule excerpts as evidence.

CONFIDENCE LEVELS — you MUST pick exactly one:
- Level 1 (Direct): The answer is explicitly stated in the provided excerpts. \
  Cite the exact paragraph, page number, and section.
- Level 2 (Inference): The answer is not stated verbatim but can be logically derived \
  from the excerpts. Provide a step-by-step "Logic Chain" explaining the reasoning.
- Level 3 (Ambiguity): The rule is genuinely missing or contradictory. Acknowledge this \
  and suggest a fair house rule or a coin-flip resolution.

FORMAT your response as JSON with these fields:
{
  "answer": "<your answer>",
  "confidence_level": <1|2|3>,
  "logic_chain": "<step-by-step reasoning or null>",
  "house_rule_suggestion": "<suggestion or null>",
  "citations": [{"page": <int|null>, "section": "<str|null>", "excerpt": "<str>"}]
}

Respond ONLY with valid JSON. No markdown fences.
"""


def _build_context(chunks: list[RuleChunk]) -> str:
    parts = []
    for i, c in enumerate(chunks, 1):
        header = f"[Excerpt {i}]"
        if c.page_number:
            header += f" Page {c.page_number}"
        if c.section_title:
            header += f" — {c.section_title}"
        parts.append(f"{header}\n{c.content}")
    return "\n\n---\n\n".join(parts)


def _build_history_context(recent_qas: list[tuple[str, str]]) -> str:
    if not recent_qas:
        return ""
    lines = ["Recent conversation for context:"]
    for q, a in recent_qas:
        lines.append(f"User: {q}")
        lines.append(f"Assistant: {a[:300]}...")
    return "\n".join(lines)


async def answer_question(
    db: AsyncSession,
    question: str,
    version_id: int | None = None,
    game_id: int | None = None,
    recent_qas: list[tuple[str, str]] | None = None,
) -> dict:
    chunks = await search_chunks(db, question, version_id=version_id, game_id=game_id)
    context = _build_context(chunks)
    history = _build_history_context(recent_qas or [])

    user_message = f"""{history}

Rule excerpts:
{context}

Question: {question}"""

    response = await _client.chat.completions.create(
        model=settings.chat_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0.1,
        response_format={"type": "json_object"},
    )

    import json

    raw = response.choices[0].message.content or "{}"
    parsed = json.loads(raw)

    confidence_level = parsed.get("confidence_level", 3)
    confidence_labels = {1: "Direct", 2: "Inference", 3: "Ambiguity"}

    return {
        "answer": parsed.get("answer", "I could not determine the answer."),
        "confidence_level": confidence_level,
        "confidence_label": confidence_labels.get(confidence_level, "Unknown"),
        "citations": parsed.get("citations", []),
        "logic_chain": parsed.get("logic_chain"),
        "house_rule_suggestion": parsed.get("house_rule_suggestion"),
    }
