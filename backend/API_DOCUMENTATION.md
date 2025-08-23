# 🔌 AI Video Editor API Documentation

## Overview

The AI Video Editor API provides endpoints for video processing, transcription, editing, and AI-powered interactions. Built with FastAPI and integrated with Convex for real-time data synchronization.

## 🚀 Getting Started

### Start the Server
```bash
cd backend
source venv/bin/activate
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### API Documentation
- **Interactive Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Base URL**: http://localhost:8000

## 📋 API Endpoints

### 🏥 Health & Testing

#### GET `/`
Root endpoint with API information
```json
{
    "message": "AI Video Editor API",
    "version": "1.0.0",
    "docs": "/docs",
    "status": "running"
}
```

#### GET `/api/status`
API status and configuration
```json
{
    "status": "healthy",
    "demo_mode": true,
    "upload_dir": "./uploads",
    "max_file_size": 500000000
}
```

#### GET `/api/health`
Health check endpoint
```json
{
    "status": "healthy",
    "timestamp": "2024-01-01T00:00:00Z"
}
```

### 🧪 Test Endpoints

#### GET `/api/test/ping`
Test Convex connectivity
```json
{
    "status": "success",
    "message": "Convex is reachable! 🎉",
    "convex_url": "https://affable-deer-857.convex.cloud",
    "response_status": 200,
    "data_preview": "Connected successfully"
}
```

#### GET `/api/test/health`
Comprehensive system health check
```json
{
    "overall_status": "healthy",
    "convex_url": "https://affable-deer-857.convex.cloud",
    "timestamp": "2024-01-01T00:00:00Z",
    "tests": {
        "http_connectivity": {
            "status": "success",
            "message": "Convex endpoint is reachable"
        },
        "api_functionality": {
            "status": "success",
            "message": "API endpoints are functional"
        },
        "convex_client": {
            "status": "success",
            "message": "ConvexClient wrapper is working"
        }
    }
}
```

#### GET `/api/test/convex-client`
Test ConvexClient wrapper functionality
```json
{
    "status": "success",
    "message": "ConvexClient is working! 🚀",
    "convex_url": "https://affable-deer-857.convex.cloud",
    "videos_count": 0,
    "data": []
}
```

#### POST `/api/test/echo?message=<text>`
Echo test with parameters
```json
{
    "status": "success",
    "original_message": "Hello World",
    "echo": "Echo from Convex: Hello World",
    "convex_status": 200,
    "timestamp": "Fri, 23 Aug 2024 06:45:10 GMT"
}
```

### 📤 Upload Endpoints

#### POST `/api/upload`
Upload video files for processing

**Request**: Multipart form data
- `file`: Video file (mp4, avi, mov, etc.)

**Response**:
```json
{
    "message": "Video uploaded successfully",
    "video_id": "k170abc123",
    "filename": "example.mp4",
    "size": 1048576,
    "duration": 120.5,
    "status": "uploaded"
}
```

### 🎤 Transcription Endpoints

#### POST `/api/transcribe/{video_id}`
Generate transcript for uploaded video

**Response**:
```json
{
    "message": "Transcription started",
    "video_id": "k170abc123",
    "transcript_id": "k171def456",
    "status": "processing"
}
```

#### GET `/api/transcribe/{video_id}/status`
Get transcription status

**Response**:
```json
{
    "video_id": "k170abc123",
    "transcript_id": "k171def456",
    "status": "complete",
    "progress": 100,
    "word_count": 1250,
    "language": "en"
}
```

#### GET `/api/transcribe/{video_id}/words`
Get word-level transcript data

**Query Parameters**:
- `start_time` (optional): Start time in seconds
- `end_time` (optional): End time in seconds
- `search` (optional): Search query

**Response**:
```json
{
    "video_id": "k170abc123",
    "words": [
        {
            "word": "Hello",
            "start": 0.5,
            "end": 0.8,
            "confidence": 0.95
        },
        {
            "word": "world",
            "start": 0.9,
            "end": 1.2,
            "confidence": 0.98
        }
    ],
    "total_words": 2,
    "duration": 120.5
}
```

### ✂️ Edit Endpoints

#### POST `/api/edit/{video_id}/cut`
Create cut/trim operations

**Request Body**:
```json
{
    "start_time": 10.5,
    "end_time": 45.2,
    "segments": [
        {"start": 10.5, "end": 30.0},
        {"start": 35.0, "end": 45.2}
    ]
}
```

**Response**:
```json
{
    "message": "Cut operation created",
    "video_id": "k170abc123",
    "edit_id": "k172ghi789",
    "action_type": "cut",
    "status": "pending"
}
```

#### POST `/api/edit/{video_id}/remove-fillers`
Remove filler words and pauses

**Request Body**:
```json
{
    "filler_words": ["um", "uh", "like"],
    "remove_long_pauses": true,
    "pause_threshold": 2.0
}
```

#### POST `/api/edit/{video_id}/add-captions`
Add captions to video

**Request Body**:
```json
{
    "style": {
        "fontFamily": "Arial",
        "fontSize": 24,
        "color": "#FFFFFF",
        "position": "bottom"
    },
    "format": "srt"
}
```

#### GET `/api/edit/{video_id}/status`
Get editing operation status

**Response**:
```json
{
    "video_id": "k170abc123",
    "edit_operations": [
        {
            "edit_id": "k172ghi789",
            "action_type": "cut",
            "status": "complete",
            "progress": 100,
            "result": {
                "outputPath": "/exports/cut_video.mp4",
                "duration": 34.7
            }
        }
    ]
}
```

### 💬 Chat Endpoints

#### POST `/api/chat/{video_id}`
Send natural language commands

**Request Body**:
```json
{
    "message": "Remove all the 'um' and 'uh' sounds from this video",
    "context": "editing"
}
```

**Response**:
```json
{
    "message_id": "k173jkl012",
    "response": "I'll remove the filler words 'um' and 'uh' from your video. Processing now...",
    "command": {
        "type": "filler_removal",
        "parameters": {
            "filler_words": ["um", "uh"],
            "confidence_threshold": 0.8
        },
        "confidence": 0.95
    },
    "status": "processing"
}
```

#### GET `/api/chat/{video_id}/history`
Get chat history for a video

**Response**:
```json
{
    "video_id": "k170abc123",
    "messages": [
        {
            "message_id": "k173jkl012",
            "type": "user",
            "content": "Remove all the 'um' and 'uh' sounds",
            "timestamp": "2024-01-01T10:30:00Z"
        },
        {
            "message_id": "k174mno345",
            "type": "assistant",
            "content": "I'll remove the filler words for you.",
            "timestamp": "2024-01-01T10:30:05Z"
        }
    ]
}
```

## 🔧 Configuration

### Environment Variables
```bash
# API Keys
OPENAI_API_KEY=your_openai_key_here
ANTHROPIC_API_KEY=your_anthropic_key_here

# Convex Configuration
CONVEX_URL=https://affable-deer-857.convex.cloud

# File Storage
UPLOAD_DIR=./uploads
TEMP_DIR=./temp
MAX_FILE_SIZE=500000000

# Server Config
HOST=0.0.0.0
PORT=8000
WORKERS=1

# Demo Config
DEMO_MODE=true
DEMO_VIDEO_PATH=./demo/videos
```

### CORS Configuration
The API allows requests from:
- `http://localhost:3000` (React dev server)
- `http://localhost:5173` (Vite dev server)

## 📊 Response Formats

### Success Response
```json
{
    "status": "success",
    "message": "Operation completed successfully",
    "data": { ... }
}
```

### Error Response
```json
{
    "status": "error",
    "message": "Error description",
    "error_code": "VALIDATION_ERROR",
    "details": { ... }
}
```

### Processing Response
```json
{
    "status": "processing",
    "message": "Operation in progress",
    "progress": 45,
    "estimated_time_remaining": 30
}
```

## 🚨 Error Codes

| Code | Description |
|------|-------------|
| `FILE_TOO_LARGE` | Uploaded file exceeds size limit |
| `INVALID_FILE_TYPE` | Unsupported file format |
| `VIDEO_NOT_FOUND` | Video ID not found |
| `TRANSCRIPTION_FAILED` | Transcription process failed |
| `EDIT_OPERATION_FAILED` | Video editing operation failed |
| `CONVEX_CONNECTION_ERROR` | Database connection issue |
| `AI_SERVICE_UNAVAILABLE` | AI service temporarily unavailable |

## 🔄 WebSocket Support

Real-time updates are available via WebSocket connection:

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/{video_id}');

ws.onmessage = function(event) {
    const update = JSON.parse(event.data);
    console.log('Status update:', update);
};
```

## 📈 Rate Limiting

- **Upload**: 10 requests per minute
- **Transcription**: 5 requests per minute
- **Edit Operations**: 20 requests per minute
- **Chat**: 30 requests per minute

## 🔐 Authentication

Authentication is handled via Convex Auth:
- **Domain**: `ai-video-editor.auth.convex.cloud`
- **Application ID**: `ai-video-editor`

Include auth token in requests:
```bash
curl -H "Authorization: Bearer <token>" http://localhost:8000/api/videos
```

---

✅ **Your API is fully documented and ready for integration!**
