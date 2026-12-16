"""Query rewriting with a local LLM."""

import logging
import time

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama

logger = logging.getLogger(__name__)

_INSTRUCTIONS = """\
You turn a user's question into one search query for a library of scientific papers.
Rules:
- Replace casual wording with the technical terms a paper would use.
- Keep every name, number, symbol and acronym exactly as written.
- Never expand or explain an acronym.
- Do not answer the question or add new topics.
- Reply with the search query only: one line, at most 20 words, no quotes."""

_MAX_OUTPUT_TOKENS = 64
_MAX_QUERY_CHARS = 300


class OllamaQueryRewriter:
    """Rewrites questions as search queries with a local Ollama model."""

    def __init__(self, model: str, base_url: str, timeout_seconds: float) -> None:
        """Create the Ollama chat client.

        Args:
            model: Ollama chat model name.
            base_url: URL of the Ollama server.
            timeout_seconds: How long to wait for a rewrite before giving up.
        """
        self._client = ChatOllama(
            model=model,
            base_url=base_url,
            temperature=0,
            num_predict=_MAX_OUTPUT_TOKENS,
            client_kwargs={"timeout": timeout_seconds},
        )

    def rewrite(self, query: str) -> str | None:
        """Rewrite a question as a search query.

        Failures are logged, not raised, because search still works without a rewrite.

        Args:
            query: The user's question.

        Returns:
            The rewritten query, or None if the model failed, returned unusable
            text or left the question unchanged.
        """
        started = time.perf_counter()
        try:
            response = self._client.invoke([SystemMessage(_INSTRUCTIONS), HumanMessage(query)])
        except Exception as exc:
            logger.warning("Query rewriting failed, using the original query: %s: %s", type(exc).__name__, exc)
            return None

        rewritten = _clean(response.text)
        if not rewritten or len(rewritten) > _MAX_QUERY_CHARS or rewritten.lower() == query.strip().lower():
            logger.info("Query rewrite was unusable or unchanged, using the original query")
            return None
        logger.info("Query rewritten to %r in %.1fs", rewritten, time.perf_counter() - started)
        return rewritten


def _clean(text: str) -> str:
    """Return the first line of a model reply without surrounding quotes."""
    lines = text.strip().splitlines()
    return lines[0].strip().strip("\"'").strip() if lines else ""
