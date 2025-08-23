from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import logging
import asyncio
import os

from app.services.convex_client import convex_client
from app.services.local_embeddings import local_embeddings_service
from app.services.video_processor import video_processor
from app.services.transcription import transcription_service
from app.services.video_cutter import video_cutter
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["search"])


class SearchRequest(BaseModel):
    query: str
    video_id: Optional[str] = None
    limit: Optional[int] = 10
    compile_video: Optional[bool] = False
    min_similarity: Optional[float] = 0.5


class SearchResult(BaseModel):
    video_id: str
    chunk_index: int
    text: str
    start_time: float
    end_time: float
    similarity: float


class SearchResponse(BaseModel):
    query: str
    results: List[SearchResult]
    compilation_url: Optional[str] = None
    total_results: int


@router.post("/search-test")
async def semantic_search_test(query: str, video_id: str = None, limit: int = 3):
    """Simple test endpoint for semantic search."""
    try:
        logger.info(f"Test search: query='{query}' video_id={video_id}")
        
        # Get query embedding using local model
        query_embedding = await local_embeddings_service.embed_text(query)
        if not query_embedding:
            raise HTTPException(status_code=500, detail="Failed to generate query embedding")
        
        # Search in Convex
        raw_results = await convex_client.search_semantic(query_embedding, video_id, limit)
        
        return {
            "query": query,
            "results": raw_results,
            "total_results": len(raw_results)
        }
    except Exception as e:
        logger.error(f"Test search failed: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.post("/search", response_model=SearchResponse)
async def semantic_search(request: SearchRequest, background_tasks: BackgroundTasks):
    """
    Perform semantic search across video transcripts.
    
    Args:
        request: Search request parameters
        background_tasks: For async video compilation
        
    Returns:
        Search results with optional video compilation
    """
    try:
        logger.info(f"Semantic search request: query='{request.query}' video_id={request.video_id} limit={request.limit}")
        
        # 1. Get query embedding using local model
        query_embedding = await local_embeddings_service.embed_text(request.query)
        if not query_embedding:
            raise HTTPException(status_code=500, detail="Failed to generate query embedding")
        
        # 2. Search in Convex
        raw_results = await convex_client.search_semantic(
            query_embedding, 
            request.video_id, 
            request.limit or 10
        )
        
        # 3. Filter by minimum similarity and format results
        results = []
        for result in raw_results:
            if result.get('similarity', 0) >= request.min_similarity:
                results.append(SearchResult(
                    video_id=result['videoId'],
                    chunk_index=result['chunkIndex'],
                    text=result['text'],
                    start_time=result['startTime'],
                    end_time=result['endTime'],
                    similarity=result['similarity']
                ))
        
        logger.info(f"Found {len(results)} results above similarity threshold {request.min_similarity}")
        
        response = SearchResponse(
            query=request.query,
            results=results,
            total_results=len(results)
        )
        
        # 4. If compilation requested, create video compilation
        if request.compile_video and results and request.video_id:
            try:
                # Get the original video path
                video_filename = f"{request.video_id}.mp4"  # This might need adjustment based on your file naming
                video_path = os.path.join(settings.upload_dir, video_filename)
                
                if os.path.exists(video_path):
                    # Create highlight reel
                    compilation_info = await video_cutter.create_highlight_reel(
                        video_path=video_path,
                        search_results=[r.__dict__ for r in results],
                        query=request.query,
                        buffer_seconds=2.0
                    )
                    response.compilation_url = compilation_info['url']
                    logger.info(f"Created compilation: {compilation_info['url']}")
                else:
                    logger.warning(f"Video file not found: {video_path}")
            except Exception as e:
                logger.error(f"Failed to create compilation: {e}")
                # Continue without compilation
        
        return response
        
    except Exception as e:
        logger.error(f"Semantic search failed: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.get("/search/videos")
async def list_searchable_videos():
    """List all videos available for search."""
    try:
        videos = await convex_client.list_videos()
        # Filter to only completed videos
        searchable_videos = [
            {
                "video_id": video["_id"],
                "filename": video["filename"],
                "status": video["status"],
                "duration": video.get("duration"),
                "language": video.get("language"),
                "uploaded_at": video["uploadedAt"]
            }
            for video in videos 
            if video.get("status") == "completed"
        ]
        
        return {"videos": searchable_videos, "count": len(searchable_videos)}
        
    except Exception as e:
        logger.error(f"Failed to list videos: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list videos: {str(e)}")


@router.get("/search/video/{video_id}/segments")
async def get_video_segments(video_id: str, start_time: float, end_time: float):
    """Get transcript text for a specific video segment."""
    try:
        if start_time >= end_time:
            raise HTTPException(status_code=400, detail="start_time must be less than end_time")
            
        segment_text = await convex_client.get_transcript_segment(video_id, start_time, end_time)
        
        return {
            "video_id": video_id,
            "start_time": start_time,
            "end_time": end_time,
            "text": segment_text
        }
        
    except Exception as e:
        logger.error(f"Failed to get video segment: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get segment: {str(e)}")


async def create_compilation_video(video_id: str, results: List[SearchResult], query: str):
    """Background task to create compilation video from search results."""
    try:
        logger.info(f"Creating compilation video for query '{query}' with {len(results)} segments")
        
        # Convert search results to video segments
        segments = []
        for result in results:
            # Add a small buffer around each segment
            buffer = 2.0  # 2 seconds
            segments.append({
                "start": max(0, result.start_time - buffer),
                "end": result.end_time + buffer,
                "text": result.text[:100] + "..." if len(result.text) > 100 else result.text
            })
        
        # Create compilation using video processor
        compilation_path = await video_processor.compile_segments(
            video_id=video_id,
            segments=segments,
            output_filename=f"search_compilation_{hash(query)}.mp4"
        )
        
        logger.info(f"Compilation video created: {compilation_path}")
        
        # In a production system, you'd update the compilation status in a database
        # For now, we just log the completion
        
    except Exception as e:
        logger.error(f"Failed to create compilation video: {e}")


@router.get("/search/similar/{video_id}")
async def find_similar_content(video_id: str, chunk_index: int, limit: int = 5):
    """Find content similar to a specific chunk within a video."""
    try:
        # Get embeddings for the video
        embeddings = await convex_client.get_embeddings_by_video(video_id)
        
        # Find the target chunk
        target_chunk = None
        for chunk in embeddings:
            if chunk['chunkIndex'] == chunk_index:
                target_chunk = chunk
                break
        
        if not target_chunk:
            raise HTTPException(status_code=404, detail="Chunk not found")
        
        # Search for similar content using the chunk's embedding
        similar_results = await convex_client.search_semantic(
            target_chunk['embedding'],
            video_id=video_id,  # Search within same video
            limit=limit + 1  # +1 to exclude the original chunk
        )
        
        # Filter out the original chunk and format results
        results = []
        for result in similar_results:
            if result['chunkIndex'] != chunk_index:  # Exclude original
                results.append(SearchResult(
                    video_id=result['videoId'],
                    chunk_index=result['chunkIndex'],
                    text=result['text'],
                    start_time=result['startTime'],
                    end_time=result['endTime'],
                    similarity=result['similarity']
                ))
        
        return {
            "target_chunk": {
                "video_id": video_id,
                "chunk_index": chunk_index,
                "text": target_chunk['text'],
                "start_time": target_chunk['startTime'],
                "end_time": target_chunk['endTime']
            },
            "similar_chunks": results[:limit],
            "count": len(results)
        }
        
    except Exception as e:
        logger.error(f"Failed to find similar content: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to find similar content: {str(e)}")


@router.post("/search/regenerate-embeddings/{video_id}")
async def regenerate_embeddings(video_id: str, background_tasks: BackgroundTasks):
    """
    Regenerate embeddings for a video that failed during initial processing.
    
    Args:
        video_id: Convex video ID to regenerate embeddings for
        background_tasks: For async processing
        
    Returns:
        Status message
    """
    try:
        logger.info(f"Starting embedding regeneration for video {video_id}")
        
        # Check if video exists
        video = await convex_client.get_video(video_id)
        if not video:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Check if transcripts exist
        transcripts = await convex_client.get_transcript_by_video(video_id)
        if not transcripts:
            raise HTTPException(status_code=400, detail="No transcripts found for this video. Transcribe first.")
        
        # Start background task to regenerate embeddings
        background_tasks.add_task(
            regenerate_embeddings_task,
            video_id,
            transcripts
        )
        
        return {
            "message": f"Embedding regeneration started for video {video_id}",
            "video_id": video_id,
            "transcript_words": len(transcripts)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to start embedding regeneration: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start regeneration: {str(e)}")


async def regenerate_embeddings_task(video_id: str, transcripts: List[Dict[str, Any]]):
    """Background task to regenerate embeddings for a video."""
    try:
        logger.info(f"Regenerating embeddings for video {video_id} with {len(transcripts)} words")
        
        # Convert transcripts back to segments format for chunking
        segments = []
        current_segment = {"start": 0, "end": 0, "text": ""}
        segment_words = []
        
        for transcript in transcripts:
            word = transcript.get("word", "")
            start = transcript.get("start", 0)
            end = transcript.get("end", 0)
            
            # Group words into segments (roughly every 30 seconds or 50 words)
            if not segment_words or (len(segment_words) < 50 and end - current_segment["start"] < 30):
                segment_words.append(word)
                if not current_segment["text"]:
                    current_segment["start"] = start
                current_segment["end"] = end
                current_segment["text"] = " ".join(segment_words)
            else:
                # Complete current segment
                segments.append(current_segment)
                # Start new segment
                current_segment = {
                    "start": start,
                    "end": end,
                    "text": word
                }
                segment_words = [word]
        
        # Add final segment
        if current_segment["text"]:
            segments.append(current_segment)
        
        logger.info(f"Created {len(segments)} segments from transcripts")
        
        # Create chunks and generate embeddings
        chunks = transcription_service.create_chunks(segments)
        if chunks:
            chunk_embeddings = []
            
            logger.info(f"Processing {len(chunks)} chunks for embeddings")
            for i, chunk in enumerate(chunks):
                # Add delay between requests to avoid rate limits
                if i > 0:
                    await asyncio.sleep(0.5)
                
                logger.info(f"Generating local embedding for chunk {i+1}/{len(chunks)}")
                embedding = await local_embeddings_service.embed_text(chunk['text'])
                if embedding:
                    chunk_embeddings.append({
                        'chunkIndex': i,
                        'text': chunk['text'],
                        'startTime': chunk['start'],
                        'endTime': chunk['end'],
                        'embedding': embedding
                    })
                    logger.info(f"Successfully generated embedding for chunk {i+1}")
                else:
                    logger.error(f"Failed to generate embedding for chunk {i+1}")
            
            # Store embeddings in Convex
            if chunk_embeddings:
                await convex_client.store_embeddings(video_id, chunk_embeddings)
                logger.info(f"Successfully stored {len(chunk_embeddings)} embeddings for video {video_id}")
            else:
                logger.error(f"No embeddings generated for video {video_id}")
        else:
            logger.error(f"No chunks created for video {video_id}")
            
    except Exception as e:
        logger.error(f"Failed to regenerate embeddings for video {video_id}: {e}")


@router.get("/files/compilation/{filename}")
async def get_compilation_video(filename: str):
    """Serve compilation video files."""
    from fastapi.responses import FileResponse
    
    try:
        compilation_path = os.path.join(settings.upload_dir, "compilations", filename)
        
        if not os.path.exists(compilation_path):
            raise HTTPException(status_code=404, detail="Compilation not found")
        
        return FileResponse(
            path=compilation_path,
            media_type='video/mp4',
            filename=filename
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to serve compilation: {e}")
        raise HTTPException(status_code=500, detail="Failed to serve compilation")


@router.post("/search/semantic")
async def semantic_search_with_compilation(
    video_id: str,
    query: str,
    min_similarity: float = 0.3,
    limit: int = 5,
    create_compilation: bool = True,
    buffer_seconds: float = 2.0
):
    """
    Perform semantic search and optionally create video compilation.
    This is the main endpoint for frontend semantic search.
    
    Args:
        video_id: Convex video ID to search in
        query: Search query text
        min_similarity: Minimum similarity threshold (0.0 to 1.0)
        limit: Maximum number of results to return
        create_compilation: Whether to create a video compilation
        buffer_seconds: Extra seconds around each segment in compilation
        
    Returns:
        Search results with optional compilation URL
    """
    try:
        logger.info(f"Semantic search request: '{query}' on video {video_id}")
        
        # Get query embedding using local model
        query_embedding = await local_embeddings_service.embed_text(query)
        if not query_embedding:
            raise HTTPException(status_code=500, detail="Failed to generate query embedding")
        
        # Search in Convex using semantic search
        raw_results = await convex_client.search_semantic(query_embedding, video_id, limit)
        
        # Filter by minimum similarity
        filtered_results = [r for r in raw_results if r.get('similarity', 0) >= min_similarity]
        
        if not filtered_results:
            return {
                "query": query,
                "video_id": video_id,
                "results": [],
                "total_results": 0,
                "compilation_url": None,
                "message": f"No results found for '{query}' with similarity above {min_similarity}"
            }
        
        # Format results for frontend
        search_results = []
        for result in filtered_results:
            search_results.append({
                "text": result['text'],
                "start_time": result['startTime'],
                "end_time": result['endTime'],
                "similarity": result['similarity'],
                "chunk_index": result['chunkIndex']
            })
        
        compilation_url = None
        compilation_info = None
        
        # Create video compilation if requested
        if create_compilation and filtered_results:
            try:
                logger.info(f"Creating video compilation for semantic search: '{query}'")
                
                # Get video info to find the file
                video_info = await convex_client.get_video(video_id)
                if not video_info:
                    raise HTTPException(status_code=404, detail="Video not found")
                
                # Try to find the video file using multiple strategies
                video_filename = video_info.get('filename', f"{video_id}.mp4")
                possible_paths = [
                    # Try the filename from Convex
                    os.path.join(settings.upload_dir, video_filename),
                    # Try the Convex ID as filename
                    os.path.join(settings.upload_dir, f"{video_id}.mp4"),
                    # Try original filename if different
                    os.path.join(settings.upload_dir, video_info.get('originalFilename', video_filename))
                ]
                
                video_path = None
                for path in possible_paths:
                    if os.path.exists(path):
                        video_path = path
                        logger.info(f"Found video file at: {path}")
                        break
                
                if not video_path:
                    logger.warning(f"Video file not found for compilation. Tried paths: {possible_paths}")
                    compilation_url = None
                else:
                    # Create highlight reel
                    compilation_info = await video_cutter.create_highlight_reel(
                        video_path=video_path,
                        search_results=filtered_results,
                        query=query,
                        buffer_seconds=buffer_seconds
                    )
                    compilation_url = compilation_info['url']
                    logger.info(f"Successfully created compilation: {compilation_url}")
                
            except Exception as e:
                logger.error(f"Failed to create video compilation: {e}")
                # Continue without compilation
        
        return {
            "query": query,
            "video_id": video_id,
            "results": search_results,
            "total_results": len(search_results),
            "compilation_url": compilation_url,
            "compilation_info": compilation_info,
            "average_similarity": sum(r.get('similarity', 0) for r in filtered_results) / len(filtered_results) if filtered_results else 0,
            "message": f"Found {len(search_results)} semantic matches for '{query}'" + 
                      (f" with compilation created" if compilation_url else "")
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Semantic search failed: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.post("/search/create-highlight/{video_id}")
async def create_highlight_reel_endpoint(
    video_id: str, 
    query: str, 
    min_similarity: float = 0.5,
    buffer_seconds: float = 2.0,
    limit: int = 5
):
    """
    Create a highlight reel from semantic search results.
    
    Args:
        video_id: Convex video ID
        query: Search query
        min_similarity: Minimum similarity threshold
        buffer_seconds: Extra seconds around each segment
        limit: Maximum number of segments
        
    Returns:
        Highlight reel information with download URL
    """
    try:
        logger.info(f"Creating highlight reel for video {video_id} with query '{query}'")
        
        # Get query embedding
        query_embedding = await local_embeddings_service.embed_text(query)
        if not query_embedding:
            raise HTTPException(status_code=500, detail="Failed to generate query embedding")
        
        # Search for relevant segments
        raw_results = await convex_client.search_semantic(query_embedding, video_id, limit)
        
        # Filter by similarity
        filtered_results = [r for r in raw_results if r.get('similarity', 0) >= min_similarity]
        
        if not filtered_results:
            raise HTTPException(status_code=404, detail="No segments found matching the query")
        
        # Get video info to find the file
        video_info = await convex_client.get_video(video_id)
        if not video_info:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Find the video file (this might need adjustment based on your file naming)
        video_filename = video_info.get('filename', f"{video_id}.mp4")
        video_path = os.path.join(settings.upload_dir, video_filename)
        
        if not os.path.exists(video_path):
            # Try alternative naming patterns
            possible_paths = [
                os.path.join(settings.upload_dir, f"{video_id}.mp4"),
                os.path.join(settings.upload_dir, video_filename)
            ]
            
            video_path = None
            for path in possible_paths:
                if os.path.exists(path):
                    video_path = path
                    break
            
            if not video_path:
                raise HTTPException(status_code=404, detail="Video file not found")
        
        # Create highlight reel
        compilation_info = await video_cutter.create_highlight_reel(
            video_path=video_path,
            search_results=filtered_results,
            query=query,
            buffer_seconds=buffer_seconds
        )
        
        return {
            "message": "Highlight reel created successfully",
            "video_id": video_id,
            "query": query,
            "compilation_url": compilation_info['url'],
            "segments": compilation_info['segments'],
            "total_duration": compilation_info['total_duration'],
            "average_similarity": compilation_info['average_similarity']
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create highlight reel: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create highlight reel: {str(e)}")
