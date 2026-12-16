"""Language model adapter for any LangChain chat model."""

import logging
import time
from collections.abc import AsyncIterator

from langchain_core.exceptions import ModelRateLimitError
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from app.core.exceptions import LanguageModelError, LanguageModelLimitError

logger = logging.getLogger(__name__)


class ChatLanguageModel:
    """Generates text with a LangChain chat model, such as Gemini or Ollama."""

    def __init__(self, client: BaseChatModel) -> None:
        """Wrap a configured chat model."""
        self._client = client

    async def generate(self, instructions: str, prompt: str) -> str:
        """Generate a complete reply.

        Args:
            instructions: System message that sets the rules for the reply.
            prompt: User message.

        Raises:
            LanguageModelError: If the request fails or the reply has no text.
        """
        logger.debug("Calling the language model, prompt=%d characters", len(prompt))
        started = time.perf_counter()
        try:
            message = await self._client.ainvoke([SystemMessage(instructions), HumanMessage(prompt)])
        except Exception as exc:
            raise _to_error(exc) from exc
        text = message.text.strip()
        if not text:
            raise LanguageModelError("The model returned an empty reply")
        logger.info("Language model replied in %.1fs with %d characters", time.perf_counter() - started, len(text))
        return text

    async def stream(self, instructions: str, prompt: str) -> AsyncIterator[str]:
        """Generate a reply and yield its text as it arrives.

        Args:
            instructions: System message that sets the rules for the reply.
            prompt: User message.

        Raises:
            LanguageModelError: If the request fails, even partway through, or the
                reply has no text.
        """
        logger.debug("Streaming from the language model, prompt=%d characters", len(prompt))
        started = time.perf_counter()
        length = 0
        try:
            async for chunk in self._client.astream([SystemMessage(instructions), HumanMessage(prompt)]):
                text = str(chunk.text)
                if not text:
                    continue
                if not length:
                    logger.info("Language model started replying after %.1fs", time.perf_counter() - started)
                length += len(text)
                yield text
        except Exception as exc:
            raise _to_error(exc) from exc
        if not length:
            raise LanguageModelError("The model returned an empty reply")
        logger.info("Language model finished in %.1fs with %d characters", time.perf_counter() - started, length)


def _to_error(exc: Exception) -> LanguageModelError:
    """Convert a provider's exception to an application error."""
    error_type = LanguageModelLimitError if isinstance(exc, ModelRateLimitError) else LanguageModelError
    return error_type(f"{type(exc).__name__}: {exc}")
