import logging
from typing import List, Dict, Any
import re

logger = logging.getLogger(__name__)


class SmartChunking:
    """Intelligent chunking strategies for better semantic search."""
    
    @staticmethod
    def semantic_chunking(segments: List[Dict[str, Any]], 
                         max_chunk_duration: float = 45.0,
                         min_chunk_duration: float = 15.0,
                         overlap_duration: float = 3.0) -> List[Dict[str, Any]]:
        """
        Create semantically coherent chunks based on natural breaks.
        
        Args:
            segments: Whisper segments with text and timestamps
            max_chunk_duration: Maximum chunk length in seconds
            min_chunk_duration: Minimum chunk length in seconds  
            overlap_duration: Overlap between chunks in seconds
            
        Returns:
            List of optimized chunks
        """
        if not segments:
            return []
        
        chunks = []
        current_chunk = {'text': '', 'start': None, 'end': None}
        
        for segment in segments:
            text = segment['text'].strip()
            if not text:
                continue
                
            if current_chunk['start'] is None:
                current_chunk['start'] = segment['start']
            
            current_duration = segment['start'] - current_chunk['start']
            
            # Check for natural breaks (sentences, questions, pauses)
            has_sentence_end = SmartChunking._has_sentence_boundary(text)
            is_question = text.strip().endswith('?')
            is_long_pause = SmartChunking._detect_long_pause(segment, segments)
            
            # Decide whether to end current chunk
            should_end_chunk = (
                current_duration >= max_chunk_duration or
                (current_duration >= min_chunk_duration and (has_sentence_end or is_question or is_long_pause))
            )
            
            if should_end_chunk and current_chunk['text'].strip():
                current_chunk['text'] += ' ' + text
                current_chunk['end'] = segment['end']
                chunks.append(current_chunk.copy())
                
                # Start new chunk with semantic overlap
                overlap_text = SmartChunking._get_semantic_overlap(current_chunk['text'])
                current_chunk = {
                    'text': overlap_text,
                    'start': max(0, segment['end'] - overlap_duration),
                    'end': segment['end']
                }
            else:
                current_chunk['text'] += ' ' + text
                current_chunk['end'] = segment['end']
        
        # Add final chunk
        if current_chunk['text'].strip():
            chunks.append(current_chunk)
        
        # Clean and validate chunks
        cleaned_chunks = []
        for chunk in chunks:
            text = chunk['text'].strip()
            if len(text) > 30:  # Minimum meaningful length
                cleaned_chunks.append({
                    'text': text,
                    'start': chunk['start'],
                    'end': chunk['end']
                })
        
        logger.info(f"Smart chunking: {len(segments)} segments → {len(cleaned_chunks)} chunks")
        return cleaned_chunks
    
    @staticmethod
    def _has_sentence_boundary(text: str) -> bool:
        """Check if text contains sentence-ending punctuation."""
        return bool(re.search(r'[.!?]\s*$', text.strip()))
    
    @staticmethod
    def _detect_long_pause(segment: Dict, all_segments: List[Dict]) -> bool:
        """Detect if there's a significant pause after this segment."""
        try:
            current_idx = all_segments.index(segment)
            if current_idx < len(all_segments) - 1:
                next_segment = all_segments[current_idx + 1]
                pause_duration = next_segment['start'] - segment['end']
                return pause_duration > 1.0  # More than 1 second pause
        except (ValueError, IndexError):
            pass
        return False
    
    @staticmethod
    def _get_semantic_overlap(text: str, max_words: int = 15) -> str:
        """Get semantically meaningful overlap from end of text."""
        sentences = re.split(r'[.!?]+', text)
        if len(sentences) > 1:
            # Use last complete sentence
            last_sentence = sentences[-2].strip() if len(sentences) > 2 else sentences[-1].strip()
            return last_sentence
        else:
            # Fallback to last N words
            words = text.split()
            return ' '.join(words[-max_words:]) if len(words) > max_words else text
    
    @staticmethod
    def topic_aware_chunking(segments: List[Dict[str, Any]],
                           topic_keywords: List[str] = None) -> List[Dict[str, Any]]:
        """
        Create chunks based on topic transitions.
        
        Args:
            segments: Whisper segments
            topic_keywords: Keywords that indicate topic changes
            
        Returns:
            Topic-aware chunks
        """
        if topic_keywords is None:
            topic_keywords = [
                "now", "next", "so", "but", "however", "meanwhile", "first", "second", 
                "finally", "in conclusion", "let's talk about", "moving on"
            ]
        
        chunks = []
        current_chunk = {'text': '', 'start': None, 'end': None}
        
        for segment in segments:
            text = segment['text'].strip().lower()
            if not text:
                continue
                
            if current_chunk['start'] is None:
                current_chunk['start'] = segment['start']
            
            # Check for topic transition keywords
            has_topic_transition = any(keyword in text for keyword in topic_keywords)
            duration = segment['start'] - current_chunk['start']
            
            if has_topic_transition and duration > 10.0 and current_chunk['text'].strip():
                # End current chunk before topic transition
                chunks.append(current_chunk.copy())
                current_chunk = {
                    'text': segment['text'],
                    'start': segment['start'],
                    'end': segment['end']
                }
            else:
                current_chunk['text'] += ' ' + segment['text']
                current_chunk['end'] = segment['end']
        
        if current_chunk['text'].strip():
            chunks.append(current_chunk)
        
        return SmartChunking._clean_chunks(chunks)
    
    @staticmethod
    def _clean_chunks(chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Clean and validate chunks."""
        cleaned = []
        for chunk in chunks:
            text = chunk['text'].strip()
            if len(text) > 20:
                cleaned.append({
                    'text': text,
                    'start': chunk['start'],
                    'end': chunk['end']
                })
        return cleaned
