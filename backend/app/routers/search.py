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
from app.services.video_id_mapper import video_id_mapper
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["search"])


class SearchRequest(BaseModel):
    query: str
    video_id: Optional[str] = None
    limit: Optional[int] = 10
    create_compilation: Optional[bool] = False
    min_similarity: Optional[float] = 0.5
    buffer_seconds: Optional[float] = 2.0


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
        if request.create_compilation and results and request.video_id:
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


@router.get("/search/debug/videos")
async def debug_video_mappings():
    """Debug endpoint to show all video ID mappings and file locations."""
    try:
        logger.info(f"🐛 DEBUG_VIDEO_MAPPINGS")
        
        # Get all videos from Convex
        videos = await convex_client.list_videos()
        
        debug_info = {
            "total_videos": len(videos),
            "upload_directory": settings.upload_dir,
            "videos": [],
            "upload_files": []
        }
        
        # Process each video
        for video in videos:
            convex_id = video['_id']
            filename = video.get('filename', 'N/A')
            status = video.get('status', 'N/A')
            
            # Extract local ID from filename
            local_id = video_id_mapper._extract_local_id_from_filename(filename)
            
            # Check for video files
            possible_paths = [
                os.path.join(settings.upload_dir, filename),
                os.path.join(settings.upload_dir, f"{convex_id}.mp4"),
                os.path.join(settings.upload_dir, f"{local_id}.mp4") if local_id else None
            ]
            
            found_paths = []
            for path in possible_paths:
                if path and os.path.exists(path):
                    file_size = os.path.getsize(path)
                    found_paths.append({
                        "path": path,
                        "size_mb": round(file_size / (1024*1024), 1)
                    })
            
            video_debug = {
                "convex_id": convex_id,
                "filename": filename,
                "local_id": local_id,
                "status": status,
                "duration": video.get('duration'),
                "found_files": found_paths,
                "possible_paths": [p for p in possible_paths if p]
            }
            
            debug_info["videos"].append(video_debug)
        
        # List all files in upload directory
        try:
            upload_files = os.listdir(settings.upload_dir)
            debug_info["upload_files"] = sorted([
                {
                    "filename": f,
                    "size_mb": round(os.path.getsize(os.path.join(settings.upload_dir, f)) / (1024*1024), 1)
                }
                for f in upload_files
                if os.path.isfile(os.path.join(settings.upload_dir, f))
            ], key=lambda x: x["filename"])
        except Exception as e:
            debug_info["upload_files_error"] = str(e)
        
        return debug_info
        
    except Exception as e:
        logger.error(f"Debug endpoint failed: {e}")
        raise HTTPException(status_code=500, detail=f"Debug failed: {str(e)}")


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
        logger.info(f"🔍 SEMANTIC SEARCH START")
        logger.info(f"   Query: '{query}'")
        logger.info(f"   Video ID: {video_id}")
        logger.info(f"   Min Similarity: {min_similarity}")
        logger.info(f"   Limit: {limit}")
        logger.info(f"   Create Compilation: {create_compilation}")
        
        # Get query embedding using local model
        logger.info(f"📝 Generating embedding for query...")
        query_embedding = await local_embeddings_service.embed_text(query)
        if not query_embedding:
            logger.error(f"❌ Failed to generate query embedding")
            raise HTTPException(status_code=500, detail="Failed to generate query embedding")
        logger.info(f"✅ Query embedding generated: dim={len(query_embedding)}")
        
        # Search in Convex using semantic search
        logger.info(f"🔍 Searching in Convex database...")
        raw_results = await convex_client.search_semantic(query_embedding, video_id, limit)
        logger.info(f"📊 Raw search results: {len(raw_results)} matches")
        
        # Log detailed raw results
        for i, result in enumerate(raw_results[:3]):  # Log first 3 for debugging
            logger.info(f"   Result {i+1}:")
            logger.info(f"     Video ID: {result.get('videoId', 'N/A')}")
            logger.info(f"     Chunk Index: {result.get('chunkIndex', 'N/A')}")
            logger.info(f"     Start Time: {result.get('startTime', 'N/A')}s")
            logger.info(f"     End Time: {result.get('endTime', 'N/A')}s")
            logger.info(f"     Similarity: {result.get('similarity', 'N/A'):.4f}")
            logger.info(f"     Text Preview: {result.get('text', '')[:100]}...")
        
        # Filter by minimum similarity
        filtered_results = [r for r in raw_results if r.get('similarity', 0) >= min_similarity]
        logger.info(f"🎯 Filtered results (similarity >= {min_similarity}): {len(filtered_results)} matches")
        
        if not filtered_results:
            logger.warning(f"⚠️ No results found above similarity threshold {min_similarity}")
            return {
                "query": query,
                "video_id": video_id,
                "results": [],
                "total_results": 0,
                "compilation_url": None,
                "message": f"No results found for '{query}' with similarity above {min_similarity}"
            }
        
        # Format results for frontend with detailed logging
        search_results = []
        logger.info(f"📋 Formatting results for frontend...")
        for i, result in enumerate(filtered_results):
            formatted_result = {
                "text": result['text'],
                "start_time": result['startTime'],  # This is the key field for FFmpeg
                "end_time": result['endTime'],      # This is the key field for FFmpeg
                "similarity": result['similarity'],
                "chunk_index": result['chunkIndex']
            }
            search_results.append(formatted_result)
            
            # Detailed logging for each result
            logger.info(f"   Formatted Result {i+1}:")
            logger.info(f"     Timestamp: {formatted_result['start_time']:.3f}s - {formatted_result['end_time']:.3f}s")
            logger.info(f"     Duration: {formatted_result['end_time'] - formatted_result['start_time']:.3f}s")
            logger.info(f"     Similarity: {formatted_result['similarity']:.4f}")
            logger.info(f"     Text: {formatted_result['text'][:80]}...")
        
        compilation_url = None
        compilation_info = None
        
        # Create video compilation if requested
        if create_compilation and filtered_results:
            try:
                logger.info(f"🎬 STARTING VIDEO COMPILATION")
                logger.info(f"   Query: '{query}'")
                logger.info(f"   Segments: {len(filtered_results)}")
                logger.info(f"   Buffer: {buffer_seconds}s")
                
                # Get video info to find the file
                logger.info(f"📋 Getting video info from Convex...")
                video_info = await convex_client.get_video(video_id)
                if not video_info:
                    logger.error(f"❌ Video not found in Convex: {video_id}")
                    raise HTTPException(status_code=404, detail="Video not found")
                
                logger.info(f"✅ Video info retrieved:")
                logger.info(f"   Filename: {video_info.get('filename', 'N/A')}")
                logger.info(f"   Status: {video_info.get('status', 'N/A')}")
                logger.info(f"   Duration: {video_info.get('duration', 'N/A')}s")
                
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
                
                logger.info(f"📁 Searching for video file...")
                video_path = None
                for i, path in enumerate(possible_paths):
                    logger.info(f"   Trying path {i+1}: {path}")
                    if os.path.exists(path):
                        video_path = path
                        logger.info(f"✅ Found video file at: {path}")
                        # Get file info
                        file_size = os.path.getsize(path)
                        logger.info(f"   File size: {file_size / (1024*1024):.1f} MB")
                        break
                    else:
                        logger.info(f"   ❌ File not found")
                
                if not video_path:
                    logger.error(f"❌ Video file not found. Tried paths:")
                    for path in possible_paths:
                        logger.error(f"   - {path}")
                    compilation_url = None
                else:
                    # Prepare segments for video cutter with proper field mapping
                    logger.info(f"🔧 Preparing segments for FFmpeg...")
                    segments_for_cutter = []
                    for i, result in enumerate(filtered_results):
                        # Map Convex field names to video cutter expected names
                        segment = {
                            'startTime': result['startTime'],  # Keep original for video cutter
                            'endTime': result['endTime'],      # Keep original for video cutter
                            'text': result['text'],
                            'similarity': result['similarity'],
                            'chunkIndex': result['chunkIndex']
                        }
                        segments_for_cutter.append(segment)
                        
                        logger.info(f"   Segment {i+1}: {segment['startTime']:.3f}s - {segment['endTime']:.3f}s")
                        logger.info(f"     With buffer: {max(0, segment['startTime'] - buffer_seconds):.3f}s - {segment['endTime'] + buffer_seconds:.3f}s")
                    
                    # Create highlight reel
                    logger.info(f"🎬 Creating highlight reel with FFmpeg...")
                    compilation_info = await video_cutter.create_highlight_reel(
                        video_path=video_path,
                        search_results=segments_for_cutter,  # Use properly formatted segments
                        query=query,
                        buffer_seconds=buffer_seconds
                    )
                    compilation_url = compilation_info['url']
                    logger.info(f"✅ Compilation created successfully!")
                    logger.info(f"   URL: {compilation_url}")
                    logger.info(f"   Segments: {compilation_info.get('total_segments', 'N/A')}")
                    logger.info(f"   Duration: {compilation_info.get('total_duration', 'N/A'):.1f}s")
                
            except Exception as e:
                logger.error(f"❌ Failed to create video compilation: {e}")
                logger.error(f"   Error type: {type(e).__name__}")
                import traceback
                logger.error(f"   Traceback: {traceback.format_exc()}")
                # Continue without compilation
        
        # Final response
        response = {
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
        
        logger.info(f"✅ SEMANTIC SEARCH COMPLETE")
        logger.info(f"   Results: {len(search_results)}")
        logger.info(f"   Compilation: {'Yes' if compilation_url else 'No'}")
        logger.info(f"   Average similarity: {response['average_similarity']:.4f}")
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"💥 Semantic search failed: {e}")
        logger.error(f"   Error type: {type(e).__name__}")
        import traceback
        logger.error(f"   Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.post("/search/enhanced")
async def enhanced_semantic_search(
    request: SearchRequest
):
    """
    Enhanced semantic search with comprehensive logging and video ID mapping.
    This endpoint handles all video ID formats and provides detailed debugging info.
    
    Args:
        video_id: Any video ID format (local UUID or Convex ID)
        query: Search query text
        min_similarity: Minimum similarity threshold (0.0 to 1.0)
        limit: Maximum number of results to return
        create_compilation: Whether to create a video compilation
        buffer_seconds: Extra seconds around each segment in compilation
        
    Returns:
        Search results with optional compilation URL and debug info
    """
    try:
        logger.info(f"🚀 ENHANCED_SEMANTIC_SEARCH_START")
        logger.info(f"=" * 60)
        logger.info(f"   Query: '{request.query}'")
        logger.info(f"   Input Video ID: {request.video_id}")
        logger.info(f"   Min Similarity: {request.min_similarity}")
        logger.info(f"   Limit: {request.limit}")
        logger.info(f"   Create Compilation: {request.create_compilation}")
        logger.info(f"   Buffer Seconds: {request.buffer_seconds}")
        
        # Step 1: Resolve video ID and get complete video info
        logger.info(f"🆔 STEP 1: VIDEO ID RESOLUTION")
        video_info = await video_id_mapper.get_video_info_by_any_id(request.video_id)
        
        if not video_info:
            logger.error(f"❌ Video not found for ID: {request.video_id}")
            # Log all available videos for debugging
            await video_id_mapper.log_all_video_mappings()
            raise HTTPException(status_code=404, detail=f"Video not found: {request.video_id}")
        
        convex_video_id = video_info['convex_id']
        local_video_id = video_info.get('local_id', request.video_id)
        filename = video_info.get('filename', 'N/A')
        
        logger.info(f"✅ Video resolved successfully:")
        logger.info(f"   Convex ID: {convex_video_id}")
        logger.info(f"   Local ID: {local_video_id}")
        logger.info(f"   Filename: {filename}")
        logger.info(f"   Status: {video_info.get('status', 'N/A')}")
        logger.info(f"   Duration: {video_info.get('duration', 'N/A')}s")
        
        # Step 2: Generate query embedding
        logger.info(f"📝 STEP 2: QUERY EMBEDDING GENERATION")
        query_embedding = await local_embeddings_service.embed_text(request.query)
        if not query_embedding:
            logger.error(f"❌ Failed to generate query embedding")
            raise HTTPException(status_code=500, detail="Failed to generate query embedding")
        logger.info(f"✅ Query embedding generated: dim={len(query_embedding)}")
        
        # Step 3: Semantic search in Convex
        logger.info(f"🔍 STEP 3: SEMANTIC SEARCH")
        raw_results = await convex_client.search_semantic(query_embedding, convex_video_id, request.limit)
        logger.info(f"📊 Raw search results: {len(raw_results)} matches")
        
        # Log detailed raw results for debugging
        for i, result in enumerate(raw_results):
            logger.info(f"   Raw Result {i+1}:")
            logger.info(f"     Video ID: {result.get('videoId', 'N/A')}")
            logger.info(f"     Chunk Index: {result.get('chunkIndex', 'N/A')}")
            logger.info(f"     Start Time: {result.get('startTime', 'N/A')}s")
            logger.info(f"     End Time: {result.get('endTime', 'N/A')}s")
            logger.info(f"     Similarity: {result.get('similarity', 'N/A'):.4f}")
            logger.info(f"     Text Preview: {result.get('text', '')[:80]}...")
        
        # Step 4: Filter by similarity threshold
        logger.info(f"🎯 STEP 4: SIMILARITY FILTERING")
        filtered_results = [r for r in raw_results if r.get('similarity', 0) >= request.min_similarity]
        logger.info(f"✅ Filtered results (similarity >= {request.min_similarity}): {len(filtered_results)} matches")
        
        if not filtered_results:
            logger.warning(f"⚠️ No results found above similarity threshold")
            return {
                "query": request.query,
                "video_id": request.video_id,
                "convex_video_id": convex_video_id,
                "local_video_id": local_video_id,
                "filename": filename,
                "results": [],
                "total_results": 0,
                "compilation_url": None,
                "debug_info": {
                    "raw_results_count": len(raw_results),
                    "min_similarity": request.min_similarity,
                    "all_similarities": [r.get('similarity', 0) for r in raw_results]
                },
                "message": f"No results found for '{request.query}' with similarity above {request.min_similarity}"
            }
        
        # Step 5: Format results for frontend
        logger.info(f"📋 STEP 5: RESULT FORMATTING")
        search_results = []
        for i, result in enumerate(filtered_results):
            formatted_result = {
                "text": result['text'],
                "start_time": result['startTime'],
                "end_time": result['endTime'],
                "similarity": result['similarity'],
                "chunk_index": result['chunkIndex'],
                "video_id": result['videoId']  # Include for debugging
            }
            search_results.append(formatted_result)
            
            logger.info(f"   Formatted Result {i+1}:")
            logger.info(f"     Timestamp: {formatted_result['start_time']:.3f}s - {formatted_result['end_time']:.3f}s")
            logger.info(f"     Duration: {formatted_result['end_time'] - formatted_result['start_time']:.3f}s")
            logger.info(f"     Similarity: {formatted_result['similarity']:.4f}")
            logger.info(f"     Text: {formatted_result['text'][:60]}...")
        
        compilation_url = None
        compilation_info = None
        
        # Step 6: Create video compilation if requested
        if request.create_compilation and filtered_results:
            logger.info(f"🎬 STEP 6: VIDEO COMPILATION")
            try:
                # Find the video file using multiple strategies
                possible_paths = [
                    # Try using local ID
                    os.path.join(settings.upload_dir, f"{local_video_id}.mp4"),
                    # Try using filename from Convex
                    os.path.join(settings.upload_dir, filename),
                    # Try using Convex ID
                    os.path.join(settings.upload_dir, f"{convex_video_id}.mp4"),
                ]
                
                logger.info(f"📁 Searching for video file...")
                video_path = None
                for i, path in enumerate(possible_paths):
                    logger.info(f"   Trying path {i+1}: {path}")
                    if os.path.exists(path):
                        video_path = path
                        file_size = os.path.getsize(path)
                        logger.info(f"✅ Found video file!")
                        logger.info(f"   Path: {path}")
                        logger.info(f"   Size: {file_size / (1024*1024):.1f} MB")
                        break
                    else:
                        logger.info(f"   ❌ File not found")
                
                if not video_path:
                    logger.error(f"❌ Video file not found. Tried paths:")
                    for path in possible_paths:
                        logger.error(f"   - {path}")
                    
                    # List all files in upload directory for debugging
                    try:
                        upload_files = os.listdir(settings.upload_dir)
                        logger.info(f"📂 Files in upload directory ({len(upload_files)}):")
                        for file in sorted(upload_files)[:10]:  # Show first 10
                            logger.info(f"   - {file}")
                        if len(upload_files) > 10:
                            logger.info(f"   ... and {len(upload_files) - 10} more files")
                    except Exception as e:
                        logger.error(f"Failed to list upload directory: {e}")
                    
                    compilation_url = None
                else:
                    # Create compilation using the enhanced video cutter
                    logger.info(f"🎬 Creating compilation with enhanced logging...")
                    compilation_info = await video_cutter.create_highlight_reel(
                        video_path=video_path,
                        search_results=filtered_results,
                        query=request.query,
                        buffer_seconds=request.buffer_seconds
                    )
                    compilation_url = compilation_info['url']
                    logger.info(f"✅ Compilation created successfully!")
                
            except Exception as e:
                logger.error(f"❌ Failed to create video compilation: {e}")
                import traceback
                logger.error(f"   Traceback: {traceback.format_exc()}")
                compilation_url = None
        
        # Step 7: Build final response
        logger.info(f"📦 STEP 7: RESPONSE BUILDING")
        response = {
            "query": request.query,
            "video_id": request.video_id,
            "convex_video_id": convex_video_id,
            "local_video_id": local_video_id,
            "filename": filename,
            "results": search_results,
            "total_results": len(search_results),
            "compilation_url": compilation_url,
            "compilation_info": compilation_info,
            "average_similarity": sum(r['similarity'] for r in search_results) / len(search_results),
            "debug_info": {
                "raw_results_count": len(raw_results),
                "filtered_results_count": len(filtered_results),
                "min_similarity": request.min_similarity,
                "query_embedding_dim": len(query_embedding),
                "video_status": video_info.get('status'),
                "video_duration": video_info.get('duration')
            },
            "message": f"Found {len(search_results)} semantic matches for '{request.query}'" + 
                      (f" with compilation created" if compilation_url else "")
        }
        
        logger.info(f"✅ ENHANCED_SEMANTIC_SEARCH_COMPLETE")
        logger.info(f"   Results: {len(search_results)}")
        logger.info(f"   Compilation: {'Yes' if compilation_url else 'No'}")
        logger.info(f"   Average Similarity: {response['average_similarity']:.4f}")
        logger.info(f"=" * 60)
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"💥 Enhanced semantic search failed: {e}")
        import traceback
        logger.error(f"   Traceback: {traceback.format_exc()}")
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


@router.get("/compilations")
async def list_compilations():
    """List all compilation history."""
    try:
        compilations = await convex_client.get_recent_compilations(limit=50)
        
        # Format for frontend
        formatted_compilations = []
        for comp in compilations:
            formatted_compilations.append({
                "id": comp.get("_id"),
                "query": comp.get("query"),
                "filename": comp.get("filename"),
                "url": comp.get("url"),
                "duration": comp.get("duration"),
                "total_segments": comp.get("totalSegments"),
                "average_similarity": comp.get("averageSimilarity"),
                "created_at": comp.get("createdAt"),
                "original_video_id": comp.get("originalVideoId"),
                "segments": comp.get("segments", [])
            })
        
        return {
            "compilations": formatted_compilations,
            "total": len(formatted_compilations)
        }
        
    except Exception as e:
        logger.error(f"Failed to list compilations: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list compilations: {str(e)}")


@router.get("/compilations/{video_id}")
async def list_compilations_by_video(video_id: str):
    """List compilations for a specific video."""
    try:
        # Try to get Convex video ID
        try:
            from app.services.video_id_mapper import video_id_mapper
            video_info = await video_id_mapper.get_video_info_by_any_id(video_id)
            if video_info:
                convex_video_id = video_info['convex_id']
            else:
                convex_video_id = video_id  # Fallback
        except Exception:
            convex_video_id = video_id  # Fallback
        
        compilations = await convex_client.list_compilations_by_video(convex_video_id)
        
        # Format for frontend
        formatted_compilations = []
        for comp in compilations:
            formatted_compilations.append({
                "id": comp.get("_id"),
                "query": comp.get("query"),
                "filename": comp.get("filename"),
                "url": comp.get("url"),
                "duration": comp.get("duration"),
                "total_segments": comp.get("totalSegments"),
                "average_similarity": comp.get("averageSimilarity"),
                "created_at": comp.get("createdAt"),
                "segments": comp.get("segments", [])
            })
        
        return {
            "video_id": video_id,
            "convex_video_id": convex_video_id,
            "compilations": formatted_compilations,
            "total": len(formatted_compilations)
        }
        
    except Exception as e:
        logger.error(f"Failed to list compilations for video {video_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list compilations: {str(e)}")
