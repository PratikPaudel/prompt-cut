# AI Video Editor - Project Documentation

## Overview

The AI Video Editor is a sophisticated video editing platform that combines natural language processing with automated video editing capabilities. Users can upload videos, transcribe them, and perform various editing operations using natural language commands.

## Architecture

### Tech Stack
- **Backend**: FastAPI (Python)
- **Database**: Convex (Real-time database)
- **Video Processing**: FFmpeg
- **AI/ML**: OpenAI GPT-3.5-turbo, Whisper
- **File Storage**: Local filesystem
- **API Documentation**: OpenAPI/Swagger

### System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   FastAPI       │    │   Convex DB     │
│   (Future)      │◄──►│   Backend       │◄──►│   (Real-time)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │   FFmpeg        │
                       │   Processing    │
                       └─────────────────┘
```

## Database Schema

### Tables

#### 1. `videos` Table
Stores video metadata and processing status.

```typescript
{
  _id: Id<"videos">,
  filename: string,           // Original filename
  originalPath: string,       // File system path
  duration: number,           // Video duration in seconds
  thumbnail?: string,         // Thumbnail path
  status: "uploading" | "processing" | "ready" | "error",
  metadata?: {
    resolution: string,       // e.g., "1920x1080"
    framerate: number,        // e.g., 30
    bitrate: number,          // e.g., 5000000
    codec: string            // e.g., "h264"
  },
  createdAt: number,         // Unix timestamp
  updatedAt: number          // Unix timestamp
}
```

#### 2. `transcripts` Table
Stores video transcriptions with word-level timing.

```typescript
{
  _id: Id<"transcripts">,
  videoId: Id<"videos">,     // Reference to video
  words: Array<{
    word: string,            // Individual word
    start: number,           // Start time in seconds
    end: number,             // End time in seconds
    confidence: number       // Transcription confidence (0-1)
  }>,
  status: "pending" | "processing" | "complete" | "error",
  language?: string,         // e.g., "en"
  createdAt: number,
  updatedAt: number
}
```

#### 3. `editActions` Table
Tracks video editing operations and their status.

```typescript
{
  _id: Id<"editActions">,
  videoId: Id<"videos">,     // Reference to video
  actionType: "cut" | "trim" | "filler_removal" | "caption_add" | "caption_style" | "export",
  parameters: {
    startTime?: number,      // For trim/cut operations
    endTime?: number,        // For trim/cut operations
    segments?: Array<{       // For cut operations
      start: number,
      end: number
    }>,
    style?: {               // For caption operations
      fontFamily?: string,
      fontSize?: number,
      color?: string,
      position?: string
    },
    exportFormat?: string,  // For export operations
    targetDuration?: number // For export operations
  },
  status: "pending" | "processing" | "complete" | "error",
  result?: {
    outputPath?: string,    // Path to processed video
    duration?: number,      // Duration of processed video
    message?: string        // Status message
  },
  createdAt: number,
  completedAt?: number
}
```

#### 4. `chatMessages` Table
Stores conversation history and command parsing results.

```typescript
{
  _id: Id<"chatMessages">,
  videoId?: Id<"videos">,   // Optional video reference
  type: "user" | "assistant" | "system" | "error",
  content: string,          // Message content
  command?: {              // Parsed command (for assistant messages)
    type: string,
    parameters: any,
    confidence: number
  },
  result?: {               // Command execution result
    success: boolean,
    message: string,
    data?: any
  },
  createdAt: number
}
```

#### 5. `timestampMappings` Table
Tracks how video edits affect timestamp mappings.

```typescript
{
  _id: Id<"timestampMappings">,
  videoId: Id<"videos">,
  originalDuration: number,
  currentDuration: number,
  edits: Array<{
    actionType: string,
    startTime: number,
    endTime: number,
    offsetChange: number,   // How much time was added/removed
    appliedAt: number
  }>,
  createdAt: number,
  updatedAt: number
}
```

#### 6. `exportJobs` Table
Manages video export operations.

```typescript
{
  _id: Id<"exportJobs">,
  videoId: Id<"videos">,
  format: string,           // e.g., "tiktok", "youtube"
  settings: {
    resolution: string,
    aspectRatio: string,
    maxDuration?: number,
    quality: string,
    captions: boolean
  },
  status: "pending" | "processing" | "complete" | "error",
  progress: number,         // 0-100
  outputPath?: string,
  error?: string,
  createdAt: number,
  completedAt?: number
}
```

### Indexes
- `videos`: No custom indexes (uses system indexes)
- `transcripts`: `by_video` on `videoId`
- `editActions`: `by_video` on `videoId`, `by_status` on `status`
- `chatMessages`: `by_video` on `videoId`
- `timestampMappings`: `by_video` on `videoId`
- `exportJobs`: `by_video` on `videoId`

## API Endpoints

### Health & Testing
- `GET /api/health` - Health check
- `GET /api/test/ping` - Test Convex connectivity
- `POST /api/test/echo` - Echo test message

### Video Management
- `POST /api/upload` - Upload video file
- `GET /api/videos` - List all videos
- `GET /api/videos/{video_id}` - Get video details
- `DELETE /api/videos/{video_id}` - Delete video

### Transcription
- `POST /api/transcribe/{video_id}` - Start transcription
- `GET /api/transcript/{video_id}` - Get transcript
- `GET /api/search/{video_id}` - Search transcript
- `GET /api/words/{video_id}` - Get words in time range

### Video Editing
- `POST /api/trim/{video_id}` - Trim video
- `POST /api/cut/{video_id}` - Cut video segments
- `POST /api/captions/{video_id}` - Add captions
- `POST /api/export/{video_id}` - Export video
- `GET /api/edits/{video_id}` - Get edit actions
- `GET /api/edits/status/{edit_id}` - Get edit status

### Chat & NLP
- `POST /api/chat` - Process natural language command
- `POST /api/chat/execute/{video_id}` - Execute command on video
- `GET /api/chat/history/{video_id}` - Get chat history
- `POST /api/chat/suggestions/{video_id}` - Get contextual suggestions

## Core Services

### 1. VideoProcessor
Handles all video processing operations using FFmpeg.

**Key Methods:**
- `get_video_info()` - Extract video metadata
- `extract_audio()` - Extract audio for transcription
- `generate_thumbnail()` - Create video thumbnail
- `trim_video()` - Trim video to time range
- `apply_cuts()` - Apply multiple cuts
- `add_captions()` - Add captions with styling
- `export_video()` - Export with platform-specific presets
- `create_tiktok_version()` - Create TikTok-optimized version

### 2. NLPParser
Parses natural language commands into structured actions.

**Supported Commands:**
- **SEARCH**: Find content in transcript
- **EDIT_CUT**: Remove video segments
- **EDIT_TRIM**: Trim video to time range
- **EDIT_FILLER**: Remove filler words
- **STYLE_CAPTIONS**: Add/modify captions
- **EXPORT**: Export in different formats

**Pattern Matching:**
- Regex patterns for common commands
- OpenAI fallback for complex commands
- Confidence scoring for command parsing

### 3. ConvexClient
Manages all database operations through Convex HTTP API.

**Operations:**
- Video CRUD operations
- Transcript management
- Edit action tracking
- Chat message storage
- Search functionality

### 4. TranscriptionService
Handles audio transcription using Whisper.

**Features:**
- Word-level timing
- Confidence scoring
- Language detection
- SRT file generation

## Workflow

### 1. Video Upload Flow
```
1. User uploads video file
2. File saved to uploads directory
3. Video metadata extracted using FFmpeg
4. Video record created in Convex
5. Background processing starts:
   - Generate thumbnail
   - Extract audio
   - Start transcription
6. Status updated to "ready"
```

### 2. Natural Language Command Flow
```
1. User sends natural language command
2. NLPParser analyzes command:
   - Pattern matching for common commands
   - OpenAI for complex commands
3. Command parsed into structured format
4. Command executed based on type:
   - Search transcript
   - Apply video edits
   - Export video
5. Results stored in chat history
6. Response returned to user
```

### 3. Video Editing Flow
```
1. Edit action created in database
2. Background task started
3. VideoProcessor applies edits:
   - Trim/cut operations
   - Caption addition
   - Export formatting
4. Status updated throughout process
5. Final video saved to uploads
6. Edit action marked complete
```

## Configuration

### Environment Variables
```bash
# API Keys
OPENAI_API_KEY=your_openai_key
ANTHROPIC_API_KEY=your_anthropic_key

# Convex
CONVEX_URL=https://your-deployment.convex.cloud

# File Storage
UPLOAD_DIR=./uploads
TEMP_DIR=./temp
MAX_FILE_SIZE=524288000  # 500MB

# Server
HOST=0.0.0.0
PORT=8000
WORKERS=1

# CORS
ALLOWED_ORIGINS=["http://localhost:3000"]

# Demo Mode
DEMO_MODE=true
DEMO_VIDEO_PATH=./demo/videos
```

## File Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── config.py              # Configuration settings
│   ├── main.py                # FastAPI application
│   ├── routers/               # API route handlers
│   │   ├── chat.py           # Chat & NLP endpoints
│   │   ├── edit.py           # Video editing endpoints
│   │   ├── health.py         # Health check endpoints
│   │   ├── test.py           # Testing endpoints
│   │   ├── transcribe.py     # Transcription endpoints
│   │   └── upload.py         # Upload endpoints
│   └── services/             # Business logic services
│       ├── convex_client.py  # Database client
│       ├── nlp_parser.py     # Natural language processing
│       ├── timestamp_mapper.py # Timestamp tracking
│       ├── transcription.py  # Transcription service
│       └── video_processor.py # Video processing
├── convex/                   # Convex database functions
│   ├── editActions.ts       # Edit action operations
│   ├── schema.ts            # Database schema
│   ├── test.ts              # Test functions
│   ├── transcripts.ts       # Transcript operations
│   └── videos.ts            # Video operations
├── uploads/                 # Uploaded videos
├── temp/                    # Temporary files
├── demo/                    # Demo videos
└── requirements.txt         # Python dependencies
```

## Features

### Video Processing
- **Format Support**: MP4, MOV, AVI, MKV
- **Metadata Extraction**: Resolution, framerate, bitrate, codec
- **Thumbnail Generation**: Automatic thumbnail creation
- **Audio Extraction**: For transcription purposes

### Transcription
- **Word-level Timing**: Precise start/end times for each word
- **Confidence Scoring**: Quality assessment of transcription
- **Language Detection**: Automatic language identification
- **Search Capability**: Find specific words or phrases

### Video Editing
- **Trim**: Cut video to specific time range
- **Cut**: Remove multiple segments
- **Filler Removal**: Remove filler words and pauses
- **Caption Addition**: Add styled captions
- **Export Formats**: TikTok, YouTube, LinkedIn presets

### Natural Language Processing
- **Command Parsing**: Convert natural language to actions
- **Pattern Matching**: Fast regex-based command detection
- **AI Fallback**: OpenAI for complex commands
- **Context Awareness**: Video-specific suggestions

### Real-time Database
- **Live Updates**: Real-time status updates
- **Relationship Management**: Proper foreign key relationships
- **Indexing**: Optimized queries with custom indexes
- **Scalability**: Built for high concurrency

## Future Enhancements

### Planned Features
1. **Frontend Interface**: React/Vue.js web application
2. **Real-time Collaboration**: Multiple users editing same video
3. **Advanced AI**: More sophisticated command understanding
4. **Cloud Storage**: AWS S3 or similar for file storage
5. **Video Analytics**: View counts, engagement metrics
6. **Template System**: Pre-built editing templates
7. **Batch Processing**: Process multiple videos
8. **API Rate Limiting**: Prevent abuse
9. **Authentication**: User management system
10. **Webhook Support**: External integrations

### Technical Improvements
1. **Microservices**: Split into smaller services
2. **Message Queue**: Redis/RabbitMQ for job processing
3. **Caching**: Redis for frequently accessed data
4. **CDN**: Content delivery network for videos
5. **Monitoring**: Prometheus/Grafana metrics
6. **Logging**: Structured logging with ELK stack
7. **Testing**: Comprehensive test suite
8. **CI/CD**: Automated deployment pipeline
9. **Docker**: Containerized deployment
10. **Kubernetes**: Orchestration for scaling

## Getting Started

### Prerequisites
- Python 3.8+
- FFmpeg installed
- Convex account and deployment
- OpenAI API key

### Installation
```bash
# Clone repository
git clone <repository-url>
cd prompt-cut/backend

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your API keys

# Start the server
python -m app.main
```

### API Documentation
Once running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Conclusion

The AI Video Editor represents a modern approach to video editing, combining the power of AI with intuitive natural language interfaces. The architecture is designed for scalability, maintainability, and real-time collaboration, making it suitable for both individual creators and enterprise use cases.
