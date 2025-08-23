from convex import ConvexClient as ConvexPyClient
from typing import Dict, Any, Optional, List
from app.config import settings
import asyncio
import functools

class ConvexClient:
    def __init__(self):
        self.convex_url = settings.convex_url
        self._client = None
    
    def _get_client(self):
        """Get or create the Convex client"""
        if self._client is None:
            self._client = ConvexPyClient(self.convex_url)
        return self._client
    
    async def _run_sync_in_thread(self, func, *args, **kwargs):
        """Run synchronous Convex operations in a thread pool"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, functools.partial(func, *args, **kwargs))
    
    async def _make_request(self, function_name: str, args: Dict[str, Any], is_mutation: bool = False) -> Any:
        """Make a request to Convex function using HTTP API"""
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                # Convert function_name from "module:function" to "module/function" for HTTP API
                path = function_name.replace(":", "/")
                url = f"{self.convex_url}/api/run/{path}"
                
                response = await client.post(
                    url,
                    json={"args": args},
                    headers={"Content-Type": "application/json"},
                    timeout=30.0
                )
                response.raise_for_status()
                result = response.json()
                
                # Extract the actual value from Convex response format
                if "value" in result:
                    return result["value"]
                else:
                    return result
                    
        except Exception as e:
            print(f"Convex request failed for {function_name}: {str(e)}")
            raise
    
    # Video operations
    async def create_video(self, video_data: Dict[str, Any]) -> str:
        """Create a new video record"""
        result = await self._make_request("videos:create", video_data, is_mutation=True)
        return result
    
    async def get_video(self, video_id: str) -> Optional[Dict[str, Any]]:
        """Get video by ID"""
        result = await self._make_request("videos:get", {"id": video_id})
        return result
    
    async def list_videos(self) -> List[Dict[str, Any]]:
        """List all videos"""
        result = await self._make_request("videos:list", {})
        return result
    
    async def update_video_status(self, video_id: str, status: str) -> None:
        """Update video status"""
        await self._make_request("videos:updateStatus", {
            "id": video_id,
            "status": status
        }, is_mutation=True)
    
    async def update_video_metadata(self, video_id: str, metadata: Dict[str, Any]) -> None:
        """Update video metadata"""
        await self._make_request("videos:updateMetadata", {
            "id": video_id,
            "metadata": metadata
        }, is_mutation=True)
    
    async def delete_video(self, video_id: str) -> None:
        """Delete video"""
        await self._make_request("videos:deleteVideo", {"id": video_id}, is_mutation=True)
    
    # Transcript operations
    async def create_transcript(self, transcript_data: Dict[str, Any]) -> str:
        """Create a new transcript"""
        result = await self._make_request("transcripts:create", transcript_data, is_mutation=True)
        return result
    
    async def get_transcript_by_video(self, video_id: str) -> Optional[Dict[str, Any]]:
        """Get transcript by video ID"""
        result = await self._make_request("transcripts:getByVideo", {"videoId": video_id})
        return result
    
    async def update_transcript_status(self, transcript_id: str, status: str) -> None:
        """Update transcript status"""
        await self._make_request("transcripts:updateStatus", {
            "id": transcript_id,
            "status": status
        })
    
    async def search_transcript(self, video_id: str, query: str, start_time: Optional[float] = None, end_time: Optional[float] = None) -> List[Dict[str, Any]]:
        """Search transcript words"""
        args = {"videoId": video_id, "query": query}
        if start_time is not None:
            args["startTime"] = start_time
        if end_time is not None:
            args["endTime"] = end_time
        
        result = await self._make_request("transcripts:searchWords", args)
        return result
    
    async def get_words_in_range(self, video_id: str, start_time: float, end_time: float) -> List[Dict[str, Any]]:
        """Get transcript words in time range"""
        result = await self._make_request("transcripts:getWordsInRange", {
            "videoId": video_id,
            "startTime": start_time,
            "endTime": end_time
        })
        return result
    
    # Edit actions operations
    async def create_edit_action(self, edit_data: Dict[str, Any]) -> str:
        """Create a new edit action"""
        result = await self._make_request("editActions:create", edit_data)
        return result
    
    async def get_edit_actions_by_video(self, video_id: str) -> List[Dict[str, Any]]:
        """Get edit actions by video ID"""
        result = await self._make_request("editActions:getByVideo", {"videoId": video_id})
        return result
    
    async def update_edit_action_status(self, action_id: str, status: str, result: Optional[Dict[str, Any]] = None) -> None:
        """Update edit action status"""
        args = {"id": action_id, "status": status}
        if result:
            args["result"] = result
        
        await self._make_request("editActions:updateStatus", args)
    
    async def get_pending_edit_actions(self) -> List[Dict[str, Any]]:
        """Get pending edit actions"""
        result = await self._make_request("editActions:getPending", {})
        return result
    
    async def delete_edit_action(self, action_id: str) -> None:
        """Delete edit action"""
        await self._make_request("editActions:deleteAction", {"id": action_id})
    
    # Chat operations
    async def create_chat_message(self, message_data: Dict[str, Any]) -> str:
        """Create a new chat message"""
        result = await self._make_request("chatMessages:create", message_data)
        return result
    
    async def get_chat_messages_by_video(self, video_id: str) -> List[Dict[str, Any]]:
        """Get chat messages by video ID"""
        result = await self._make_request("chatMessages:getByVideo", {"videoId": video_id})
        return result
    
    # Helper methods
    async def create_transcript_job(self, video_id: str, audio_path: str) -> str:
        """Create a transcript job (placeholder for now)"""
        # This would typically create a job record and trigger transcription
        # For now, we'll just create a placeholder
        return await self.create_transcript({
            "videoId": video_id,
            "words": [],
            "status": "pending"
        })
    
    # Test operations
    async def ping(self) -> Dict[str, Any]:
        """Test Convex connectivity with a simple ping"""
        result = await self._make_request("test:ping", {})
        return result
    
    async def echo(self, message: str) -> Dict[str, Any]:
        """Test Convex with echo function"""
        result = await self._make_request("test:echo", {"message": message})
        return result
    
    async def create_test_entry(self, name: str, data: Optional[str] = None) -> Dict[str, Any]:
        """Create a test entry"""
        args = {"name": name}
        if data:
            args["data"] = data
        result = await self._make_request("test:createTestEntry", args, is_mutation=True)
        return result
    
    async def get_test_entries(self) -> Dict[str, Any]:
        """Get all test entries"""
        result = await self._make_request("test:getTestEntries", {})
        return result

    async def close(self):
        """Close the Convex client"""
        if self._client:
            # Convex Python client doesn't need explicit closing
            self._client = None
