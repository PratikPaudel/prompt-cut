# 🚀 Convex Integration Guide

## Overview

This project uses **Convex** as the backend database and real-time sync engine. Convex provides:
- Real-time database with automatic syncing
- Type-safe queries and mutations
- Built-in authentication
- HTTP actions for external API integration

## 📋 Current Configuration

### Production Deployment
- **Deployment URL**: `https://affable-deer-857.convex.cloud`
- **Dashboard**: [Convex Dashboard](https://dashboard.convex.dev/d/affable-deer-857)
- **HTTP Actions**: ✅ Enabled
- **Authentication**: ✅ Enabled

### Environment Setup
```bash
# Main configuration in .env
CONVEX_URL=https://affable-deer-857.convex.cloud

# Deployment environment variable
CONVEX_DEPLOYMENT=prod:affable-deer-857
```

## 🏗️ Database Schema

The Convex schema includes the following tables:

### Core Tables
- **`videos`** - Video metadata and processing status
- **`transcripts`** - Video transcriptions with word-level timestamps
- **`editActions`** - Video editing operations and their parameters
- **`chatMessages`** - Chat history and AI interactions
- **`timestampMappings`** - Timeline mapping for edited videos
- **`exportJobs`** - Video export job tracking

### Test Table
- **`test_entries`** - Testing connectivity and functionality

## 🔧 Functions Available

### Test Functions (`/convex/test.ts`)
- **`test:ping`** - Basic connectivity test
- **`test:echo`** - Echo function with parameters
- **`test:createTestEntry`** - Create test database entries
- **`test:getTestEntries`** - Retrieve all test entries

### Video Functions (`/convex/videos.ts`)
- **`videos:create`** - Create new video records
- **`videos:get`** - Get video by ID
- **`videos:list`** - List all videos
- **`videos:updateStatus`** - Update video processing status
- **`videos:updateMetadata`** - Update video metadata
- **`videos:deleteVideo`** - Delete video records

### Transcript Functions (`/convex/transcripts.ts`)
- **`transcripts:create`** - Create transcript records
- **`transcripts:getByVideo`** - Get transcript for a video
- **`transcripts:updateStatus`** - Update transcript status
- **`transcripts:searchWords`** - Search within transcripts
- **`transcripts:getWordsInRange`** - Get words in time range

### Edit Action Functions (`/convex/editActions.ts`)
- **`editActions:create`** - Create edit operations
- **`editActions:getByVideo`** - Get edits for a video
- **`editActions:updateStatus`** - Update edit status
- **`editActions:getPending`** - Get pending operations
- **`editActions:deleteAction`** - Delete edit operations

## 🔌 Python Integration

### ConvexClient (`/app/services/convex_client.py`)

The `ConvexClient` class provides a Python interface to your Convex functions:

```python
from app.services.convex_client import ConvexClient

# Initialize client
client = ConvexClient()

# Test connectivity
ping_result = await client.ping()
echo_result = await client.echo("Hello World!")

# Video operations
videos = await client.list_videos()
video_id = await client.create_video({
    "filename": "example.mp4",
    "originalPath": "/path/to/video",
    "duration": 120.5,
    "status": "uploading",
    "createdAt": time.time(),
    "updatedAt": time.time()
})

# Transcript operations
transcript_id = await client.create_transcript({
    "videoId": video_id,
    "words": [],
    "status": "pending",
    "createdAt": time.time(),
    "updatedAt": time.time()
})

# Always close when done
await client.close()
```

### FastAPI Test Endpoints (`/app/routers/test.py`)

Test endpoints are available for verifying connectivity:

- **GET** `/api/test/ping` - Basic connectivity test
- **GET** `/api/test/health` - Comprehensive health check
- **GET** `/api/test/convex-client` - Test ConvexClient wrapper
- **POST** `/api/test/echo?message=<text>` - Echo test with parameters

## 🧪 Testing Your Setup

### 1. Manual Testing
```bash
# Test ping endpoint
curl -X GET "http://localhost:8000/api/test/ping"

# Test echo endpoint
curl -X POST "http://localhost:8000/api/test/echo?message=Hello%20World"

# Test health check
curl -X GET "http://localhost:8000/api/test/health"
```

### 2. Python Test Script
```bash
# Run the comprehensive test suite
python test_convex.py
```

### 3. Direct Convex Testing
```bash
# Test functions directly via CLI
npx convex run test:ping
npx convex run test:echo '{"message": "Hello from CLI!"}'
```

## 🚀 Deployment Commands

### Deploy Functions
```bash
# Deploy to production
export CONVEX_DEPLOYMENT=prod:affable-deer-857
npx convex deploy

# Deploy with HTTP actions (already enabled)
npx convex deploy
```

### Development Mode
```bash
# Start development server (creates dev deployment)
npx convex dev
```

## 📊 Monitoring & Debugging

### Convex Dashboard
Visit your [Convex Dashboard](https://dashboard.convex.dev/d/affable-deer-857) to:
- View real-time function calls
- Monitor database operations
- Check logs and errors
- Manage authentication
- View performance metrics

### Logs
```bash
# View real-time logs
npx convex logs

# View logs for specific functions
npx convex logs --filter="test:ping"
```

### Data Inspection
```bash
# List all tables
npx convex data

# View specific table data
npx convex data videos
npx convex data test_entries
```

## 🔐 Authentication

Authentication is enabled in your Convex deployment. To configure:

1. **Domain**: `ai-video-editor.auth.convex.cloud`
2. **Application ID**: `ai-video-editor`
3. **Configuration**: See `/convex/convex.json`

## 📝 Configuration Files

### `/convex/convex.json`
```json
{
    "project": {
        "name": "ai-video-editor"
    },
    "team": {
        "name": "ai-video-editor-team"
    },
    "prodUrl": "https://steady-crocodile-987.convex.site",
    "functions": {
        "codegen": {
            "enabled": true
        }
    },
    "http": {
        "enabled": true
    },
    "auth": {
        "enabled": true,
        "domain": "ai-video-editor.auth.convex.cloud",
        "applicationID": "ai-video-editor"
    }
}
```

### `/app/config.py`
```python
class Settings(BaseSettings):
    convex_url: str = "https://affable-deer-857.convex.cloud"
    # ... other settings
```

## 🎯 Next Steps

1. **Start FastAPI Server**: `python -m uvicorn app.main:app --host 0.0.0.0 --port 8000`
2. **Test Endpoints**: Visit `http://localhost:8000/docs` for API documentation
3. **Monitor Functions**: Check the Convex dashboard for real-time activity
4. **Add More Functions**: Extend functionality by adding new Convex functions

## 🆘 Troubleshooting

### Common Issues

1. **404 Errors**: Ensure HTTP actions are enabled and functions are deployed
2. **Authentication Errors**: Check that auth is properly configured
3. **Connection Timeouts**: Verify the Convex URL is correct
4. **Function Not Found**: Ensure functions are deployed with `npx convex deploy`

### Getting Help

- **Convex Documentation**: https://docs.convex.dev/
- **Convex Community**: https://convex.dev/community
- **Support**: support@convex.dev

---

✅ **Your Convex integration is fully operational and ready for production use!**
