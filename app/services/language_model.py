"""Language model adapter for any LangChain chat model."""

import logging
import time

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from app.core.exceptions import LanguageModelError

logger = logging.getLogger(__name__)


class ChatLanguageModel:
    """Generates text with a LangChain chat model, such as Gemini or Ollama."""

    def __init__(self, client: BaseChatModel) -> None:
        """Wrap a configured chat model."""
        self._client = client

    def generate(self, instructions: str, prompt: str) -> str:
        """Generate a reply.

        Args:
            instructions: System message that sets the rules for the reply.
            prompt: User message.

        Raises:
            LanguageModelError: If the request fails or the reply has no text.
        """
        logger.debug("Calling the language model, prompt=%d characters", len(prompt))
        started = time.perf_counter()
        try:
            text = self._client.invoke([SystemMessage(instructions), HumanMessage(prompt)]).text.strip()
        except Exception as exc:
            raise LanguageModelError(f"{type(exc).__name__}: {exc}") from exc
        if not text:
            raise LanguageModelError("The model returned an empty reply")
        logger.info("Language model replied in %.1fs with %d characters", time.perf_counter() - started, len(text))
        return text
