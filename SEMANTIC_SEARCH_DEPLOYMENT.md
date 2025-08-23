# Video Semantic Search Pipeline - Deployment Guide

## 🎯 Overview

This guide will help you deploy the complete semantic search pipeline from 80% to 100% completion.

## ✅ What Was Completed

### 1. Convex Schema & Functions
- `convex/schema.ts` - Complete database schema with vector indexing
- `convex/videos.ts` - Video CRUD operations
- `convex/transcripts.ts` - Word-level transcript storage and retrieval
- `convex/embeddings.ts` - Semantic search with cosine similarity

### 2. Python Backend Integration
- Updated `app/services/convex_client.py` with new persistence methods
- Enhanced `app/services/transcription.py` with chunking strategy (30-second chunks, 5-second overlap)
- Added automatic embedding generation and Convex storage
- Created `app/routers/search.py` with semantic search endpoints

### 3. New API Endpoints
- `POST /api/search` - Semantic search with video compilation
- `GET /api/search/videos` - List searchable videos
- `GET /api/search/video/{video_id}/segments` - Get transcript segments
- `GET /api/search/similar/{video_id}` - Find similar content within video

## 🚀 Deployment Steps

### Step 1: Deploy Convex Functions
```bash
cd /Users/guestaccount/Documents/GitHub/prompt-cut
npx convex deploy
```

### Step 2: Update Environment Variables
Ensure your Python backend has access to the Convex URL. The current configuration uses:
- Convex URL: `https://affable-deer-857.convex.cloud`
- HTTP Actions: `https://affable-deer-857.convex.site`

### Step 3: Install Dependencies (if needed)
```bash
cd backend
pip install aiohttp openai
```

### Step 4: Test the Pipeline
```bash
cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 🧪 Testing the Complete Pipeline

### 1. Upload and Process Video
```bash
# Upload a video file
curl -X POST "http://localhost:8000/api/upload" \
  -F "file=@your_video.mp4"

# Note the video_id from response
# Transcription will automatically:
# - Create Convex video record
# - Generate word-level transcripts
# - Create 30-second chunks with overlap
# - Generate embeddings for each chunk
# - Store everything in Convex
```

### 2. Perform Semantic Search
```bash
# Search across all videos
curl -X POST "http://localhost:8000/api/search" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "machine learning algorithms",
    "limit": 10,
    "min_similarity": 0.5,
    "compile_video": false
  }'

# Search within specific video
curl -X POST "http://localhost:8000/api/search" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "data preprocessing steps",
    "video_id": "your_convex_video_id",
    "limit": 5,
    "compile_video": true
  }'
```

### 3. List Available Videos
```bash
curl "http://localhost:8000/api/search/videos"
```

### 4. Get Transcript Segment
```bash
curl "http://localhost:8000/api/search/video/{video_id}/segments?start_time=10.5&end_time=25.0"
```

## 🔧 Configuration Options

### Chunking Strategy
In `transcription.py`, you can adjust:
- `chunk_duration`: Default 30 seconds
- Overlap: Default 5 seconds and 10 words
- Minimum chunk length: Default 20 characters

### Similarity Threshold
In search requests, adjust `min_similarity`:
- `0.8+`: Very similar content
- `0.6-0.8`: Moderately similar
- `0.4-0.6`: Loosely related
- `<0.4`: May not be relevant

### Embedding Model
Currently uses `text-embedding-3-small` (1536 dimensions). You can change this in:
- `app/services/embeddings.py`
- Update dimensions in `convex/schema.ts` if changing models

## 🎬 Video Compilation Feature

When `compile_video: true` is set in search requests, the system will:
1. Extract matching segments with 2-second buffers
2. Create a compilation video in the background
3. Return a URL for download (currently placeholder)

To fully implement compilation:
1. Ensure `video_processor.compile_segments()` method exists
2. Set up file serving for compiled videos
3. Add compilation status tracking

## 📊 Performance Considerations

### Embedding Generation
- Each chunk generates one embedding (~1536 dimensions)
- For a 10-minute video: ~20 chunks = ~20 API calls to OpenAI
- Consider batch processing for large videos

### Search Performance
- Convex vector search is used when available
- Fallback to cosine similarity calculation
- Consider caching frequently searched embeddings

### Storage
- Word-level transcripts: ~1 record per word
- Embeddings: ~1 record per 30-second chunk
- Monitor Convex storage usage for large video libraries

## 🐛 Troubleshooting

### Common Issues

1. **Convex Connection Failed**
   ```bash
   # Check Convex status
   curl "http://localhost:8000/health"
   ```

2. **Embedding Generation Failed**
   - Verify OpenAI API key in environment
   - Check OpenAI API quota/limits

3. **No Search Results**
   - Verify video transcription completed successfully
   - Check similarity threshold (try lowering to 0.3)
   - Ensure embeddings were generated and stored

4. **Import Errors**
   - Install missing packages: `pip install aiohttp openai whisper`

### Debug Logging
Enable debug logging in `app/config.py`:
```python
LOG_LEVEL = "DEBUG"
```

## 🎉 Success Criteria

Your pipeline is working correctly when:
1. ✅ Video uploads trigger automatic transcription + embedding
2. ✅ Semantic search returns relevant results with similarity scores
3. ✅ Search results include accurate timestamps
4. ✅ Video compilation (if enabled) creates downloadable files
5. ✅ Health check shows all services as "healthy"

## 🔄 Next Steps

Consider implementing:
- Real-time search suggestions
- Search result highlighting in video player
- Advanced filtering (by speaker, topic, etc.)
- Cross-video semantic search
- Search analytics and optimization
