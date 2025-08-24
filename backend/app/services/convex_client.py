import aiohttp
import asyncio
import json
import logging
import os
from typing import Dict, Any, List, Optional, BinaryIO
from datetime import datetime

from app.config import settings

logger = logging.getLogger(__name__)


class ConvexClient:
    """Client for interacting with Convex backend."""
    
    def __init__(self):
        # Use your Convex URLs
        self.convex_url = "https://affable-deer-857.convex.cloud"
        self.http_actions_url = "https://affable-deer-857.convex.site"
        self.session: Optional[aiohttp.ClientSession] = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create HTTP session."""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30)
            )
        return self.session
    
    async def close(self):
        """Close HTTP session."""
        if self.session and not self.session.closed:
            await self.session.close()
    
    async def _call_function(self, function_name: str, args: Dict[str, Any] = None) -> Any:
        """Call a Convex function."""
        if args is None:
            args = {}
        
        session = await self._get_session()
        url = f"{self.http_actions_url}/api/{function_name}"
        
        try:
            async with session.post(url, json=args) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error_text = await response.text()
                    logger.error(f"Convex function {function_name} failed: {error_text}")
                    raise Exception(f"Convex error: {error_text}")
        except Exception as e:
            logger.error(f"Failed to call Convex function {function_name}: {e}")
            raise
    
    # Test Functions
    async def ping(self) -> Dict[str, Any]:
        """Test connectivity to Convex."""
        return await self._call_function("test:ping")
    
    async def echo(self, message: str) -> Dict[str, Any]:
        """Echo test with message."""
        return await self._call_function("test:echo", {"message": message})
    
    # Video Functions
    async def create_video(self, filename: str, status: str = "processing") -> str:
        """Create a new video record."""
        result = await self._call_function("videos:create", {
            "filename": filename,
            "status": status
        })
        return result
    
    async def get_video(self, video_id: str) -> Dict[str, Any]:
        """Get video by ID."""
        return await self._call_function("videos:get", {"videoId": video_id})
    
    async def list_videos(self) -> List[Dict[str, Any]]:
        """List all videos."""
        return await self._call_function("videos:list")
    
    async def update_video_status(self, video_id: str, status: str, duration: float = None, language: str = None) -> None:
        """Update video processing status."""
        args = {
            "videoId": video_id,
            "status": status
        }
        if duration is not None:
            args["duration"] = duration
        if language is not None:
            args["language"] = language
        await self._call_function("videos:updateStatus", args)
    
    async def update_video_metadata(self, video_id: str, metadata: Dict[str, Any]) -> None:
        """Update video metadata."""
        await self._call_function("videos:updateMetadata", {
            "id": video_id,
            **metadata
        })
    
    async def delete_video(self, video_id: str) -> None:
        """Delete video record."""
        await self._call_function("videos:deleteVideo", {"id": video_id})
    
    # Transcript Functions
    async def store_transcripts(self, video_id: str, words: List[Dict[str, Any]]) -> None:
        """Store word-level transcripts in batches."""
        await self._call_function("transcripts:batchInsert", {
            "videoId": video_id,
            "words": words
        })
    
    async def get_transcript_by_video(self, video_id: str) -> List[Dict[str, Any]]:
        """Get transcript for a video."""
        return await self._call_function("transcripts:getByVideo", {"videoId": video_id})
    
    async def get_transcript_segment(self, video_id: str, start_time: float, end_time: float) -> str:
        """Get transcript text for a specific time segment."""
        return await self._call_function("transcripts:getSegment", {
            "videoId": video_id,
            "startTime": start_time,
            "endTime": end_time
        })
    
    async def update_transcript_status(self, transcript_id: str, status: str) -> None:
        """Update transcript status."""
        await self._call_function("transcripts:updateStatus", {
            "id": transcript_id,
            "status": status
        })
    
    async def search_transcript_words(self, video_id: str, query: str) -> List[Dict[str, Any]]:
        """Search within transcript."""
        return await self._call_function("transcripts:searchWords", {
            "videoId": video_id,
            "query": query
        })
    
    async def get_words_in_range(self, video_id: str, start_time: float, end_time: float) -> List[Dict[str, Any]]:
        """Get transcript words in time range."""
        return await self._call_function("transcripts:getWordsInRange", {
            "videoId": video_id,
            "startTime": start_time,
            "endTime": end_time
        })
    
    # Edit Action Functions
    async def create_edit_action(self, edit_data: Dict[str, Any]) -> str:
        """Create edit action."""
        result = await self._call_function("editActions:create", edit_data)
        return result["id"]
    
    async def get_edits_by_video(self, video_id: str) -> List[Dict[str, Any]]:
        """Get all edits for a video."""
        return await self._call_function("editActions:getByVideo", {"videoId": video_id})
    
    async def update_edit_status(self, edit_id: str, status: str, progress: float = None) -> None:
        """Update edit action status."""
        data = {"id": edit_id, "status": status}
        if progress is not None:
            data["progress"] = progress
        await self._call_function("editActions:updateStatus", data)
    
    async def get_pending_edits(self) -> List[Dict[str, Any]]:
        """Get pending edit actions."""
        return await self._call_function("editActions:getPending")
    
    async def delete_edit_action(self, edit_id: str) -> None:
        """Delete edit action."""
        await self._call_function("editActions:deleteAction", {"id": edit_id})

    # Embeddings Functions
    async def store_embeddings(self, video_id: str, chunks: List[Dict[str, Any]]) -> None:
        """Store embeddings chunks in batches."""
        await self._call_function("embeddings:batchInsert", {
            "videoId": video_id,
            "chunks": chunks
        })
    
    async def search_semantic(self, query_embedding: List[float], video_id: str = None, limit: int = 10) -> List[Dict[str, Any]]:
        """Perform semantic search using embeddings."""
        args = {
            "embedding": query_embedding,
            "limit": limit
        }
        if video_id:
            args["videoId"] = video_id
        return await self._call_function("embeddings:search", args)
    
    async def get_embeddings_by_video(self, video_id: str) -> List[Dict[str, Any]]:
        """Get all embeddings for a video."""
        return await self._call_function("embeddings:getByVideo", {"videoId": video_id})

    # Compilation Functions
    async def create_compilation(self, compilation_data: Dict[str, Any]) -> str:
        """Create a new compilation record."""
        return await self._call_function("compilations:create", compilation_data)
    
    async def get_compilation(self, compilation_id: str) -> Dict[str, Any]:
        """Get compilation by ID."""
        return await self._call_function("compilations:get", {"compilationId": compilation_id})
    
    async def list_compilations(self) -> List[Dict[str, Any]]:
        """List all compilations."""
        return await self._call_function("compilations:list")
    
    async def list_compilations_by_video(self, video_id: str) -> List[Dict[str, Any]]:
        """List compilations for a specific video."""
        return await self._call_function("compilations:listByVideo", {"videoId": video_id})
    
    async def get_recent_compilations(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get recent compilations for history."""
        return await self._call_function("compilations:getRecent", {"limit": limit})

    # File Storage Functions
    async def upload_file(self, file_path: str, compilation_id: str = None, video_id: str = None) -> Dict[str, Any]:
        """
        Upload a file to Convex storage.
        
        Args:
            file_path: Path to the file to upload
            compilation_id: Optional compilation ID to associate with the file
            video_id: Optional video ID to associate with the file
        
        Returns:
            Dict with file ID and storage URL
        """
        try:
            # Check if file exists
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"File not found: {file_path}")
            
            # Get file info
            file_size = os.path.getsize(file_path)
            file_name = os.path.basename(file_path)
            file_type = "video/mp4" if file_name.endswith('.mp4') else "application/octet-stream"
            
            logger.info(f"📤 Uploading file to Convex storage: {file_name} ({file_size / (1024*1024):.1f} MB)")
            
            # Step 1: Generate upload URL
            upload_url_response = await self._call_function("storage:generateUploadUrl")
            upload_url = upload_url_response.get("uploadUrl")
            
            if not upload_url:
                raise Exception("Failed to generate upload URL")
            
            logger.info(f"   Generated upload URL")
            
            # Step 2: Upload file to the URL
            session = await self._get_session()
            with open(file_path, 'rb') as file:
                file_data = file.read()
                
                # Upload the file
                async with session.post(
                    upload_url, 
                    data=file_data,
                    headers={"Content-Type": file_type}
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise Exception(f"Failed to upload file: {error_text}")
                    
                    upload_response = await response.json()
                    storage_id = upload_response.get("storageId")
                    
                    if not storage_id:
                        raise Exception("No storage ID returned from upload")
                    
                    logger.info(f"   File uploaded successfully, storage ID: {storage_id}")
            
            # Step 3: Store file metadata in database
            file_metadata = {
                "storageId": storage_id,
                "fileName": file_name,
                "fileType": file_type,
                "fileSize": file_size,
            }
            
            if compilation_id:
                file_metadata["compilationId"] = compilation_id
            if video_id:
                file_metadata["videoId"] = video_id
            
            file_record = await self._call_function("storage:storeFile", file_metadata)
            file_id = file_record.get("fileId")
            
            logger.info(f"✅ File stored in Convex with ID: {file_id}")
            
            # Get the public URL
            url_response = await self._call_function("storage:getFileUrl", {"storageId": storage_id})
            public_url = url_response.get("url")
            
            return {
                "fileId": file_id,
                "storageId": storage_id,
                "url": public_url,
                "fileName": file_name,
                "fileSize": file_size
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to upload file to Convex: {e}")
            raise
    
    async def get_file_url(self, storage_id: str) -> str:
        """Get the public URL for a stored file."""
        response = await self._call_function("storage:getFileUrl", {"storageId": storage_id})
        return response.get("url")


# Global Convex client instance
convex_client = ConvexClient()
