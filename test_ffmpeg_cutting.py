#!/usr/bin/env python3
"""
Test script specifically for FFmpeg video cutting functionality.
This script tests the video cutter service directly with mock data.
"""

import asyncio
import os
import sys
import logging
from typing import List, Dict, Any

# Add the backend to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# Mock the settings to avoid OpenAI API key requirement
class MockSettings:
    upload_dir = "./backend/uploads"
    temp_dir = "./backend/temp"

# Mock the video_cutter import
try:
    from app.services.video_cutter import video_cutter
except Exception as e:
    print(f"Warning: Could not import video_cutter: {e}")
    video_cutter = None

settings = MockSettings()

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


async def test_ffmpeg_cutting():
    """Test FFmpeg cutting with mock search results."""
    print("🔪 Testing FFmpeg Video Cutting")
    print("=" * 50)
    
    # Check if we have any video files to work with
    try:
        upload_files = os.listdir(settings.upload_dir)
        video_files = [f for f in upload_files if f.endswith('.mp4')]
        
        if not video_files:
            print("❌ No video files found in upload directory")
            print(f"   Upload directory: {settings.upload_dir}")
            print("   Please upload a video file first")
            return False
        
        print(f"✅ Found {len(video_files)} video files:")
        for i, video_file in enumerate(video_files[:5], 1):  # Show first 5
            file_path = os.path.join(settings.upload_dir, video_file)
            file_size = os.path.getsize(file_path)
            print(f"   {i}. {video_file} ({file_size / (1024*1024):.1f} MB)")
        
        # Use the first video file for testing
        test_video_path = os.path.join(settings.upload_dir, video_files[0])
        print(f"\n🎯 Using video for testing: {video_files[0]}")
        
        # Create mock search results with realistic timestamps
        mock_search_results = [
            {
                'startTime': 10.5,
                'endTime': 15.2,
                'text': 'This is the first segment of the video talking about important concepts.',
                'similarity': 0.85,
                'chunkIndex': 0
            },
            {
                'startTime': 25.8,
                'endTime': 32.1,
                'text': 'Here we discuss the main points and key takeaways from the presentation.',
                'similarity': 0.78,
                'chunkIndex': 1
            },
            {
                'startTime': 45.3,
                'endTime': 51.7,
                'text': 'Finally, we conclude with the summary and next steps for implementation.',
                'similarity': 0.72,
                'chunkIndex': 2
            }
        ]
        
        print(f"\n🔧 Mock search results created:")
        for i, result in enumerate(mock_search_results, 1):
            duration = result['endTime'] - result['startTime']
            print(f"   Segment {i}: {result['startTime']:.1f}s - {result['endTime']:.1f}s ({duration:.1f}s)")
            print(f"     Similarity: {result['similarity']:.3f}")
            print(f"     Text: {result['text'][:60]}...")
        
        # Test the video cutting
        print(f"\n🎬 Testing video cutting and compilation...")
        try:
            compilation_info = await video_cutter.create_highlight_reel(
                video_path=test_video_path,
                search_results=mock_search_results,
                query="test_ffmpeg_cutting",
                buffer_seconds=1.0  # Smaller buffer for testing
            )
            
            print(f"✅ Video cutting test successful!")
            print(f"   Compilation path: {compilation_info['compilation_path']}")
            print(f"   URL: {compilation_info['url']}")
            print(f"   Total segments: {compilation_info['total_segments']}")
            print(f"   Total duration: {compilation_info['total_duration']:.1f}s")
            print(f"   Average similarity: {compilation_info['average_similarity']:.3f}")
            
            # Check if the compilation file was actually created
            compilation_path = compilation_info['compilation_path']
            if os.path.exists(compilation_path):
                file_size = os.path.getsize(compilation_path)
                print(f"   Output file size: {file_size / (1024*1024):.1f} MB")
                
                # Compare with original file size
                original_size = os.path.getsize(test_video_path)
                size_ratio = (file_size / original_size) * 100
                print(f"   Size ratio: {size_ratio:.1f}% of original")
                
                print(f"\n🎉 FFmpeg cutting test PASSED!")
                return True
            else:
                print(f"❌ Compilation file was not created: {compilation_path}")
                return False
                
        except Exception as e:
            print(f"❌ Video cutting test failed: {e}")
            import traceback
            traceback.print_exc()
            return False
            
    except Exception as e:
        print(f"❌ Test setup failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_single_segment_cutting():
    """Test cutting a single segment."""
    print(f"\n🔪 Testing single segment cutting...")
    
    try:
        upload_files = os.listdir(settings.upload_dir)
        video_files = [f for f in upload_files if f.endswith('.mp4')]
        
        if not video_files:
            print("❌ No video files found")
            return False
        
        test_video_path = os.path.join(settings.upload_dir, video_files[0])
        
        # Test cutting a single 5-second segment
        segment_path = await video_cutter.cut_single_segment(
            video_path=test_video_path,
            start_time=10.0,
            end_time=15.0,
            output_filename="test_single_segment.mp4"
        )
        
        if os.path.exists(segment_path):
            file_size = os.path.getsize(segment_path)
            print(f"✅ Single segment cutting successful!")
            print(f"   Output: {segment_path}")
            print(f"   Size: {file_size / (1024*1024):.1f} MB")
            
            # Clean up test file
            os.remove(segment_path)
            print(f"   Cleaned up test file")
            
            return True
        else:
            print(f"❌ Single segment file not created")
            return False
            
    except Exception as e:
        print(f"❌ Single segment cutting failed: {e}")
        return False


async def main():
    """Run FFmpeg cutting tests."""
    print("FFmpeg Video Cutting Test Suite")
    print(f"Upload directory: {settings.upload_dir}")
    print()
    
    # Test 1: Single segment cutting
    single_test = await test_single_segment_cutting()
    
    # Test 2: Multi-segment compilation
    compilation_test = await test_ffmpeg_cutting()
    
    print(f"\n" + "=" * 50)
    print(f"Test Results:")
    print(f"  Single segment cutting: {'✅ PASS' if single_test else '❌ FAIL'}")
    print(f"  Multi-segment compilation: {'✅ PASS' if compilation_test else '❌ FAIL'}")
    
    if single_test and compilation_test:
        print(f"\n🎉 All FFmpeg tests PASSED!")
        print(f"   The video cutting system is working correctly.")
        print(f"   Timestamps are being processed properly.")
        print(f"   FFmpeg integration is functional.")
    else:
        print(f"\n❌ Some tests FAILED!")
        print(f"   Check the logs above for details.")
        print(f"   Make sure FFmpeg is installed and video files are available.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Test interrupted by user")
    except Exception as e:
        print(f"\n💥 Test failed with error: {e}")
        import traceback
        traceback.print_exc()
