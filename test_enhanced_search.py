#!/usr/bin/env python3
"""
Enhanced test script for semantic search with detailed logging and debugging.
This script tests the new enhanced search endpoint and provides comprehensive output.
"""

import asyncio
import aiohttp
import json
import sys
from typing import Dict, Any, Optional


class EnhancedSearchTester:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def test_debug_video_mappings(self) -> Dict[str, Any]:
        """Test the debug endpoint to see all video mappings."""
        print("🐛 Testing video mappings debug endpoint...")
        try:
            async with self.session.get(f"{self.base_url}/api/search/debug/videos") as response:
                if response.status == 200:
                    data = await response.json()
                    
                    print(f"✅ Debug info retrieved successfully")
                    print(f"   Total videos: {data.get('total_videos', 0)}")
                    print(f"   Upload directory: {data.get('upload_directory', 'N/A')}")
                    print(f"   Upload files: {len(data.get('upload_files', []))}")
                    
                    print(f"\n📋 Video Details:")
                    for i, video in enumerate(data.get('videos', []), 1):
                        print(f"   Video {i}:")
                        print(f"     Convex ID: {video.get('convex_id', 'N/A')}")
                        print(f"     Local ID: {video.get('local_id', 'N/A')}")
                        print(f"     Filename: {video.get('filename', 'N/A')}")
                        print(f"     Status: {video.get('status', 'N/A')}")
                        print(f"     Duration: {video.get('duration', 'N/A')}s")
                        print(f"     Found files: {len(video.get('found_files', []))}")
                        for file in video.get('found_files', []):
                            print(f"       - {file['path']} ({file['size_mb']} MB)")
                    
                    print(f"\n📂 Upload Directory Files:")
                    for file in data.get('upload_files', [])[:10]:  # Show first 10
                        print(f"   - {file['filename']} ({file['size_mb']} MB)")
                    
                    if len(data.get('upload_files', [])) > 10:
                        print(f"   ... and {len(data.get('upload_files', [])) - 10} more files")
                    
                    return data
                else:
                    error_text = await response.text()
                    print(f"❌ Debug endpoint failed: {response.status}")
                    print(f"   Error: {error_text}")
                    return {}
        except Exception as e:
            print(f"❌ Debug endpoint error: {e}")
            return {}

    async def test_enhanced_search(self, video_id: str, query: str) -> Dict[str, Any]:
        """Test the enhanced semantic search endpoint."""
        print(f"\n🔍 Testing enhanced semantic search...")
        print(f"   Video ID: {video_id}")
        print(f"   Query: '{query}'")
        
        search_payload = {
            "video_id": video_id,
            "query": query,
            "min_similarity": 0.2,  # Lower threshold for testing
            "limit": 5,
            "compile_video": True,
            "buffer_seconds": 2.0
        }
        
        try:
            async with self.session.post(
                f"{self.base_url}/api/search/enhanced",
                json=search_payload,
                headers={"Content-Type": "application/json"}
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    print(f"✅ Enhanced search completed successfully!")
                    print(f"   Results: {data.get('total_results', 0)}")
                    print(f"   Average similarity: {data.get('average_similarity', 0):.4f}")
                    print(f"   Compilation created: {'Yes' if data.get('compilation_url') else 'No'}")
                    
                    # Show ID mappings
                    print(f"\n🆔 Video ID Mappings:")
                    print(f"   Input ID: {data.get('video_id', 'N/A')}")
                    print(f"   Convex ID: {data.get('convex_video_id', 'N/A')}")
                    print(f"   Local ID: {data.get('local_video_id', 'N/A')}")
                    print(f"   Filename: {data.get('filename', 'N/A')}")
                    
                    # Show debug info
                    debug_info = data.get('debug_info', {})
                    print(f"\n🐛 Debug Information:")
                    print(f"   Raw results: {debug_info.get('raw_results_count', 'N/A')}")
                    print(f"   Filtered results: {debug_info.get('filtered_results_count', 'N/A')}")
                    print(f"   Query embedding dim: {debug_info.get('query_embedding_dim', 'N/A')}")
                    print(f"   Video status: {debug_info.get('video_status', 'N/A')}")
                    print(f"   Video duration: {debug_info.get('video_duration', 'N/A')}s")
                    
                    # Show search results with timestamps
                    print(f"\n📊 Search Results:")
                    for i, result in enumerate(data.get('results', []), 1):
                        start_time = result.get('start_time', 0)
                        end_time = result.get('end_time', 0)
                        duration = end_time - start_time
                        similarity = result.get('similarity', 0)
                        text_preview = result.get('text', '')[:100] + "..."
                        
                        print(f"   Result {i}:")
                        print(f"     Timestamp: {start_time:.3f}s - {end_time:.3f}s ({duration:.3f}s)")
                        print(f"     Similarity: {similarity:.4f}")
                        print(f"     Text: {text_preview}")
                    
                    # Show compilation info
                    if data.get('compilation_url'):
                        comp_info = data.get('compilation_info', {})
                        print(f"\n🎬 Compilation Information:")
                        print(f"   URL: {data.get('compilation_url')}")
                        print(f"   Segments: {comp_info.get('total_segments', 'N/A')}")
                        print(f"   Duration: {comp_info.get('total_duration', 'N/A'):.1f}s")
                        print(f"   Average similarity: {comp_info.get('average_similarity', 'N/A'):.4f}")
                    
                    return data
                    
                else:
                    error_text = await response.text()
                    print(f"❌ Enhanced search failed: {response.status}")
                    print(f"   Error: {error_text}")
                    return {}
                    
        except Exception as e:
            print(f"❌ Enhanced search error: {e}")
            return {}

    async def run_comprehensive_test(self):
        """Run a comprehensive test of the enhanced search system."""
        print("🚀 Enhanced Semantic Search Test")
        print("=" * 60)
        
        # Step 1: Get debug information
        debug_data = await self.test_debug_video_mappings()
        
        if not debug_data.get('videos'):
            print("\n❌ No videos found in the system")
            print("   Please upload and transcribe a video first")
            return False
        
        # Step 2: Test with first available video
        first_video = debug_data['videos'][0]
        video_id = first_video['convex_id']  # Use Convex ID
        
        print(f"\n🎯 Testing with video:")
        print(f"   Convex ID: {video_id}")
        print(f"   Filename: {first_video.get('filename', 'N/A')}")
        print(f"   Status: {first_video.get('status', 'N/A')}")
        
        # Test queries
        test_queries = [
            "machine learning",
            "important information", 
            "key points",
            "summary",
            "conclusion"
        ]
        
        for query in test_queries:
            search_result = await self.test_enhanced_search(video_id, query)
            if search_result.get('total_results', 0) > 0:
                print(f"\n✅ Found results for query: '{query}'")
                break
        else:
            print(f"\n⚠️ No results found for any test queries")
            print(f"   This might indicate:")
            print(f"   - Video hasn't been transcribed yet")
            print(f"   - Embeddings haven't been generated")
            print(f"   - Content doesn't match test queries")
        
        # Step 3: Test with local ID if available
        if first_video.get('local_id'):
            print(f"\n🔄 Testing with local ID: {first_video['local_id']}")
            await self.test_enhanced_search(first_video['local_id'], "test query")
        
        print(f"\n" + "=" * 60)
        print(f"🎉 Comprehensive test completed!")
        
        return True


async def main():
    """Run the enhanced search test."""
    if len(sys.argv) > 1:
        base_url = sys.argv[1]
    else:
        base_url = "http://localhost:8000"
    
    print(f"Enhanced Semantic Search Tester")
    print(f"Backend URL: {base_url}")
    print()
    
    async with EnhancedSearchTester(base_url) as tester:
        await tester.run_comprehensive_test()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Test interrupted by user")
    except Exception as e:
        print(f"\n💥 Test failed with error: {e}")
        import traceback
        traceback.print_exc()
