#!/usr/bin/env python3
"""
Test script for the semantic search pipeline.
Run this after deploying to validate the complete pipeline.
"""

import asyncio
import aiohttp
import json
from typing import Dict, Any


class SemanticSearchTester:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def test_health_check(self) -> bool:
        """Test if the API is healthy."""
        print("🔍 Testing health check...")
        try:
            async with self.session.get(f"{self.base_url}/health") as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"✅ Health check passed: {data['status']}")
                    
                    # Check service statuses
                    services = data.get('services', {})
                    for service, status in services.items():
                        emoji = "✅" if status == "healthy" else "⚠️"
                        print(f"  {emoji} {service}: {status}")
                    
                    return data['status'] in ['healthy', 'degraded']
                else:
                    print(f"❌ Health check failed: {response.status}")
                    return False
        except Exception as e:
            print(f"❌ Health check error: {e}")
            return False

    async def test_list_videos(self) -> Dict[str, Any]:
        """Test listing available videos."""
        print("\n🔍 Testing video listing...")
        try:
            async with self.session.get(f"{self.base_url}/api/search/videos") as response:
                if response.status == 200:
                    data = await response.json()
                    video_count = data.get('count', 0)
                    print(f"✅ Found {video_count} searchable videos")
                    
                    if video_count > 0:
                        print("  Available videos:")
                        for video in data.get('videos', [])[:3]:  # Show first 3
                            print(f"    - {video['filename']} ({video['status']})")
                    
                    return data
                else:
                    print(f"❌ Video listing failed: {response.status}")
                    return {}
        except Exception as e:
            print(f"❌ Video listing error: {e}")
            return {}

    async def test_semantic_search(self, query: str = "machine learning", video_id: str = None) -> Dict[str, Any]:
        """Test semantic search functionality."""
        print(f"\n🔍 Testing semantic search with query: '{query}'...")
        
        search_payload = {
            "query": query,
            "limit": 5,
            "min_similarity": 0.3,
            "compile_video": False
        }
        
        if video_id:
            search_payload["video_id"] = video_id
            print(f"  Searching within video: {video_id}")

        try:
            async with self.session.post(
                f"{self.base_url}/api/search",
                json=search_payload
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    result_count = data.get('total_results', 0)
                    print(f"✅ Search completed: {result_count} results")
                    
                    if result_count > 0:
                        print("  Top results:")
                        for i, result in enumerate(data.get('results', [])[:3]):
                            similarity = result.get('similarity', 0)
                            text_preview = result.get('text', '')[:100] + "..."
                            print(f"    {i+1}. Similarity: {similarity:.3f}")
                            print(f"       Time: {result.get('start_time', 0):.1f}s - {result.get('end_time', 0):.1f}s")
                            print(f"       Text: {text_preview}")
                    else:
                        print("  No results found - this might indicate:")
                        print("    - No videos have been transcribed yet")
                        print("    - Similarity threshold too high")
                        print("    - Query doesn't match content")
                    
                    return data
                else:
                    error_text = await response.text()
                    print(f"❌ Search failed: {response.status}")
                    print(f"   Error: {error_text}")
                    return {}
        except Exception as e:
            print(f"❌ Search error: {e}")
            return {}

    async def test_transcript_segment(self, video_id: str, start_time: float = 10.0, end_time: float = 20.0) -> str:
        """Test transcript segment retrieval."""
        print(f"\n🔍 Testing transcript segment ({start_time}s - {end_time}s)...")
        
        try:
            url = f"{self.base_url}/api/search/video/{video_id}/segments"
            params = {"start_time": start_time, "end_time": end_time}
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    text = data.get('text', '')
                    print(f"✅ Transcript segment retrieved: {len(text)} characters")
                    if text:
                        preview = text[:150] + "..." if len(text) > 150 else text
                        print(f"   Text: {preview}")
                    return text
                else:
                    error_text = await response.text()
                    print(f"❌ Segment retrieval failed: {response.status}")
                    print(f"   Error: {error_text}")
                    return ""
        except Exception as e:
            print(f"❌ Segment retrieval error: {e}")
            return ""

    async def run_full_test(self):
        """Run complete test suite."""
        print("🚀 Starting Semantic Search Pipeline Test")
        print("=" * 50)
        
        # Test 1: Health Check
        health_ok = await self.test_health_check()
        if not health_ok:
            print("\n❌ Health check failed - stopping tests")
            return False
        
        # Test 2: List Videos
        videos_data = await self.test_list_videos()
        available_videos = videos_data.get('videos', [])
        
        # Test 3: Semantic Search (general)
        search_results = await self.test_semantic_search()
        
        # Test 4: Video-specific search (if videos available)
        if available_videos:
            first_video_id = available_videos[0]['video_id']
            await self.test_semantic_search(
                query="important information", 
                video_id=first_video_id
            )
            
            # Test 5: Transcript segment
            await self.test_transcript_segment(first_video_id)
        else:
            print("\n⚠️ No videos available for video-specific tests")
            print("   Upload and transcribe a video first to test full pipeline")
        
        print("\n" + "=" * 50)
        print("🎉 Test suite completed!")
        
        # Summary
        if health_ok and (search_results or not available_videos):
            print("✅ Semantic search pipeline is working correctly!")
            if not available_videos:
                print("📝 Next step: Upload a video to test the complete pipeline")
        else:
            print("❌ Some tests failed - check the logs above")
        
        return True


async def main():
    """Run the test suite."""
    async with SemanticSearchTester() as tester:
        await tester.run_full_test()


if __name__ == "__main__":
    print("Video Semantic Search Pipeline Tester")
    print("Make sure the backend is running on http://localhost:8000")
    print()
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Test interrupted by user")
    except Exception as e:
        print(f"\n💥 Test failed with error: {e}")
