import logging
import asyncio
from typing import List, Optional

try:
    from openai import AsyncOpenAI, RateLimitError, APIError
except Exception:
    # Fallback for older client import style
    import openai  # type: ignore
    AsyncOpenAI = None  # type: ignore
    RateLimitError = Exception  # type: ignore
    APIError = Exception  # type: ignore

from app.config import settings


logger = logging.getLogger(__name__)


class EmbeddingsService:
    """Service for generating text embeddings using OpenAI."""

    def __init__(self):
        self.model = "text-embedding-3-small"
        if AsyncOpenAI:
            self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        else:
            openai.api_key = settings.openai_api_key  # type: ignore
            self.client = None

    async def embed_text(self, text: str, max_retries: int = 3) -> Optional[List[float]]:
        """Generate embeddings for the provided text with retry logic.

        Args:
            text: Text to embed
            max_retries: Maximum number of retry attempts
            
        Returns:
            The embedding vector or None on failure.
        """
        if not text:
            logger.warning("EmbeddingsService.embed_text called with empty text")
            return None

        for attempt in range(max_retries + 1):
            try:
                if AsyncOpenAI:
                    response = await self.client.embeddings.create(  # type: ignore
                        model=self.model,
                        input=text,
                    )
                    vector = response.data[0].embedding  # type: ignore
                else:
                    # Synchronous fallback
                    response = openai.Embeddings.create(  # type: ignore
                        model=self.model,
                        input=text,
                    )
                    vector = response["data"][0]["embedding"]  # type: ignore

                logger.info(
                    f"Generated embedding: dim={len(vector)} model={self.model} text_len={len(text)} attempt={attempt+1}"
                )
                return vector
                
            except RateLimitError as e:
                if attempt < max_retries:
                    wait_time = (2 ** attempt) + 1  # Exponential backoff: 2, 5, 9 seconds
                    logger.warning(
                        f"Rate limit hit on attempt {attempt+1}/{max_retries+1}. "
                        f"Waiting {wait_time}s before retry. Error: {e}"
                    )
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"Rate limit exceeded after {max_retries+1} attempts: {e}")
                    return None
                    
            except APIError as e:
                if attempt < max_retries and "rate" in str(e).lower():
                    wait_time = (2 ** attempt) + 1
                    logger.warning(
                        f"API error (possibly rate limit) on attempt {attempt+1}/{max_retries+1}. "
                        f"Waiting {wait_time}s before retry. Error: {e}"
                    )
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"API error after {attempt+1} attempts: {e}")
                    return None
                    
            except Exception as e:
                logger.error(f"Failed to generate embeddings on attempt {attempt+1}: {e}")
                if attempt >= max_retries:
                    return None
                await asyncio.sleep(1)  # Brief pause before retry

        return None


# Global embeddings service instance
# embeddings_service = EmbeddingsService()
embeddings_service = None  # Temporarily disabled due to initialization issue


