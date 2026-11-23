"""Extract agent transcripts from the Neon Postgres checkpointer.

Writes two files per thread to transcripts/<thread_id>/:
  - transcript.md   — human-readable markdown
  - data.json        — structured dump of all messages + FinalAnswer + candidates

Usage:  uv run python scripts/extract_transcripts.py
"""

import json
import logging
from pathlib import Path

from langgraph.checkpoint.base import CheckpointTuple

from app.agent.models import FinalAnswer, Restaurant
from app.main import build_checkpointer, build_pool

OUTPUT_DIR = Path("transcripts")

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def extract_threads() -> list[str]:
    """Get every distinct thread_id from the checkpoints table."""
    pool = build_pool()
    with pool.connection() as conn:
        rows = conn.execute("SELECT DISTINCT thread_id FROM checkpoints ORDER BY thread_id").fetchall()
    pool.close()
    thread_ids = [row["thread_id"] for row in rows]
    logger.info("Found %d thread(s) in the database", len(thread_ids))
    return thread_ids


def format_messages_as_markdown(messages: list, final_answer: FinalAnswer | None) -> str:
    """Render an agent thread as readable markdown."""
    lines: list[str] = []
    search_round = 0

    for msg in messages:
        msg_type = type(msg).__name__

        if msg_type == "HumanMessage":
            lines.append("## User Query\n")
            lines.append(msg.content)
            lines.append("")

        elif msg_type == "AIMessage":
            content = getattr(msg, "content", "")
            tool_calls = getattr(msg, "tool_calls", None) or []

            if content and isinstance(content, str) and content.strip():
                lines.append("### Model Thinking\n")
                lines.append(content.strip())
                lines.append("")

            for tc in tool_calls:
                if tc.get("name") == "search_google_places":
                    search_round += 1
                    args = tc.get("args", {})
                    lines.append(f"### Search Round {search_round}\n")
                    lines.append(f"- **Query:** `{args.get('text_query', '?')}`")
                    lines.append(f"- **Location:** `{args.get('location', '?')}`")
                    if args.get("max_price_tier"):
                        lines.append(f"- **Max price tier:** {args.get('max_price_tier')}")
                    if args.get("within_miles"):
                        lines.append(f"- **Within:** {args.get('within_miles')} miles")
                    lines.append("")

        elif msg_type == "ToolMessage":
            content = getattr(msg, "content", "")
            artifact = getattr(msg, "artifact", None) or []
            lines.append(f"### Search Results\n")
            if content and isinstance(content, str):
                lines.append(content.strip())
                lines.append("")
            if artifact:
                lines.append(f"  **Restaurants returned:** {len(artifact)}")
                lines.append("")

    if final_answer:
        lines.append("## Final Answer\n")
        lines.append(f"**Status:** `{final_answer.status}`")
        lines.append(f"**Interpreted query:** {final_answer.interpreted_query}")
        lines.append("")
        if final_answer.assumptions:
            lines.append("**Assumptions:**")
            for a in final_answer.assumptions:
                lines.append(f"- {a}")
            lines.append("")
        if final_answer.picks:
            lines.append("### Ranked Picks\n")
            for i, pick in enumerate(final_answer.picks, 1):
                lines.append(f"**{i}. `{pick.candidate_id}`**")
                lines.append(f"> {pick.reason}")
                if pick.matched:
                    lines.append(f"- Matched: {', '.join(pick.matched)}")
                if pick.caveats:
                    lines.append(f"- Caveats: {', '.join(pick.caveats)}")
                lines.append("")
        else:
            lines.append("*No picks returned.*\n")

    return "\n".join(lines)


def serialize_msg(msg) -> dict:
    """Serialize a LangChain message to a plain dict for JSON output."""
    data = {"type": type(msg).__name__}
    if hasattr(msg, "content"):
        data["content"] = msg.content
    if hasattr(msg, "tool_calls"):
        data["tool_calls"] = getattr(msg, "tool_calls", None)
    if hasattr(msg, "artifact"):
        artifact = getattr(msg, "artifact", None)
        if artifact:
            data["artifact"] = [Restaurant.model_validate(r).model_dump() for r in artifact]
        else:
            data["artifact"] = None
    if hasattr(msg, "name"):
        data["name"] = getattr(msg, "name", None)
    # Include additional useful fields
    if hasattr(msg, "additional_kwargs"):
        data["additional_kwargs"] = getattr(msg, "additional_kwargs", {})
    if hasattr(msg, "response_metadata"):
        data["response_metadata"] = getattr(msg, "response_metadata", {})
    return data


def process_thread(pool, checkpointer, thread_id: str) -> None:
    """Extract and write transcripts for one thread."""
    config = {"configurable": {"thread_id": thread_id}}
    try:
        ct: CheckpointTuple | None = checkpointer.get_tuple(config)
    except Exception:
        logger.exception("Thread %s: failed to deserialize checkpoint", thread_id)
        return

    if ct is None:
        logger.warning("Thread %s: no checkpoint found", thread_id)
        return

    checkpoint = ct.checkpoint
    channel_values = checkpoint.get("channel_values", {})

    messages = channel_values.get("messages", [])
    structured_response = channel_values.get("structured_response")

    if not messages:
        logger.warning("Thread %s: no messages in checkpoint", thread_id)
        return

    # Extract candidates from all ToolMessage artifacts across the thread
    candidates: dict[str, dict] = {}
    for msg in messages:
        if type(msg).__name__ == "ToolMessage":
            artifact = getattr(msg, "artifact", None) or []
            for r in artifact:
                restaurant = Restaurant.model_validate(r)
                if restaurant.id:
                    candidates[restaurant.id] = restaurant.model_dump()

    # Create output
    out_dir = OUTPUT_DIR / thread_id
    out_dir.mkdir(parents=True, exist_ok=True)

    # Markdown transcript
    final_answer = FinalAnswer.model_validate(structured_response) if structured_response else None
    md = format_messages_as_markdown(messages, final_answer)
    (out_dir / "transcript.md").write_text(md)

    # Structured JSON
    data = {
        "thread_id": thread_id,
        "checkpoint_id": checkpoint.get("id"),
        "checkpoint_ts": checkpoint.get("ts"),
        "num_messages": len(messages),
        "final_answer": final_answer.model_dump() if final_answer else None,
        "candidates": candidates,
        "messages": [serialize_msg(m) for m in messages],
    }
    (out_dir / "data.json").write_text(json.dumps(data, indent=2, default=str, ensure_ascii=False))

    num_searches = sum(1 for m in messages if type(m).__name__ == "ToolMessage")
    num_model_calls = sum(
        1 for m in messages if type(m).__name__ == "AIMessage"
    )
    picks_count = len(final_answer.picks) if final_answer else 0
    logger.info(
        "Thread %s: %d msgs (%d model calls, %d searches), %d picks, %d candidates",
        thread_id, len(messages), num_model_calls, num_searches, picks_count, len(candidates),
    )


def main() -> None:
    thread_ids = extract_threads()
    if not thread_ids:
        logger.info("No threads found. Exiting.")
        return

    pool = build_pool()
    checkpointer = build_checkpointer(pool)

    for tid in thread_ids:
        process_thread(pool, checkpointer, tid)

    pool.close()
    logger.info("Done. Transcripts written to %s/", OUTPUT_DIR)


if __name__ == "__main__":
    main()