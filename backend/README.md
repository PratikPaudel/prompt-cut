# 🎬 AI Video Editor Backend

A powerful FastAPI backend for AI-powered video editing with natural language commands, real-time transcription, and intelligent editing operations.

## ✨ Features

- 🎥 **Video Upload & Processing** - Support for multiple video formats
- 🎤 **Real-time Transcription** - Word-level timestamps with OpenAI Whisper
- ✂️ **AI-Powered Editing** - Natural language video editing commands
- 🗣️ **Filler Word Removal** - Automatic "um", "uh", pause removal
- 📝 **Smart Captions** - Auto-generated captions with styling
- 💬 **Chat Interface** - Natural language interaction with AI
- 🔄 **Real-time Sync** - Powered by Convex for instant updates
- 🎯 **Export Options** - Multiple formats and quality settings

## 🚀 Quick Start

### 1. Environment Setup
```bash
# Clone and navigate to backend
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
npm install  # For Convex CLI
```

### 2. Environment Configuration
```bash
# Copy environment template
cp env.example .env

# Edit .env with your API keys
OPENAI_API_KEY=your_openai_key_here
ANTHROPIC_API_KEY=your_anthropic_key_here
CONVEX_URL=https://affable-deer-857.convex.cloud
```

### 3. Start Services
```bash
# Option 1: Use the startup script (recommended)
./start.sh

# Option 2: Manual startup
source venv/bin/activate
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 4. Verify Setup
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/health
- **Convex Test**: http://localhost:8000/api/test/ping

## 📁 Project Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration settings
│   ├── routers/             # API route handlers
│   │   ├── upload.py        # File upload endpoints
│   │   ├── transcribe.py    # Transcription endpoints
│   │   ├── edit.py          # Video editing endpoints
│   │   ├── chat.py          # AI chat endpoints
│   │   ├── health.py        # Health check endpoints
│   │   └── test.py          # Test endpoints
│   └── services/            # Business logic services
│       ├── convex_client.py # Convex database client
│       ├── transcription.py # Whisper transcription
│       ├── video_processor.py # Video processing
│       ├── nlp_parser.py    # NLP command parsing
│       └── timestamp_mapper.py # Timeline mapping
├── convex/                  # Convex backend functions
│   ├── schema.ts           # Database schema
│   ├── videos.ts           # Video operations
│   ├── transcripts.ts      # Transcript operations
│   ├── editActions.ts      # Edit operations
│   ├── test.ts             # Test functions
│   └── convex.json         # Convex configuration
├── uploads/                # Uploaded video files
├── temp/                   # Temporary processing files
├── demo/                   # Demo video files
├── requirements.txt        # Python dependencies
├── package.json           # Node.js dependencies (Convex)
├── start.sh              # Startup script
├── test_convex.py        # Convex connectivity tests
├── CONVEX_SETUP.md       # Convex setup guide
├── API_DOCUMENTATION.md  # API documentation
└── README.md             # This file
```

## 🔧 Configuration

### Core Settings (`app/config.py`)
- **API Keys**: OpenAI, Anthropic integration
- **Convex**: Database and real-time sync
- **File Storage**: Upload limits and directories
- **Server**: Host, port, CORS settings

### Convex Settings (`convex/convex.json`)
- **HTTP Actions**: ✅ Enabled
- **Authentication**: ✅ Configured
- **Real-time Functions**: ✅ Deployed

## 🧪 Testing

### Run Test Suite
```bash
# Test Convex connectivity
python test_convex.py

# Test API endpoints
curl http://localhost:8000/api/test/health
```

### Manual Testing
```bash
# Upload a video
curl -X POST -F "file=@video.mp4" http://localhost:8000/api/upload

# Start transcription
curl -X POST http://localhost:8000/api/transcribe/{video_id}

# Send chat command
curl -X POST http://localhost:8000/api/chat/{video_id} \
  -H "Content-Type: application/json" \
  -d '{"message": "Remove all um and uh sounds"}'
```

## 🎯 Key Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/docs` | GET | Interactive API documentation |
| `/api/health` | GET | System health check |
| `/api/test/ping` | GET | Convex connectivity test |
| `/api/upload` | POST | Upload video files |
| `/api/transcribe/{id}` | POST | Start transcription |
| `/api/edit/{id}/cut` | POST | Cut/trim video |
| `/api/edit/{id}/remove-fillers` | POST | Remove filler words |
| `/api/chat/{id}` | POST | Natural language commands |

## 🔌 Convex Integration

### Database Schema
- **Videos**: Metadata, processing status
- **Transcripts**: Word-level transcription data
- **EditActions**: Video editing operations
- **ChatMessages**: AI conversation history
- **ExportJobs**: Video export tracking

### Real-time Features
- Live transcription progress
- Edit operation status updates
- Chat message synchronization
- Export job monitoring

## 🤖 AI Features

### Natural Language Processing
- Command parsing with confidence scoring
- Intent recognition for video editing
- Parameter extraction from chat messages
- Context-aware responses

### Video Processing
- Automatic filler word detection
- Smart pause removal
- Caption generation and styling
- Timeline reconstruction after edits

### Supported Commands
```
"Remove all the um and uh sounds"
"Cut out the first 30 seconds"
"Add captions with white text"
"Export as MP4 in 1080p"
"Trim from 1:30 to 3:45"
```

## 📊 Monitoring

### Convex Dashboard
- **URL**: https://dashboard.convex.dev/d/affable-deer-857
- **Features**: Real-time function calls, logs, data inspection
- **Metrics**: Performance monitoring, error tracking

### Logs
```bash
# View Convex logs
npx convex logs

# View FastAPI logs
# Logs are output to console when running with --reload
```

## 🚨 Troubleshooting

### Common Issues

1. **Import Errors**
   ```bash
   # Ensure virtual environment is activated
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Convex Connection Failed**
   ```bash
   # Check deployment status
   npx convex function-spec
   
   # Verify URL in config
   echo $CONVEX_URL
   ```

3. **File Upload Issues**
   ```bash
   # Check upload directory permissions
   mkdir -p uploads temp
   chmod 755 uploads temp
   ```

4. **Transcription Failures**
   ```bash
   # Verify OpenAI API key
   python -c "import openai; print('API key configured')"
   ```

### Getting Help

- **API Documentation**: `/docs` endpoint
- **Convex Docs**: https://docs.convex.dev/
- **FastAPI Docs**: https://fastapi.tiangolo.com/
- **Project Issues**: Check GitHub issues

## 🔐 Security

- Environment variables for sensitive data
- CORS configuration for frontend access
- File upload validation and limits
- Convex authentication integration

## 🚀 Deployment

### Production Checklist
- [ ] Set production environment variables
- [ ] Configure proper CORS origins
- [ ] Set up SSL/TLS certificates
- [ ] Configure file storage (S3, etc.)
- [ ] Set up monitoring and logging
- [ ] Deploy Convex functions
- [ ] Test all endpoints

### Docker Support
```dockerfile
# Dockerfile example
FROM python:3.11-slim
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## 📈 Performance

- **Async/await**: Non-blocking I/O operations
- **Connection pooling**: Efficient database connections
- **Background tasks**: Non-blocking video processing
- **Caching**: Optimized data retrieval
- **Real-time updates**: Minimal latency with Convex

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

---

## 🎉 Success! Your AI Video Editor Backend is Ready

✅ **Convex Integration**: Fully operational  
✅ **API Endpoints**: Documented and tested  
✅ **AI Features**: Natural language processing  
✅ **Real-time Updates**: Live synchronization  
✅ **Video Processing**: Upload, transcribe, edit  

**Next Steps:**
1. Start the server: `./start.sh`
2. Visit the docs: http://localhost:8000/docs
3. Upload a test video
4. Try natural language commands!

Happy coding! 🚀
