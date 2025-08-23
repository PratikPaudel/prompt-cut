import logging
import asyncio
from typing import List, Optional
import numpy as np

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    SentenceTransformer = None

logger = logging.getLogger(__name__)


class LocalEmbeddingsService:
    """Local embeddings service using sentence-transformers."""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize local embeddings service.
        
        Args:
            model_name: HuggingFace model name. Options:
                - "all-MiniLM-L6-v2" (384 dims, fast)
                - "all-mpnet-base-v2" (768 dims, better quality)
                - "multi-qa-mpnet-base-dot-v1" (768 dims, Q&A optimized)
        """
        self.model_name = model_name
        self.model = None
        self.dimensions = 384 if "MiniLM" in model_name else 768
        
    async def initialize(self):
        """Initialize the model (download if needed)."""
        if SentenceTransformer is None:
            raise ImportError("sentence-transformers not installed. Run: pip install sentence-transformers")
        
        if self.model is None:
            logger.info(f"Loading local embedding model: {self.model_name}")
            # Load model in thread to avoid blocking
            loop = asyncio.get_event_loop()
            self.model = await loop.run_in_executor(
                None, SentenceTransformer, self.model_name
            )
            logger.info(f"Local embedding model loaded successfully ({self.dimensions} dimensions)")
    
    async def embed_text(self, text: str) -> Optional[List[float]]:
        """
        Generate embeddings for text using local model.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector as list of floats
        """
        if not text:
            logger.warning("LocalEmbeddingsService.embed_text called with empty text")
            return None
        
        try:
            # Initialize model if needed
            if self.model is None:
                await self.initialize()
            
            # Generate embedding in thread to avoid blocking
            loop = asyncio.get_event_loop()
            embedding = await loop.run_in_executor(
                None, self._encode_text, text
            )
            
            logger.info(f"Generated local embedding: dim={len(embedding)} text_len={len(text)}")
            return embedding.tolist()
            
        except Exception as e:
            logger.error(f"Failed to generate local embedding: {e}")
            return None
    
    def _encode_text(self, text: str) -> np.ndarray:
        """Encode text using the model (blocking operation)."""
        return self.model.encode([text], convert_to_numpy=True)[0]
    
    async def embed_batch(self, texts: List[str]) -> List[Optional[List[float]]]:
        """
        Generate embeddings for multiple texts efficiently.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        if not texts:
            return []
        
        try:
            if self.model is None:
                await self.initialize()
            
            # Process batch in thread
            loop = asyncio.get_event_loop()
            embeddings = await loop.run_in_executor(
                None, self._encode_batch, texts
            )
            
            logger.info(f"Generated {len(embeddings)} local embeddings in batch")
            return [emb.tolist() for emb in embeddings]
            
        except Exception as e:
            logger.error(f"Failed to generate batch embeddings: {e}")
            return [None] * len(texts)
    
    def _encode_batch(self, texts: List[str]) -> np.ndarray:
        """Encode multiple texts using the model (blocking operation)."""
        return self.model.encode(texts, convert_to_numpy=True)


# Global local embeddings service instance
local_embeddings_service = LocalEmbeddingsService()
