# AI Video Editor - Complete Implementation Guide

## Project Structure Overview

```
ai-video-editor/
├── frontend/                 # React + Tailwind UI
├── backend/                  # FastAPI Python server
├── shared/                   # Shared types/utilities
├── docs/                     # Documentation
└── docker-compose.yml        # Local development
```

---

# PHASE 1: Backend Foundation

## 1.1 Backend Setup & Core Infrastructure

### Cursor Prompt for Backend Setup:

```
Create a FastAPI backend for an AI-powered video editing application with the following structure:

PROJECT REQUIREMENTS:
- FastAPI with async support
- File upload handling for MP4 videos
- Audio extraction using ffmpeg-python
- Whisper integration for transcription
- SQLite database for storing video metadata and transcripts
- CORS enabled for React frontend
- Environment variables for API keys
- Proper error handling and logging

FOLDER STRUCTURE:
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI app entry
│   ├── config.py              # Environment config
│   ├── database.py            # Database setup
│   ├── models/
│   │   ├── __init__.py
│   │   ├── video.py           # Video data models
│   │   └── transcript.py      # Transcript models
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── upload.py          # Video upload endpoints
│   │   ├── transcribe.py      # Transcription endpoints
│   │   ├── edit.py            # Video editing endpoints
│   │   └── chat.py            # NLP command processing
│   ├── services/
│   │   ├── __init__.py
│   │   ├── video_processor.py  # Video/audio processing
│   │   ├── transcription.py   # Whisper integration
│   │   ├── nlp_parser.py      # Command parsing with OpenAI
│   │   ├── editor.py          # Video editing logic
│   │   └── timestamp_mapper.py # Critical timestamp mapping
│   └── utils/
│       ├── __init__.py
│       └── file_handler.py
├── requirements.txt
├── .env.example
└── README.md

SPECIFIC REQUIREMENTS:

1. Database Models:
   - Video: id, filename, original_path, duration, created_at
   - Transcript: id, video_id, word, start_time, end_time, confidence
   - EditAction: id, video_id, action_type, parameters, timestamp_offset

2. Key Dependencies:
   - fastapi
   - uvicorn
   - sqlalchemy
   - ffmpeg-python
   - openai-whisper
   - openai
   - python-multipart
   - python-dotenv
   - asyncio
   - aiofiles

3. Core Endpoints:
   POST /api/upload - Upload video file
   POST /api/transcribe/{video_id} - Generate transcript
   GET /api/transcript/{video_id} - Get transcript with timestamps
   POST /api/search - Search transcript semantically
   POST /api/chat - Process NLP commands
   POST /api/edit/trim - Trim video segments
   POST /api/edit/captions - Add captions
   POST /api/edit/export - Export edited video

4. Environment Variables:
   - OPENAI_API_KEY
   - DATABASE_URL
   - UPLOAD_DIR
   - MAX_FILE_SIZE

5. Error Handling:
   - File size validation
   - Video format validation
   - Transcription failures
   - FFmpeg errors
   - API rate limits

Please create all the files with proper async/await patterns, comprehensive error handling, and detailed docstrings. Include example usage in comments.
```

## 1.2 Timestamp Mapping System (Critical Component)

### Cursor Prompt for Timestamp Mapper:

```
Create a sophisticated timestamp mapping system for video editing that handles timeline shifts without re-transcribing. This is the core innovation of our video editor.

REQUIREMENTS:

Create `services/timestamp_mapper.py` with the following capabilities:

1. **TimestampMapper Class:**
   - Track all edits (cuts, trims, insertions) chronologically
   - Map original transcript timestamps to current video timeline
   - Handle multiple overlapping edits efficiently
   - Provide reverse mapping (current time → original time)

2. **Core Methods:**
   ```python
   class TimestampMapper:
       def __init__(self, original_duration: float)
       def add_cut(self, start_time: float, end_time: float)
       def add_trim(self, start_time: float, end_time: float)
       def map_original_to_current(self, original_time: float) -> float
       def map_current_to_original(self, current_time: float) -> float
       def get_current_duration(self) -> float
       def get_all_edits(self) -> List[EditAction]
       def export_edit_list(self) -> str  # For FFmpeg
   ```

3. **Data Structures:**
   ```python
   @dataclass
   class EditAction:
       action_type: str  # "cut", "trim"
       start_time: float
       end_time: float
       offset_change: float
       applied_at: datetime
   ```

4. **Advanced Features:**
   - Handle edge cases (cuts at 0s, overlapping edits)
   - Optimize for frequent timestamp lookups
   - Generate FFmpeg filter chains automatically
   - Validate edit operations before applying
   - Export edit history for undo functionality

5. **Usage Example:**
   ```python
   mapper = TimestampMapper(original_duration=120.0)
   mapper.add_cut(30.0, 40.0)  # Remove 10 seconds
   
   # Original transcript says "fundraising" at 90s
   current_time = mapper.map_original_to_current(90.0)
   # Returns 80.0 (90 - 10 seconds cut)
   
   # Generate FFmpeg command
   ffmpeg_filters = mapper.export_edit_list()
   ```

6. **Performance Requirements:**
   - O(log n) timestamp mapping lookups
   - Memory efficient for long videos
   - Thread-safe for concurrent edits

Include comprehensive unit tests and edge case handling. This is the most critical component - it must be bulletproof.
```

## 1.3 NLP Command Parser

### Cursor Prompt for NLP Parser:

```
Create an intelligent NLP command parser that routes natural language commands to specific video editing actions.

Create `services/nlp_parser.py` with the following:

1. **Command Classification System:**
   ```python
   class CommandType(Enum):
       SEARCH = "search"
       EDIT_CUT = "edit_cut"
       EDIT_TRIM = "edit_trim"
       EDIT_FILLER = "edit_filler"
       STYLE_CAPTIONS = "style_captions"
       EXPORT = "export"
       UNKNOWN = "unknown"

   @dataclass
   class ParsedCommand:
       command_type: CommandType
       parameters: Dict[str, Any]
       confidence: float
       raw_query: str
   ```

2. **NLPParser Class:**
   ```python
   class NLPParser:
       def __init__(self, openai_client)
       async def parse_command(self, user_input: str, video_context: dict) -> ParsedCommand
       def _classify_intent(self, user_input: str) -> CommandType
       def _extract_parameters(self, user_input: str, command_type: CommandType) -> dict
       def _calculate_confidence(self, classification: dict) -> float
   ```

3. **Command Examples to Handle:**
   ```python
   EXAMPLES = {
       # Search Commands
       "Find where he talks about fundraising": {
           "type": "SEARCH",
           "params": {"query": "fundraising", "search_type": "semantic"}
       },
       "Jump to 2 minutes 30 seconds": {
           "type": "SEARCH", 
           "params": {"timestamp": 150.0, "search_type": "timestamp"}
       },
       
       # Edit Commands
       "Cut from 1:30 to 2:00": {
           "type": "EDIT_CUT",
           "params": {"start": 90.0, "end": 120.0}
       },
       "Remove all ums and ahs": {
           "type": "EDIT_FILLER",
           "params": {"filler_words": ["um", "uh", "ah", "like"]}
       },
       
       # Style Commands
       "Add yellow captions, size 24": {
           "type": "STYLE_CAPTIONS",
           "params": {"color": "yellow", "size": 24, "enabled": True}
       },
       
       # Export Commands
       "Export as TikTok video": {
           "type": "EXPORT",
           "params": {"format": "tiktok", "aspect_ratio": "9:16", "max_duration": 60}
       }
   }
   ```

4. **OpenAI Integration:**
   - Use function calling for structured output
   - Include video context (duration, transcript summary)
   - Handle ambiguous commands with clarification requests
   - Implement confidence scoring

5. **Fallback Mechanisms:**
   - Pattern matching for common commands
   - Fuzzy string matching for search queries
   - Default actions for low-confidence parses

6. **System Prompt Template:**
   ```python
   SYSTEM_PROMPT = """
   You are a video editing assistant that parses natural language commands.
   
   Video Context: {video_info}
   
   Available Actions:
   - SEARCH: Find content in transcript
   - EDIT_CUT: Remove video segments
   - EDIT_FILLER: Remove filler words
   - STYLE_CAPTIONS: Add/modify captions
   - EXPORT: Export in different formats
   
   Parse the user command and return structured JSON with high confidence.
   """
   ```

Include error handling, logging, and comprehensive test cases for various command types.
```

---

# PHASE 2: Video Processing Pipeline

## 2.1 Video Processor Service

### Cursor Prompt for Video Processing:

```
Create a comprehensive video processing service that handles upload, audio extraction, and video manipulation.

Create `services/video_processor.py` with the following capabilities:

1. **VideoProcessor Class:**
   ```python
   class VideoProcessor:
       def __init__(self, upload_dir: str, temp_dir: str)
       async def process_upload(self, file: UploadFile) -> dict
       async def extract_audio(self, video_path: str) -> str
       async def get_video_info(self, video_path: str) -> dict
       async def trim_video(self, video_path: str, cuts: List[tuple], output_path: str)
       async def add_captions(self, video_path: str, srt_path: str, style: dict, output_path: str)
       async def resize_video(self, video_path: str, width: int, height: int, output_path: str)
       async def export_video(self, video_path: str, format_preset: str, output_path: str)
   ```

2. **Upload Processing:**
   - Validate video format (MP4, MOV, AVI)
   - Check file size limits
   - Generate unique filenames
   - Extract metadata (duration, resolution, framerate)
   - Create thumbnail

3. **Audio Extraction:**
   - Extract WAV audio for Whisper
   - Handle different audio codecs
   - Normalize audio levels
   - Error handling for corrupted files

4. **Video Editing Functions:**
   ```python
   async def apply_cuts(self, video_path: str, timestamp_mapper: TimestampMapper, output_path: str):
       """Apply all cuts from timestamp mapper using FFmpeg filter_complex"""
       
   async def generate_caption_file(self, transcript: List[dict], style: dict) -> str:
       """Generate SRT file with styling"""
       
   async def create_tiktok_version(self, video_path: str, max_duration: int) -> str:
       """Auto-crop to 9:16, trim to max duration"""
   ```

5. **FFmpeg Integration:**
   - Use ffmpeg-python for complex operations
   - Generate optimized filter chains
   - Handle concurrent processing
   - Progress tracking for long operations

6. **Format Presets:**
   ```python
   EXPORT_PRESETS = {
       "tiktok": {
           "aspect_ratio": "9:16",
           "resolution": "1080x1920",
           "max_duration": 60,
           "codec": "h264"
       },
       "youtube": {
           "aspect_ratio": "16:9", 
           "resolution": "1920x1080",
           "codec": "h264",
           "quality": "high"
       },
       "linkedin": {
           "aspect_ratio": "1:1",
           "resolution": "1080x1080", 
           "max_duration": 600,
           "codec": "h264"
       }
   }
   ```

7. **Error Handling:**
   - FFmpeg process failures
   - Disk space issues
   - Corrupted video files
   - Memory limitations

8. **Async Processing:**
   - Use asyncio.subprocess for FFmpeg
   - Progress callbacks
   - Cancellation support
   - Resource cleanup

Include detailed logging, progress tracking, and comprehensive error handling.
```

## 2.2 Transcription Service

### Cursor Prompt for Transcription:

```
Create a robust transcription service using Whisper with word-level timestamps and confidence scores.

Create `services/transcription.py` with the following:

1. **TranscriptionService Class:**
   ```python
   class TranscriptionService:
       def __init__(self, model_size: str = "small")
       async def transcribe_audio(self, audio_path: str, video_id: int) -> dict
       async def get_transcript(self, video_id: int) -> List[dict]
       async def search_transcript(self, video_id: int, query: str, search_type: str) -> List[dict]
       def _detect_filler_words(self, transcript: List[dict]) -> List[dict]
       def _calculate_speaking_rate(self, transcript: List[dict]) -> float
   ```

2. **Whisper Integration:**
   ```python
   async def transcribe_with_timestamps(self, audio_path: str) -> dict:
       """
       Use Whisper to generate word-level timestamps
       Returns: {
           "segments": [...],
           "words": [
               {"word": "Hello", "start": 0.5, "end": 0.8, "confidence": 0.95},
               ...
           ]
       }
       """
   ```

3. **Database Storage:**
   ```python
   async def store_transcript(self, video_id: int, whisper_result: dict):
       """Store word-level transcript with timestamps in database"""
       
   async def get_words_in_range(self, video_id: int, start: float, end: float) -> List[dict]:
       """Get transcript words within time range"""
   ```

4. **Search Capabilities:**
   ```python
   # Keyword Search
   async def keyword_search(self, video_id: int, query: str) -> List[dict]:
       """Find exact word matches with context"""
       
   # Semantic Search (using embeddings)
   async def semantic_search(self, video_id: int, query: str) -> List[dict]:
       """Find semantically similar content"""
       
   # Timestamp Search
   async def find_timestamp(self, video_id: int, target_time: float) -> dict:
       """Find words near specific timestamp"""
   ```

5. **Filler Word Detection:**
   ```python
   FILLER_WORDS = ["um", "uh", "ah", "like", "you know", "so", "well", "actually"]
   
   def detect_filler_segments(self, transcript: List[dict]) -> List[tuple]:
       """Return (start_time, end_time) pairs of filler segments"""
   ```

6. **Caption Generation:**
   ```python
   def generate_srt(self, video_id: int, max_chars_per_line: int = 40) -> str:
       """Generate SRT subtitle file from transcript"""
       
   def generate_vtt(self, video_id: int, style_options: dict) -> str:
       """Generate WebVTT with styling"""
   ```

7. **Performance Optimizations:**
   - Async Whisper processing
   - Chunked processing for long videos
   - Caching transcription results
   - Batch database operations

8. **Quality Metrics:**
   - Confidence scoring
   - Speaking rate analysis  
   - Silence detection
   - Word accuracy estimation

9. **Error Handling:**
   - Audio format issues
   - Whisper model loading failures
   - Low-quality audio handling
   - Memory management for large files

Include progress tracking, confidence scoring, and comprehensive test coverage.
```

---

# PHASE 3: Frontend Development

## 3.1 React Frontend Setup

### Cursor Prompt for Frontend Foundation:

```
Create a modern React frontend for an AI-powered video editing application using Vite, TypeScript, and Tailwind CSS.

PROJECT REQUIREMENTS:
- React 18 with TypeScript
- Vite for fast development
- Tailwind CSS for styling
- Video.js for video playback
- Zustand for state management
- React Query for API calls
- Proper TypeScript interfaces
- Responsive design

FOLDER STRUCTURE:
frontend/
├── src/
│   ├── components/
│   │   ├── ui/                    # Reusable UI components
│   │   │   ├── Button.tsx
│   │   │   ├── Input.tsx
│   │   │   ├── Modal.tsx
│   │   │   └── Progress.tsx
│   │   ├── video/
│   │   │   ├── VideoPlayer.tsx    # Video.js wrapper
│   │   │   ├── Timeline.tsx       # Custom timeline
│   │   │   └── VideoControls.tsx  # Play/pause controls
│   │   ├── transcript/
│   │   │   ├── TranscriptPanel.tsx
│   │   │   ├── TranscriptWord.tsx
│   │   │   └── SearchResults.tsx
│   │   ├── chat/
│   │   │   ├── ChatInterface.tsx
│   │   │   ├── CommandInput.tsx
│   │   │   └── CommandHistory.tsx
│   │   ├── upload/
│   │   │   ├── FileUpload.tsx
│   │   │   └── UploadProgress.tsx
│   │   └── layout/
│   │       ├── Header.tsx
│   │       ├── Sidebar.tsx
│   │       └── MainLayout.tsx
│   ├── hooks/
│   │   ├── useVideo.ts           # Video state management
│   │   ├── useTranscript.ts      # Transcript operations
│   │   ├── useChat.ts            # Chat interface
│   │   └── useUpload.ts          # File upload
│   ├── stores/
│   │   ├── videoStore.ts         # Video state (Zustand)
│   │   ├── transcriptStore.ts    # Transcript state
│   │   └── uiStore.ts            # UI state
│   ├── services/
│   │   ├── api.ts                # API client
│   │   ├── websocket.ts          # Real-time updates
│   │   └── videoService.ts       # Video operations
│   ├── types/
│   │   ├── video.ts              # Video interfaces
│   │   ├── transcript.ts         # Transcript interfaces
│   │   └── api.ts                # API interfaces
│   ├── utils/
│   │   ├── timeFormat.ts         # Time formatting utilities
│   │   ├── videoUtils.ts         # Video helper functions
│   │   └── constants.ts          # App constants
│   ├── App.tsx
│   ├── main.tsx
│   └── index.css
├── package.json
├── vite.config.ts
├── tailwind.config.js
├── tsconfig.json
└── index.html

SPECIFIC REQUIREMENTS:

1. **TypeScript Interfaces:**
   ```typescript
   interface Video {
     id: string;
     filename: string;
     duration: number;
     url: string;
     thumbnail?: string;
     transcriptStatus: 'pending' | 'processing' | 'complete' | 'error';
   }

   interface TranscriptWord {
     id: string;
     word: string;
     start: number;
     end: number;
     confidence: number;
   }

   interface ChatMessage {
     id: string;
     type: 'user' | 'assistant' | 'system';
     content: string;
     timestamp: Date;
     command?: ParsedCommand;
   }
   ```

2. **State Management (Zustand):**
   ```typescript
   interface VideoStore {
     currentVideo: Video | null;
     isPlaying: boolean;
     currentTime: number;
     duration: number;
     volume: number;
     // Actions
     setVideo: (video: Video) => void;
     play: () => void;
     pause: () => void;
     seekTo: (time: number) => void;
   }
   ```

3. **Key Components:**
   - **VideoPlayer**: Video.js integration with custom controls
   - **TranscriptPanel**: Clickable transcript with highlighting
   - **ChatInterface**: Natural language command input
   - **Timeline**: Visual timeline with edit markers
   - **FileUpload**: Drag-and-drop video upload

4. **Styling Guidelines:**
   - Dark theme optimized for video editing
   - Consistent spacing using Tailwind's spacing scale
   - Professional video editing tool aesthetic
   - Responsive breakpoints for different screen sizes

5. **API Integration:**
   - React Query for caching and error handling
   - Proper loading states
   - Error boundaries
   - Optimistic updates where appropriate

6. **Real-time Features:**
   - WebSocket connection for transcription progress
   - Live transcript updates
   - Command processing status

7. **Performance Considerations:**
   - Video player optimization
   - Virtual scrolling for long transcripts
   - Debounced search inputs
   - Lazy loading of components

Please create the complete folder structure with all files, including proper TypeScript types, Tailwind styling, and component architecture. Focus on clean, maintainable code with proper separation of concerns.
```

## 3.2 Video Player Component

### Cursor Prompt for Video Player:

```
Create a sophisticated video player component using Video.js that integrates seamlessly with our transcript-based editing workflow.

Create `components/video/VideoPlayer.tsx` with the following requirements:

1. **Core Video Player Features:**
   - Video.js integration with custom skin
   - Responsive player that maintains aspect ratio
   - Custom timeline with edit markers
   - Frame-accurate seeking
   - Keyboard shortcuts (space, arrow keys)
   - Volume control and muting

2. **Transcript Integration:**
   - Click transcript word → seek to timestamp
   - Highlight current word being spoken
   - Visual indicators for edited segments
   - Search result markers on timeline

3. **Component Structure:**
   ```typescript
   interface VideoPlayerProps {
     video: Video;
     transcript: TranscriptWord[];
     currentTime: number;
     isPlaying: boolean;
     editMarkers: EditMarker[];
     searchResults: SearchResult[];
     onTimeUpdate: (time: number) => void;
     onPlay: () => void;
     onPause: () => void;
     onSeek: (time: number) => void;
   }

   interface EditMarker {
     id: string;
     type: 'cut' | 'trim' | 'caption';
     startTime: number;
     endTime: number;
     color: string;
   }
   ```

4. **Custom Timeline:**
   - Visual waveform (stretch feature)
   - Edit markers overlay
   - Precise time scrubbing
   - Zoom in/out functionality
   - Drag handles for edit points

5. **Keyboard Shortcuts:**
   ```typescript
   const SHORTCUTS = {
     'Space': 'togglePlayPause',
     'ArrowLeft': 'seekBackward5s',
     'ArrowRight': 'seekForward5s',
     'ArrowUp': 'volumeUp',
     'ArrowDown': 'volumeDown',
     'J': 'seekBackward10s',
     'K': 'togglePlayPause',
     'L': 'seekForward10s',
     'M': 'toggleMute'
   };
   ```

6. **Visual Indicators:**
   - Progress bar with edit segments
   - Current word highlighting
   - Search result markers
   - Caption overlay (when enabled)
   - Loading states for processing

7. **Performance Optimizations:**
   - Debounced time updates
   - Efficient transcript word lookups
   - Smooth seeking without re-renders
   - Memory management for long videos

8. **Error Handling:**
   - Video load failures
   - Network interruptions
   - Codec compatibility issues
   - Graceful degradation

9. **Accessibility:**
   - ARIA labels for controls
   - Keyboard navigation
   - Screen reader support
   - Caption support

10. **Integration Points:**
    ```typescript
    // Hook integration
    const {
      video,
      isPlaying,
      currentTime,
      duration,
      volume,
      play,
      pause,
      seekTo,
      setVolume
    } = useVideo();

    const {
      transcript,
      currentWord,
      searchResults,
      jumpToTime
    } = useTranscript();
    ```

Include proper TypeScript types, comprehensive error handling, and smooth UX interactions. The player should feel professional and responsive.
```

## 3.3 Transcript Panel Component

### Cursor Prompt for Transcript Panel:

```
Create an interactive transcript panel that serves as the primary interface for video navigation and editing commands.

Create `components/transcript/TranscriptPanel.tsx` with these capabilities:

1. **Core Transcript Display:**
   ```typescript
   interface TranscriptPanelProps {
     transcript: TranscriptWord[];
     currentTime: number;
     searchResults: SearchResult[];
     editMarkers: EditMarker[];
     onWordClick: (word: TranscriptWord) => void;
     onTextSelect: (selection: TextSelection) => void;
     onContextMenu: (word: TranscriptWord, event: MouseEvent) => void;
   }

   interface TextSelection {
     startWord: TranscriptWord;
     endWord: TranscriptWord;
     text: string;
     startTime: number;
     endTime: number;
   }
   ```

2. **Interactive Features:**
   - Click any word to jump to that timestamp
   - Text selection for range editing
   - Right-click context menu for quick actions
   - Search highlighting with smooth scrolling
   - Current word auto-highlighting
   - Confidence-based visual styling

3. **Visual Design:**
   ```typescript
   // Styling based on word confidence
   const getWordStyling = (confidence: number) => {
     if (confidence > 0.9) return 'text-white';
     if (confidence > 0.7) return 'text-gray-200';
     return 'text-gray-400';
   };

   // Current word highlighting
   const isCurrentWord = (word: TranscriptWord, currentTime: number) => {
     return currentTime >= word.start && currentTime <= word.end;
   };
   ```

4. **Search Integration:**
   - Highlight search matches
   - Navigate between search results
   - Contextual search results display
   - Auto-scroll to search results

5. **Text Selection Handling:**
   ```typescript
   const handleTextSelection = useCallback(() => {
     const selection = window.getSelection();
     if (selection && selection.rangeCount > 0) {
       const range = selection.getRangeAt(0);
       const selectedWords = extractWordsFromRange(range);
       onTextSelect({
         startWord: selectedWords[0],
         endWord: selectedWords[selectedWords.length - 1],
         text: selection.toString(),
         startTime: selectedWords[0].start,
         endTime: selectedWords[selectedWords.length - 1].end
       });
     }
   }, [onTextSelect]);
   ```

6. **Context Menu Actions:**
   ```typescript
   const contextMenuItems = [
     { label: 'Jump to this time', action: 'seek' },
     { label: 'Cut this segment', action: 'cut' },
     { label: 'Search for similar', action: 'search' },
     { label: 'Add caption here', action: 'caption' }
   ];
   ```

7. **Performance Optimizations:**
   - Virtual scrolling for long transcripts
   - Efficient word highlighting
   - Debounced scroll events
   - Memoized word components

8. **Editing Indicators:**
   - Visual markers for cut segments
   - Strikethrough for removed text
   - Different styling for filler words
   - Edit confidence indicators

9. **Accessibility:**
   - Proper ARIA labels
   - Keyboard navigation
   - Screen reader support
   - Focus management

10. **Advanced Features:**
    - Paragraph grouping
    - Speaker identification (if available)
    - Timestamp display options
    - Export transcript functionality

Create a smooth, responsive transcript interface that makes video navigation intuitive and editing commands discoverable.
```

## 3.4 Chat Interface Component

### Cursor Prompt for Chat Interface:

```
Create an intelligent chat interface for natural language video editing commands, similar to ChatGPT but specialized for video editing workflows.

Create `components/chat/ChatInterface.tsx` with the following:

1. **Chat Interface Structure:**
   ```typescript
   interface ChatInterfaceProps {
     onCommand: (command: string) => Promise<void>;
     isProcessing: boolean;
     video: Video | null;
     transcript: TranscriptWord[];
   }

   interface ChatMessage {
     id: string;
     type: 'user' | 'assistant' | 'system' | 'error';
     content: string;
     timestamp: Date;
     command?: ParsedCommand;
     result?: CommandResult;
   }
   ```

2. **Smart Command Input:**
   ```typescript
   // Auto-complete suggestions based on video context
   const getCommandSuggestions = (input: string, video: Video) => [
     "Find where they talk about...",
     "Cut from [timestamp] to [timestamp]",
     "Remove all filler words",
     "Add captions with [style]",
     "Export as TikTok video",
     "Make a 60-second highlight reel"
   ];

   // Context-aware placeholder text
   const getPlaceholder = (video: Video) => {
     if (!video.transcript) return "Upload a video to get started";
     return "Tell me what you'd like to do with this video...";
   };
   ```

3. **Message Types & Styling:**
   ```typescript
   const MessageComponent = ({ message }: { message: ChatMessage }) => {
     const styles = {
       user: 'bg-blue-600 text-white ml-auto',
       assistant: 'bg-gray-700 text-gray-100 mr-auto',
       system: 'bg-green-600 text-white mx-auto text-center',
       error: 'bg-red-600 text-white mx-auto'
     };

     return (
       <div className={`p-3 rounded-lg max-w-xs ${styles[message.type]}`}>
         {message.content}
         {message.command && <CommandPreview command={message.command} />}
       </div>
     );
   };
   ```

4. **Command Processing Flow:**
   ```typescript
   const handleCommand = async (input: string) => {
     // Add user message
     addMessage({ type: 'user', content: input });
     
     // Show processing state
     setIsProcessing(true);
     
     try {
       // Parse command
       const parsed = await parseCommand(input);
       
       // Show what we understood
       addMessage({ 
         type: 'assistant', 
         content: `I'll ${parsed.action} - ${parsed.description}`,
         command: parsed
       });
       
       // Execute command
       const result = await executeCommand(parsed);
       
       // Show result
       addMessage({
         type: 'system',
         content: `✅ ${result.message}`,
         result: result
       });
       
     } catch (error) {
       addMessage({
         type: 'error',
         content: `❌ ${error.message}`
       });
     } finally {
       setIsProcessing(false);
     }
   };
   ```

5. **Contextual Suggestions:**
   ```typescript
   const getSmartSuggestions = (video: Video, transcript: TranscriptWord[]) => {
     const suggestions = [];
     
     // Based on video content
     if (detectFillerWords(transcript).length > 10) {
       suggestions.push("Remove filler words (um, uh, ah)");
     }
     
     if (video.duration > 300) {
       suggestions.push("Create a 2-minute highlight reel");
     }
     
     if (!video.hasCaption) {
       suggestions.push("Add captions to this video");
     }
     
     // Based on transcript content
     const topics = extractTopics(transcript);
     topics.forEach(topic => {
       suggestions.push(`Find where they discuss ${topic}`);
     });
     
     return suggestions;
   };
   ```

6. **Command History & Quick Actions:**
   ```typescript
   const CommandHistory = ({ commands, onRerun }: CommandHistoryProps) => (
     <div className="space-y-2">
       {commands.map(cmd => (
         <div key={cmd.id} className="flex items-center justify-between p-2 bg-gray-800 rounded">
           <span className="text-sm text-gray-300">{cmd.description}</span>
           <button 
             onClick={() => onRerun(cmd)}
             className="text-blue-400 hover:text-blue-300"
           >
             ↻
           </button>
         </div>
       ))}
     </div>
   );
   ```

7. **Real-time Feedback:**
   ```typescript
   const ProcessingIndicator = ({ stage }: { stage: string }) => (
     <div className="flex items-center space-x-2 text-gray-400">
       <div className="animate-spin w-4 h-4 border-2 border-blue-500 border-t-transparent rounded-full" />
       <span className="text-sm">{stage}</span>
     </div>
   );
   ```

8. **Error Handling & Recovery:**
   ```typescript
   const ErrorMessage = ({ error, onRetry }: ErrorMessageProps) => (
     <div className="bg-red-900/20 border border-red-500 rounded p-3">
       <p className="text-red-300 mb-2">{error.message}</p>
       {error.suggestions && (
         <div className="space-y-1">
           {error.suggestions.map(suggestion => (
             <button
               key={suggestion}
               onClick={() => onRetry(suggestion)}
               className="block text-sm text-red-200 hover:text-white underline"
             >
               Try: "{suggestion}"
             </button>
           ))}
         </div>
       )}
     </div>
   );
   ```

Create a chat interface that feels natural and intelligent, with proper error handling and contextual awareness.
```

---

# PHASE 4: Integration & Advanced Features

## 4.1 State Management & API Integration

### Cursor Prompt for State Management:

```
Create a comprehensive state management system using Zustand for the AI video editor, with proper TypeScript types and API integration.

Create the following store files:

1. **Video Store** (`stores/videoStore.ts`):
   ```typescript
   interface VideoState {
     // Current video data
     currentVideo: Video | null;
     videos: Video[];
     
     // Playback state
     isPlaying: boolean;
     currentTime: number;
     duration: number;
     volume: number;
     playbackRate: number;
     
     // Edit state
     editHistory: EditAction[];
     hasUnsavedChanges: boolean;
     isExporting: boolean;
     exportProgress: number;
     
     // Actions
     setCurrentVideo: (video: Video) => void;
     updatePlayback: (state: Partial<PlaybackState>) => void;
     addEdit: (edit: EditAction) => void;
     undoEdit: () => void;
     redoEdit: () => void;
     saveProject: () => Promise<void>;
     exportVideo: (options: ExportOptions) => Promise<string>;
   }
   ```

2. **Transcript Store** (`stores/transcriptStore.ts`):
   ```typescript
   interface TranscriptState {
     // Transcript data
     transcript: TranscriptWord[];
     isTranscribing: boolean;
     transcriptionProgress: number;
     
     // Search state
     searchQuery: string;
     searchResults: SearchResult[];
     currentSearchIndex: number;
     
     // Selection state
     selectedWords: TranscriptWord[];
     selectedRange: { start: number; end: number } | null;
     
     // Actions
     setTranscript: (transcript: TranscriptWord[]) => void;
     searchTranscript: (query: string) => Promise<void>;
     selectWordRange: (start: TranscriptWord, end: TranscriptWord) => void;
     getCurrentWord: (time: number) => TranscriptWord | null;
     getWordsInRange: (start: number, end: number) => TranscriptWord[];
   }
   ```

3. **Chat Store** (`stores/chatStore.ts`):
   ```typescript
   interface ChatState {
     // Messages
     messages: ChatMessage[];
     isProcessingCommand: boolean;
     commandHistory: ParsedCommand[];
     
     // Command state
     lastCommand: ParsedCommand | null;
     pendingActions: CommandAction[];
     
     // Actions
     addMessage: (message: Omit<ChatMessage, 'id' | 'timestamp'>) => void;
     processCommand: (input: string) => Promise<void>;
     executeCommand: (command: ParsedCommand) => Promise<CommandResult>;
     clearHistory: () => void;
   }
   ```

4. **API Service** (`services/api.ts`):
   ```typescript
   class ApiService {
     private baseURL: string;
     private client: AxiosInstance;
     
     constructor(baseURL: string) {
       this.baseURL = baseURL;
       this.client = axios.create({
         baseURL,
         timeout: 30000,
       });
     }
     
     // Video operations
     async uploadVideo(file: File, onProgress?: (progress: number) => void): Promise<Video>;
     async getVideo(id: string): Promise<Video>;
     async deleteVideo(id: string): Promise<void>;
     
     // Transcript operations
     async transcribeVideo(videoId: string): Promise<{ jobId: string }>;
     async getTranscript(videoId: string): Promise<TranscriptWord[]>;
     async searchTranscript(videoId: string, query: string): Promise<SearchResult[]>;
     
     // Editing operations
     async trimVideo(videoId: string, segments: TrimSegment[]): Promise<EditResult>;
     async addCaptions(videoId: string, style: CaptionStyle): Promise<EditResult>;
     async removeFillerWords(videoId: string): Promise<EditResult>;
     
     // Chat operations
     async parseCommand(input: string, context: VideoContext): Promise<ParsedCommand>;
     async executeCommand(command: ParsedCommand): Promise<CommandResult>;
     
     // Export operations
     async exportVideo(videoId: string, options: ExportOptions): Promise<{ jobId: string }>;
     async getExportStatus(jobId: string): Promise<ExportStatus>;
   }
   ```

5. **React Query Integration** (`hooks/api/index.ts`):
   ```typescript
   // Video queries
   export const useUploadVideo = () => 
     useMutation({
       mutationFn: (file: File) => apiService.uploadVideo(file),
       onSuccess: (video) => {
         videoStore.getState().setCurrentVideo(video);
       }
     });
   
   export const useTranscribeVideo = () =>
     useMutation({
       mutationFn: (videoId: string) => apiService.transcribeVideo(videoId),
       onSuccess: () => {
         // Start polling for transcript completion
       }
     });
   
   export const useSearchTranscript = (videoId: string) =>
     useQuery({
       queryKey: ['transcript', videoId],
       queryFn: () => apiService.getTranscript(videoId),
       enabled: !!videoId,
       onSuccess: (transcript) => {
         transcriptStore.getState().setTranscript(transcript);
       }
     });
   ```

6. **WebSocket Integration** (`services/websocket.ts`):
   ```typescript
   class WebSocketService {
     private ws: WebSocket | null = null;
     private reconnectAttempts = 0;
     private maxReconnectAttempts = 5;
     
     connect(videoId: string) {
       this.ws = new WebSocket(`ws://localhost:8000/ws/${videoId}`);
       
       this.ws.onmessage = (event) => {
         const data = JSON.parse(event.data);
         this.handleMessage(data);
       };
       
       this.ws.onclose = () => {
         this.handleReconnect();
       };
     }
     
     private handleMessage(data: any) {
       switch (data.type) {
         case 'transcription_progress':
           transcriptStore.getState().updateProgress(data.progress);
           break;
         case 'transcription_complete':
           transcriptStore.getState().setTranscript(data.transcript);
           break;
         case 'export_progress':
           videoStore.getState().updateExportProgress(data.progress);
           break;
       }
     }
   }
   ```

7. **Custom Hooks** (`hooks/useVideo.ts`):
   ```typescript
   export const useVideo = () => {
     const store = useVideoStore();
     const uploadMutation = useUploadVideo();
     const transcribeMutation = useTranscribeVideo();
     
     const uploadAndTranscribe = useCallback(async (file: File) => {
       try {
         const video = await uploadMutation.mutateAsync(file);
         await transcribeMutation.mutateAsync(video.id);
         return video;
       } catch (error) {
         console.error('Upload failed:', error);
         throw error;
       }
     }, [uploadMutation, transcribeMutation]);
     
     return {
       ...store,
       uploadAndTranscribe,
       isUploading: uploadMutation.isLoading,
       isTranscribing: transcribeMutation.isLoading,
     };
   };
   ```

Include proper error handling, loading states, optimistic updates, and comprehensive TypeScript types throughout.
```

## 4.2 Advanced Features Implementation

### Cursor Prompt for Advanced Features:

```
Implement advanced features that will make our AI video editor stand out in the hackathon demo.

Create the following advanced components and features:

1. **Smart Export Presets** (`services/exportPresets.ts`):
   ```typescript
   interface ExportPreset {
     name: string;
     description: string;
     settings: {
       resolution: string;
       aspectRatio: string;
       maxDuration?: number;
       format: string;
       quality: 'low' | 'medium' | 'high';
       captions: boolean;
       thumbnail: boolean;
     };
     platformOptimized: string[];
   }

   const EXPORT_PRESETS: Record<string, ExportPreset> = {
     tiktok: {
       name: "TikTok Video",
       description: "Vertical 9:16 format, optimized for mobile viewing",
       settings: {
         resolution: "1080x1920",
         aspectRatio: "9:16",
         maxDuration: 60,
         format: "mp4",
         quality: "high",
         captions: true,
         thumbnail: true
       },
       platformOptimized: ["TikTok", "Instagram Reels", "YouTube Shorts"]
     },
     
     youtube: {
       name: "YouTube Video",
       description: "Standard 16:9 format for YouTube uploads",
       settings: {
         resolution: "1920x1080",
         aspectRatio: "16:9", 
         format: "mp4",
         quality: "high",
         captions: true,
         thumbnail: true
       },
       platformOptimized: ["YouTube", "Vimeo"]
     },
     
     linkedin: {
       name: "LinkedIn Post",
       description: "Square format for professional social media",
       settings: {
         resolution: "1080x1080",
         aspectRatio: "1:1",
         maxDuration: 600,
         format: "mp4", 
         quality: "medium",
         captions: true,
         thumbnail: true
       },
       platformOptimized: ["LinkedIn", "Twitter", "Facebook"]
     }
   };

   class SmartExportService {
     async generatePreview(videoId: string, preset: ExportPreset): Promise<string>;
     async exportWithPreset(videoId: string, presetName: string): Promise<ExportJob>;
     async suggestOptimalPreset(video: Video, targetPlatform?: string): Promise<string>;
   }
   ```

2. **Intelligent Highlight Generator** (`services/highlightGenerator.ts`):
   ```typescript
   class HighlightGenerator {
     async generateHighlights(
       transcript: TranscriptWord[],
       targetDuration: number,
       options: HighlightOptions
     ): Promise<HighlightSegment[]> {
       // Analyze transcript for key moments
       const keyMoments = await this.analyzeKeyMoments(transcript);
       
       // Score segments based on engagement factors
       const scoredSegments = this.scoreSegments(keyMoments, options);
       
       // Select optimal segments that fit target duration
       return this.selectOptimalSegments(scoredSegments, targetDuration);
     }

     private async analyzeKeyMoments(transcript: TranscriptWord[]): Promise<KeyMoment[]> {
       // Use OpenAI to identify compelling moments
       const analysis = await this.openaiClient.chat.completions.create({
         model: "gpt-4",
         messages: [{
           role: "system",
           content: "Analyze this transcript and identify the most engaging moments for a highlight reel..."
         }, {
           role: "user", 
           content: transcript.map(w => w.word).join(' ')
         }]
       });
       
       return this.parseKeyMoments(analysis.choices[0].message.content);
     }

     private scoreSegments(moments: KeyMoment[], options: HighlightOptions): ScoredSegment[] {
       return moments.map(moment => ({
         ...moment,
         score: this.calculateEngagementScore(moment, options)
       }));
     }

     private calculateEngagementScore(moment: KeyMoment, options: HighlightOptions): number {
       let score = 0;
       
       // Emotional intensity
       if (moment.emotion === 'excitement') score += 10;
       if (moment.emotion === 'surprise') score += 8;
       
       // Key topics mentioned
       if (moment.topics.some(t => options.priorityTopics?.includes(t))) score += 15;
       
       // Speaking pace (faster = more engaging)
       if (moment.speakingRate > 150) score += 5;
       
       // Question or call-to-action
       if (moment.hasQuestion || moment.hasCallToAction) score += 12;
       
       return score;
     }
   }
   ```

3. **Advanced Caption Styling** (`components/captions/CaptionStyler.tsx`):
   ```typescript
   interface CaptionStyle {
     fontFamily: string;
     fontSize: number;
     fontWeight: 'normal' | 'bold' | 'black';
     color: string;
     backgroundColor?: string;
     strokeColor?: string;
     strokeWidth?: number;
     position: 'top' | 'center' | 'bottom';
     animation: 'none' | 'fadeIn' | 'slideUp' | 'typewriter';
     maxWordsPerLine: number;
     lineHeight: number;
   }

   const CAPTION_PRESETS: Record<string, CaptionStyle> = {
     tiktok: {
       fontFamily: 'Helvetica Neue',
       fontSize: 48,
       fontWeight: 'bold',
       color: '#FFFFFF',
       strokeColor: '#000000',
       strokeWidth: 2,
       position: 'center',
       animation: 'fadeIn',
       maxWordsPerLine: 6,
       lineHeight: 1.2
     },
     
     professional: {
       fontFamily: 'Arial',
       fontSize: 32,
       fontWeight: 'normal', 
       color: '#FFFFFF',
       backgroundColor: 'rgba(0,0,0,0.8)',
       position: 'bottom',
       animation: 'none',
       maxWordsPerLine: 8,
       lineHeight: 1.4
     },
     
     creative: {
       fontFamily: 'Impact',
       fontSize: 56,
       fontWeight: 'black',
       color: '#FFD700',
       strokeColor: '#FF4500',
       strokeWidth: 3,
       position: 'top',
       animation: 'slideUp',
       maxWordsPerLine: 4,
       lineHeight: 1.1
     }
   };

   export const CaptionStyler = ({ onStyleChange }: CaptionStylerProps) => {
     const [currentStyle, setCurrentStyle] = useState<CaptionStyle>(CAPTION_PRESETS.tiktok);
     
     return (
       <div className="space-y-4">
         <div>
           <label className="block text-sm font-medium mb-2">Preset Styles</label>
           <div className="grid grid-cols-3 gap-2">
             {Object.entries(CAPTION_PRESETS).map(([name, style]) => (
               <button
                 key={name}
                 onClick={() => setCurrentStyle(style)}
                 className="p-2 rounded bg-gray-700 hover:bg-gray-600 text-sm capitalize"
               >
                 {name}
               </button>
             ))}
           </div>
         </div>
         
         {/* Custom style controls */}
         <div className="space-y-3">
           <ColorPicker
             label="Text Color"
             value={currentStyle.color}
             onChange={(color) => setCurrentStyle({...currentStyle, color})}
           />
           
           <Slider
             label="Font Size"
             min={16}
             max={72}
             value={currentStyle.fontSize}
             onChange={(fontSize) => setCurrentStyle({...currentStyle, fontSize})}
           />
           
           <Select
             label="Position"
             value={currentStyle.position}
             options={[
               { value: 'top', label: 'Top' },
               { value: 'center', label: 'Center' },
               { value: 'bottom', label: 'Bottom' }
             ]}
             onChange={(position) => setCurrentStyle({...currentStyle, position})}
           />
         </div>
         
         {/* Live preview */}
         <div className="mt-4">
           <CaptionPreview style={currentStyle} sampleText="This is how your captions will look" />
         </div>
       </div>
     );
   };
   ```

4. **Real-time Collaboration** (`services/collaboration.ts`):
   ```typescript
   class CollaborationService {
     private socket: Socket;
     private roomId: string;
     
     constructor(videoId: string) {
       this.roomId = `video-${videoId}`;
       this.socket = io('/collaboration');
     }
     
     joinRoom(userId: string, userName: string) {
       this.socket.emit('join-room', {
         roomId: this.roomId,
         user: { id: userId, name: userName }
       });
     }
     
     shareEdit(edit: EditAction) {
       this.socket.emit('edit-action', {
         roomId: this.roomId,
         edit,
         timestamp: Date.now()
       });
     }
     
     sharePlaybackPosition(currentTime: number) {
       this.socket.emit('playback-sync', {
         roomId: this.roomId,
         currentTime,
         timestamp: Date.now()
       });
     }
     
     onUserJoined(callback: (user: User) => void) {
       this.socket.on('user-joined', callback);
     }
     
     onEditReceived(callback: (edit: EditAction) => void) {
       this.socket.on('edit-received', callback);
     }
     
     onPlaybackSync(callback: (data: PlaybackSync) => void) {
       this.socket.on('playback-sync', callback);
     }
   }
   ```

5. **Smart Filler Word Detection** (`services/fillerDetection.ts`):
   ```typescript
   class FillerWordDetector {
     private fillerWords = [
       'um', 'uh', 'ah', 'er', 'hmm',
       'like', 'you know', 'so', 'well', 'actually',
       'basically', 'literally', 'right', 'okay'
     ];
     
     private pauseThreshold = 1.0; // seconds
     
     async detectFillers(transcript: TranscriptWord[]): Promise<FillerSegment[]> {
       const fillers: FillerSegment[] = [];
       
       for (let i = 0; i < transcript.length; i++) {
         const word = transcript[i];
         
         // Check for filler words
         if (this.isFillerWord(word.word)) {
           fillers.push({
             type: 'word',
             word: word.word,
             start: word.start,
             end: word.end,
             confidence: word.confidence
           });
         }
         
         // Check for long pauses
         if (i < transcript.length - 1) {
           const nextWord = transcript[i + 1];
           const pauseDuration = nextWord.start - word.end;
           
           if (pauseDuration > this.pauseThreshold) {
             fillers.push({
               type: 'pause',
               duration: pauseDuration,
               start: word.end,
               end: nextWord.start
             });
           }
         }
       }
       
       return this.optimizeFillerRemovals(fillers);
     }
     
     private isFillerWord(word: string): boolean {
       const normalized = word.toLowerCase().replace(/[.,!?]/g, '');
       return this.fillerWords.includes(normalized);
     }
     
     private optimizeFillerRemovals(fillers: FillerSegment[]): FillerSegment[] {
       // Don't remove fillers that are part of meaningful phrases
       // Don't create jarring cuts by removing too many consecutive fillers
       return fillers.filter(filler => {
         if (filler.type === 'word') {
           return filler.confidence < 0.8; // Only remove low-confidence fillers
         }
         return filler.duration > 2.0; // Only remove long pauses
       });
     }
   }
   ```

6. **Performance Monitoring** (`utils/performance.ts`):
   ```typescript
   class PerformanceMonitor {
     private metrics: Map<string, number[]> = new Map();
     
     startTimer(label: string): () => void {
       const startTime = performance.now();
       
       return () => {
         const duration = performance.now() - startTime;
         this.recordMetric(label, duration);
       };
     }
     
     recordMetric(label: string, value: number) {
       if (!this.metrics.has(label)) {
         this.metrics.set(label, []);
       }
       this.metrics.get(label)!.push(value);
     }
     
     getMetrics() {
       const results: Record<string, any> = {};
       
       for (const [label, values] of this.metrics) {
         results[label] = {
           count: values.length,
           avg: values.reduce((a, b) => a + b, 0) / values.length,
           min: Math.min(...values),
           max: Math.max(...values)
         };
       }
       
       return results;
     }
   }
   
   // Usage throughout the app
   export const performanceMonitor = new PerformanceMonitor();
   
   // Example usage in components
   const processVideo = async () => {
     const timer = performanceMonitor.startTimer('video-processing');
     try {
       await videoService.processVideo();
     } finally {
       timer();
     }
   };
   ```

These advanced features will create significant wow-factor for the hackathon demo while maintaining code quality and performance.
```

---

# PHASE 5: Demo Preparation & Deployment

## 5.1 Demo Flow & Presentation

### Cursor Prompt for Demo Components:

```
Create a compelling hackathon demo flow with all the components needed to showcase our AI video editor effectively.

1. **Demo Landing Page** (`components/demo/DemoLanding.tsx`):
   ```typescript
   export const DemoLanding = () => {
     const demoVideos = [
       {
         id: 'startup-pitch',
         title: 'Startup Pitch Video',
         description: 'CEO talking about fundraising and product vision',
         duration: 180,
         thumbnail: '/demo/startup-pitch-thumb.jpg',
         tags: ['Business', 'Fundraising', 'Product'],
         demoScenarios: [
           'Find fundraising discussion',
           'Remove filler words',
           'Create 60s highlight reel',
           'Export for LinkedIn'
         ]
       },
       {
         id: 'product-demo',
         title: 'Product Demo Video', 
         description: 'Technical walkthrough with lots of "ums" and pauses',
         duration: 240,
         thumbnail: '/demo/product-demo-thumb.jpg',
         tags: ['Tech', 'Demo', 'Tutorial'],
         demoScenarios: [
           'Clean up technical explanation',
           'Add professional captions',
           'Create TikTok version',
           'Extract key features discussion'
         ]
       }
     ];

     return (
       <div className="min-h-screen bg-gradient-to-br from-gray-900 to-gray-800">
         <div className="container mx-auto px-4 py-12">
           <div className="text-center mb-12">
             <h1 className="text-5xl font-bold text-white mb-4">
               AI Video Editor
             </h1>
             <p className="text-xl text-gray-300 mb-2">
               Stop hunting menus. Just tell your video editor what to do.
             </p>
             <p className="text-lg text-blue-400">
               Cursor IDE for Video Editing
             </p>
           </div>

           <div className="grid md:grid-cols-2 gap-8 mb-12">
             {demoVideos.map(video => (
               <DemoVideoCard
                 key={video.id}
                 video={video}
                 onStartDemo={() => startDemo(video.id)}
               />
             ))}
           </div>

           <div className="text-center">
             <button className="bg-gradient-to-r from-blue-600 to-purple-600 text-white px-8 py-3 rounded-lg text-lg font-semibold hover:from-blue-700 hover:to-purple-700 transition-all">
               Upload Your Own Video
             </button>
           </div>
         </div>
       </div>
     );
   };
   ```

2. **Guided Demo Tour** (`components/demo/GuidedTour.tsx`):
   ```typescript
   interface DemoStep {
     id: string;
     title: string;
     description: string;
     command: string;
     expectedResult: string;
     highlightElement?: string;
   }

   const DEMO_STEPS: DemoStep[] = [
     {
       id: 'upload',
       title: 'Step 1: Upload Video',
       description: 'Watch as we automatically transcribe your video with word-level timestamps',
       command: 'auto-transcription',
       expectedResult: 'Transcript appears with clickable words'
     },
     {
       id: 'search',
       title: 'Step 2: Smart Search',
       description: 'Find specific content using natural language',
       command: 'Find where they talk about fundraising',
       expectedResult: 'Video jumps to relevant timestamp',
       highlightElement: '.chat-input'
     },
     {
       id: 'clean',
       title: 'Step 3: Clean Audio', 
       description: 'Remove filler words and awkward pauses automatically',
       command: 'Remove all ums and long pauses',
       expectedResult: 'Video becomes more polished and professional'
     },
     {
       id: 'style',
       title: 'Step 4: Add Style',
       description: 'Add captions with custom styling',
       command: 'Add yellow captions in Impact font',
       expectedResult: 'Professional captions appear on video'
     },
     {
       id: 'export',
       title: 'Step 5: Smart Export',
       description: 'Export in platform-optimized formats',
       command: 'Export as TikTok video',
       expectedResult: 'Video reformatted to 9:16, under 60 seconds'
     }
   ];

   export const GuidedTour = ({ videoId }: { videoId: string }) => {
     const [currentStep, setCurrentStep] = useState(0);
     const [isExecuting, setIsExecuting] = useState(false);
     
     const executeStep = async (step: DemoStep) => {
       setIsExecuting(true);
       
       // Add dramatic pause for demo effect
       await new Promise(resolve => setTimeout(resolve, 1000));
       
       try {
         if (step.command !== 'auto-transcription') {
           await chatService.processCommand(step.command);
         }
         
         // Show success notification
         toast.success(step.expectedResult);
         
         // Auto-advance to next step
         setTimeout(() => {
           setCurrentStep(prev => Math.min(prev + 1, DEMO_STEPS.length - 1));
         }, 2000);
         
       } catch (error) {
         toast.error('Demo step failed - but you get the idea!');
       } finally {
         setIsExecuting(false);
       }
     };

     return (
       <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
         <div className="bg-gray-800 rounded-lg p-6 max-w-md w-full mx-4">
           <div className="flex justify-between items-center mb-4">
             <h3 className="text-lg font-semibold text-white">Demo Tour</h3>
             <button className="text-gray-400 hover:text-white">×</button>
           </div>
           
           <div className="mb-6">
             <div className="flex justify-between text-sm text-gray-400 mb-2">
               <span>Progress</span>
               <span>{currentStep + 1} / {DEMO_STEPS.length}</span>
             </div>
             <div className="w-full bg-gray-700 rounded-full h-2">
               <div 
                 className="bg-blue-600 h-2 rounded-full transition-all duration-500"
                 style={{ width: `${((currentStep + 1) / DEMO_STEPS.length) * 100}%` }}
               />
             </div>
           </div>

           {DEMO_STEPS[currentStep] && (
             <div>
               <h4 className="text-white font-medium mb-2">
                 {DEMO_STEPS[currentStep].title}
               </h4>
               <p className="text-gray-300 text-sm mb-4">
                 {DEMO_STEPS[currentStep].description}
               </p>
               
               {DEMO_STEPS[currentStep].command !== 'auto-transcription' && (
                 <div className="bg-gray-900 rounded p-3 mb-4">
                   <p className="text-blue-400 text-sm font-mono">
                     "{DEMO_STEPS[currentStep].command}"
                   </p>
                 </div>
               )}
               
               <button
                 onClick={() => executeStep(DEMO_STEPS[currentStep])}
                 disabled={isExecuting}
                 className="w-full bg-blue-600 text-white py-2 rounded hover:bg-blue-700 disabled:opacity-50"
               >
                 {isExecuting ? 'Executing...' : 'Run This Step'}
               </button>
             </div>
           )}
         </div>
       </div>
     );
   };
   ```

3. **Performance Dashboard** (`components/demo/PerformanceDashboard.tsx`):
   ```typescript
   export const PerformanceDashboard = () => {
     const [metrics, setMetrics] = useState<PerformanceMetrics>({});
     
     useEffect(() => {
       const interval = setInterval(() => {
         setMetrics(performanceMonitor.getMetrics());
       }, 1000);
       
       return () => clearInterval(interval);
     }, []);

     return (
       <div className="fixed bottom-4 right-4 bg-gray-800/95 backdrop-blur rounded-lg p-4 min-w-64">
         <h3 className="text-white font-semibold mb-3">Performance Metrics</h3>
         
         <div className="space-y-2 text-sm">
           {Object.entries(metrics).map(([key, data]) => (
             <div key={key} className="flex justify-between">
               <span className="text-gray-300">{key}:</span>
               <span className="text-green-400">{data.avg?.toFixed(0)}ms</span>
             </div>
           ))}
         </div>
         
         <div className="mt-3 pt-3 border-t border-gray-700">
           <div className="flex justify-between text-xs">
             <span className="text-gray-400">Memory Usage:</span>
             <span className="text-yellow-400">
               {Math.round(performance.memory?.usedJSHeapSize / 1024 / 1024)}MB
             </span>
           </div>
         </div>
       </div>
     );
   };
   ```

4. **Demo Video Player** (`components/demo/DemoVideoPlayer.tsx`):
   ```typescript
   export const DemoVideoPlayer = ({ videoId }: { videoId: string }) => {
     const [showBefore, setShowBefore] = useState(true);
     
     return (
       <div className="relative">
         {/* Before/After Toggle */}
         <div className="absolute top-4 right-4 z-10">
           <div className="bg-black/80 rounded-lg p-2">
             <button
               onClick={() => setShowBefore(!showBefore)}
               className={`px-4 py-2 rounded ${
                 showBefore ? 'bg-blue-600 text-white' : 'bg-gray-600 text-gray-300'
               }`}
             >
               {showBefore ? 'Original' : 'Edited'}
             </button>
           </div>
         </div>

         {/* Video Player */}
         <div className="aspect-video bg-black rounded-lg overflow-hidden">
           <VideoPlayer
             video={showBefore ? originalVideo : editedVideo}
             autoplay={false}
             controls={true}
           />
         </div>

         {/* Stats Overlay */}
         <div className="absolute bottom-4 left-4 bg-black/80 rounded-lg p-3">
           <div className="text-white text-sm space-y-1">
             <div>Duration: {formatTime(showBefore ? originalDuration : editedDuration)}</div>
             <div>Filler Words: {showBefore ? fillerWordCount : 0}</div>
             <div>Engagement Score: {engagementScore}/100</div>
           </div>
         </div>
       </div>
     );
   };
   ```

## 5.2 Deployment & Environment Setup

### Cursor Prompt for Deployment Configuration:

```
Create complete deployment configuration for our AI video editor using Docker and cloud deployment.

1. **Docker Configuration**:

   Create `docker-compose.yml`:
   ```yaml
   version: '3.8'
   services:
     frontend:
       build:
         context: ./frontend
         dockerfile: Dockerfile
       ports:
         - "3000:3000"
       environment:
         - VITE_API_URL=http://backend:8000
       depends_on:
         - backend

     backend:
       build:
         context: ./backend
         dockerfile: Dockerfile
       ports:
         - "8000:8000"
       environment:
         - DATABASE_URL=sqlite:///./videos.db
         - OPENAI_API_KEY=${OPENAI_API_KEY}
         - UPLOAD_DIR=/app/uploads
       volumes:
         - ./uploads:/app/uploads
         - ./temp:/app/temp
       depends_on:
         - redis

     redis:
       image: redis:alpine
       ports:
         - "6379:6379"

     nginx:
       image: nginx:alpine
       ports:
         - "80:80"
       volumes:
         - ./nginx.conf:/etc/nginx/nginx.conf
       depends_on:
         - frontend
         - backend
   ```

   Create `backend/Dockerfile`:
   ```dockerfile
   FROM python:3.11-slim

   # Install system dependencies
   RUN apt-get update && apt-get install -y \
       ffmpeg \
       git \
       && rm -rf /var/lib/apt/lists/*

   WORKDIR /app

   # Install Python dependencies
   COPY requirements.txt .
   RUN pip install --no-cache-dir -r requirements.txt

   # Install Whisper model
   RUN python -c "import whisper; whisper.load_model('small')"

   COPY . .

   # Create directories
   RUN mkdir -p uploads temp

   EXPOSE 8000

   CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
   ```

   Create `frontend/Dockerfile`:
   ```dockerfile
   FROM node:18-alpine as build

   WORKDIR /app
   COPY package*.json ./
   RUN npm ci

   COPY . .
   RUN npm run build

   FROM nginx:alpine
   COPY --from=build /app/dist /usr/share/nginx/html
   COPY nginx.conf /etc/nginx/conf.d/default.conf

   EXPOSE 3000
   CMD ["nginx", "-g", "daemon off;"]
   ```

2. **Environment Configuration**:

   Create `.env.example`:
   ```bash
   # API Keys
   OPENAI_API_KEY=your_openai_key_here
   ANTHROPIC_API_KEY=your_anthropic_key_here

   # Database
   DATABASE_URL=sqlite:///./videos.db

   # File Storage
   UPLOAD_DIR=./uploads
   TEMP_DIR=./temp
   MAX_FILE_SIZE=500000000  # 500MB

   # Server Config
   HOST=0.0.0.0
   PORT=8000
   WORKERS=1

   # Frontend Config
   VITE_API_URL=http://localhost:8000
   VITE_WS_URL=ws://localhost:8000

   # Demo Config
   DEMO_MODE=true
   DEMO_VIDEO_PATH=./demo/videos
   ```

3. **Vercel Deployment Config**:

   Create `vercel.json`:
   ```json
   {
     "version": 2,
     "builds": [
       {
         "src": "frontend/package.json",
         "use": "@vercel/static-build",
         "config": {
           "distDir": "dist"
         }
       },
       {
         "src": "backend/main.py",
         "use": "@vercel/python"
       }
     ],
     "routes": [
       {
         "src": "/api/(.*)",
         "dest": "/backend/main.py"
       },
       {
         "src": "/(.*)",
         "dest": "/frontend/$1"
       }
     ],
     "env": {
       "OPENAI_API_KEY": "@openai_key",
       "ANTHROPIC_API_KEY": "@anthropic_key"
     }
   }
   ```

4. **Deployment Scripts**:

   Create `scripts/deploy.sh`:
   ```bash
   #!/bin/bash
   set -e

   echo "🚀 Deploying AI Video Editor..."

   # Build frontend
   echo "📦 Building frontend..."
   cd frontend
   npm run build
   cd ..

   # Build and push Docker images
   echo "🐳 Building Docker images..."
   docker-compose build

   # Deploy to production
   if [ "$1" = "production" ]; then
     echo "🌟 Deploying to production..."
     docker-compose -f docker-compose.prod.yml up -d
   else
     echo "🧪 Starting development environment..."
     docker-compose up -d
   fi

   echo "✅ Deployment complete!"
   echo "Frontend: http://localhost:3000"
   echo "Backend: http://localhost:8000"
   echo "API Docs: http://localhost:8000/docs"
   ```

   Create `scripts/setup.sh`:
   ```bash
   #!/bin/bash
   set -e

   echo "🔧 Setting up AI Video Editor development environment..."

   # Check dependencies
   command -v node >/dev/null 2>&1 || { echo "❌ Node.js is required but not installed."; exit 1; }
   command -v python3 >/dev/null 2>&1 || { echo "❌ Python 3 is required but not installed."; exit 1; }
   command -v docker >/dev/null 2>&1 || { echo "❌ Docker is required but not installed."; exit 1; }

   # Setup backend
   echo "🐍 Setting up Python backend..."
   cd backend
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   cd ..

   # Setup frontend
   echo "⚛️ Setting up React frontend..."
   cd frontend
   npm install
   cd ..

   # Create necessary directories
   mkdir -p uploads temp demo/videos

   # Copy environment file
   if [ ! -f .env ]; then
     cp .env.example .env
     echo "📝 Please update .env file with your API keys"
   fi

   echo "✅ Setup complete!"
   echo "Run 'npm run dev' to start development servers"
   ```

5. **Production Optimization**:

   Create `docker-compose.prod.yml`:
   ```yaml
   version: '3.8'
   services:
     frontend:
       build:
         context: ./frontend
         dockerfile: Dockerfile.prod
       restart: unless-stopped

     backend:
       build:
         context: ./backend
         dockerfile: Dockerfile.prod
       restart: unless-stopped
       environment:
         - DATABASE_URL=${DATABASE_URL}
         - OPENAI_API_KEY=${OPENAI_API_KEY}
       volumes:
         - uploads:/app/uploads
         - temp:/app/temp

     redis:
       image: redis:alpine
       restart: unless-stopped
       volumes:
         - redis_data:/data

     nginx:
       image: nginx:alpine
       ports:
         - "80:80"
         - "443:443"
       volumes:
         - ./nginx.prod.conf:/etc/nginx/nginx.conf
         - ./ssl:/etc/nginx/ssl
       restart: unless-stopped

   volumes:
     uploads:
     temp:
     redis_data:
   ```

6. **Monitoring & Health Checks**:

   Create `backend/app/health.py`:
   ```python
   from fastapi import APIRouter, HTTPException
   import psutil
   import time
   from datetime import datetime

   router = APIRouter()

   @router.get("/health")
   async def health_check():
       return {
           "status": "healthy",
           "timestamp": datetime.utcnow().isoformat(),
           "uptime": time.time() - start_time
       }

   @router.get("/health/detailed")
   async def detailed_health():
       try:
           # Check system resources
           cpu_percent = psutil.cpu_percent()
           memory = psutil.virtual_memory()
           disk = psutil.disk_usage('/')
           
           # Check dependencies
           whisper_status = check_whisper_availability()
           ffmpeg_status = check_ffmpeg_availability()
           
           return {
               "status": "healthy",
               "system": {
                   "cpu_usage": f"{cpu_percent}%",
                   "memory_usage": f"{memory.percent}%",
                   "disk_usage": f"{disk.percent}%"
               },
               "dependencies": {
                   "whisper": whisper_status,
                   "ffmpeg": ffmpeg_status
               },
               "timestamp": datetime.utcnow().isoformat()
           }
       except Exception as e:
           raise HTTPException(status_code=503, detail=f"Health check failed: {str(e)}")
   ```

This deployment configuration ensures reliable production deployment with proper monitoring, scaling, and error handling.
```

## 5.3 Final Integration & Testing

### Cursor Prompt for End-to-End Integration:

```
Create the final integration layer that connects all components and includes comprehensive testing for the hackathon demo.

1. **Main Application Integration** (`App.tsx`):
   ```typescript
   import React, { useEffect, useState } from 'react';
   import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
   import { Toaster } from 'react-hot-toast';
   import { ErrorBoundary } from 'react-error-boundary';

   import { MainLayout } from './components/layout/MainLayout';
   import { DemoLanding } from './components/demo/DemoLanding';
   import { GuidedTour } from './components/demo/GuidedTour';
   import { PerformanceDashboard } from './components/demo/PerformanceDashboard';
   import { LoadingOverlay } from './components/ui/LoadingOverlay';
   import { ErrorFallback } from './components/ui/ErrorFallback';

   import { useVideoStore } from './stores/videoStore';
   import { useChatStore } from './stores/chatStore';
   import { performanceMonitor } from './utils/performance';
   import { apiService } from './services/api';
   import { websocketService } from './services/websocket';

   const queryClient = new QueryClient({
     defaultOptions: {
       queries: {
         retry: 2,
         staleTime: 5 * 60 * 1000, // 5 minutes
       },
     },
   });

   function App() {
     const [isInitialized, setIsInitialized] = useState(false);
     const [showDemo, setShowDemo] = useState(true);
     const [showGuidedTour, setShowGuidedTour] = useState(false);
     
     const { currentVideo } = useVideoStore();
     const { addMessage } = useChatStore();

     useEffect(() => {
       const initializeApp = async () => {
         const timer = performanceMonitor.startTimer('app-initialization');
         
         try {
           // Initialize services
           await apiService.initialize();
           
           // Set up error handling
           window.addEventListener('unhandledrejection', handleUnhandledError);
           window.addEventListener('error', handleGlobalError);
           
           // Welcome message
           addMessage({
             type: 'assistant',
             content: 'Welcome to the AI Video Editor! Upload a video to get started, or try our demo.'
           });
           
           setIsInitialized(true);
         } catch (error) {
           console.error('App initialization failed:', error);
         } finally {
           timer();
         }
       };

       initializeApp();
     }, []);

     const handleVideoUploaded = (video: Video) => {
       setShowDemo(false);
       
       // Start WebSocket connection for real-time updates
       websocketService.connect(video.id);
       
       // Offer guided tour for first-time users
       const isFirstTime = !localStorage.getItem('hasUsedEditor');
       if (isFirstTime) {
         setShowGuidedTour(true);
         localStorage.setItem('hasUsedEditor', 'true');
       }
     };

     const handleDemoStart = (demoVideoId: string) => {
       setShowDemo(false);
       setShowGuidedTour(true);
     };

     if (!isInitialized) {
       return <LoadingOverlay message="Initializing AI Video Editor..." />;
     }

     return (
       <QueryClientProvider client={queryClient}>
         <ErrorBoundary FallbackComponent={ErrorFallback} onError={logErrorToService}>
           <div className="App">
             {showDemo && !currentVideo ? (
               <DemoLanding onStartDemo={handleDemoStart} onVideoUpload={handleVideoUploaded} />
             ) : (
               <MainLayout>
                 {/* Main editing interface */}
                 <VideoEditorInterface />
               </MainLayout>
             )}

             {showGuidedTour && currentVideo && (
               <GuidedTour 
                 videoId={currentVideo.id} 
                 onComplete={() => setShowGuidedTour(false)} 
               />
             )}

             {/* Global components */}
             <Toaster position="top-right" />
             <PerformanceDashboard />
             
             {/* Development tools (only in dev mode) */}
             {import.meta.env.DEV && <DevTools />}
           </div>
         </ErrorBoundary>
       </QueryClientProvider>
     );
   }

   const VideoEditorInterface = () => {
     return (
       <div className="grid grid-cols-12 h-screen">
         {/* Transcript Panel */}
         <div className="col-span-3 border-r border-gray-700">
           <TranscriptPanel />
         </div>
         
         {/* Video Player */}
         <div className="col-span-6 flex flex-col">
           <VideoPlayer />
           <Timeline />
         </div>
         
         {/* Chat Interface */}
         <div className="col-span-3 border-l border-gray-700">
           <ChatInterface />
         </div>
       </div>
     );
   };

   export default App;
   ```

2. **Integration Testing Suite** (`tests/integration/`):
   ```typescript
   // tests/integration/fullWorkflow.test.ts
   import { describe, it, expect, beforeAll, afterAll } from 'vitest';
   import { render, screen, fireEvent, waitFor } from '@testing-library/react';
   import { setupServer } from 'msw/node';
   import { rest } from 'msw';

   import App from '../App';
   import { mockVideoFile, mockTranscript, mockEditedVideo } from './mocks';

   const server = setupServer(
     rest.post('/api/upload', (req, res, ctx) => {
       return res(ctx.json(mockVideoFile));
     }),
     
     rest.post('/api/transcribe/:videoId', (req, res, ctx) => {
       return res(ctx.json({ jobId: 'transcript-123' }));
     }),
     
     rest.get('/api/transcript/:videoId', (req, res, ctx) => {
       return res(ctx.json(mockTranscript));
     }),
     
     rest.post('/api/chat', (req, res, ctx) => {
       return res(ctx.json({
         command_type: 'SEARCH',
         parameters: { query: 'fundraising' },
         confidence: 0.95
       }));
     })
   );

   beforeAll(() => server.listen());
   afterAll(() => server.close());

   describe('Complete Video Editing Workflow', () => {
     it('should complete end-to-end demo workflow', async () => {
       render(<App />);
       
       // 1. Start with demo landing
       expect(screen.getByText('AI Video Editor')).toBeInTheDocument();
       
       // 2. Upload video
       const uploadInput = screen.getByLabelText(/upload video/i);
       fireEvent.change(uploadInput, { target: { files: [mockVideoFile] } });
       
       // 3. Wait for transcription
       await waitFor(() => {
         expect(screen.getByText(/transcript/i)).toBeInTheDocument();
       });
       
       // 4. Test search functionality
       const chatInput = screen.getByPlaceholderText(/tell me what you'd like to do/i);
       fireEvent.change(chatInput, { target: { value: 'Find where they talk about fundraising' } });
       fireEvent.submit(chatInput);
       
       await waitFor(() => {
         expect(screen.getByText(/jumping to/i)).toBeInTheDocument();
       });
       
       // 5. Test editing commands
       fireEvent.change(chatInput, { target: { value: 'Remove all filler words' } });
       fireEvent.submit(chatInput);
       
       await waitFor(() => {
         expect(screen.getByText(/removed filler words/i)).toBeInTheDocument();
       });
       
       // 6. Test export
       fireEvent.change(chatInput, { target: { value: 'Export as TikTok video' } });
       fireEvent.submit(chatInput);
       
       await waitFor(() => {
         expect(screen.getByText(/exporting/i)).toBeInTheDocument();
       });
       
       // Verify the complete workflow completed successfully
       expect(screen.getByText(/export complete/i)).toBeInTheDocument();
     });
   });
   ```

3. **Performance Testing** (`tests/performance/`):
   ```typescript
   // tests/performance/loadTest.ts
   import { describe, it, expect } from 'vitest';
   import { performanceMonitor } from '../../utils/performance';

   describe('Performance Benchmarks', () => {
     it('should transcribe 2-minute video under 30 seconds', async () => {
       const timer = performanceMonitor.startTimer('transcription-test');
       
       const result = await transcriptionService.transcribeVideo('test-video-2min');
       
       const duration = timer();
       expect(duration).toBeLessThan(30000); // 30 seconds
       expect(result.words.length).toBeGreaterThan(0);
     });

     it('should handle search queries under 1 second', async () => {
       const timer = performanceMonitor.startTimer('search-test');
       
       const results = await searchService.searchTranscript('test-video', 'fundraising');
       
       const duration = timer();
       expect(duration).toBeLessThan(1000); // 1 second
       expect(results.length).toBeGreaterThan(0);
     });

     it('should process NLP commands under 2 seconds', async () => {
       const timer = performanceMonitor.startTimer('nlp-test');
       
       const parsed = await nlpService.parseCommand('Remove all filler words');
       
       const duration = timer();
       expect(duration).toBeLessThan(2000); // 2 seconds
       expect(parsed.command_type).toBe('EDIT_FILLER');
     });
   });
   ```

4. **Demo Data Generator** (`scripts/generateDemoData.ts`):
   ```typescript
   import fs from 'fs';
   import path from 'path';
   
   interface DemoScenario {
     id: string;
     name: string;
     video: string;
     transcript: string;
     commands: DemoCommand[];
     expectedResults: string[];
   }

   interface DemoCommand {
     input: string;
     expectedType: string;
     expectedParams: Record<string, any>;
   }

   const DEMO_SCENARIOS: DemoScenario[] = [
     {
       id: 'startup-pitch',
       name: 'Startup Pitch Cleanup',
       video: 'startup-pitch-raw.mp4',
       transcript: 'startup-pitch-transcript.json',
       commands: [
         {
           input: 'Find where they talk about fundraising',
           expectedType: 'SEARCH',
           expectedParams: { query: 'fundraising', search_type: 'semantic' }
         },
         {
           input: 'Remove all ums and ahs',
           expectedType: 'EDIT_FILLER',
           expectedParams: { filler_words: ['um', 'uh', 'ah'] }
         },
         {
           input: 'Create a 60-second highlight reel',
           expectedType: 'EDIT_HIGHLIGHT',
           expectedParams: { target_duration: 60 }
         },
         {
           input: 'Add professional captions',
           expectedType: 'STYLE_CAPTIONS',
           expectedParams: { style: 'professional', enabled: true }
         },
         {
           input: 'Export for LinkedIn',
           expectedType: 'EXPORT',
           expectedParams: { format: 'linkedin', aspect_ratio: '1:1' }
         }
       ],
       expectedResults: [
         'Video jumps to fundraising discussion at 1:32',
         'Removed 23 filler words, video is now 15 seconds shorter',
         'Created engaging 60-second highlight reel',
         'Added professional captions with clean styling',
         'Exported square format video optimized for LinkedIn'
       ]
     },
     
     {
       id: 'product-demo',
       name: 'Technical Demo Polish',
       video: 'product-demo-raw.mp4',
       transcript: 'product-demo-transcript.json',
       commands: [
         {
           input: 'Find the most important features discussion',
           expectedType: 'SEARCH',
           expectedParams: { query: 'key features', search_type: 'semantic' }
         },
         {
           input: 'Clean up the technical explanation',
           expectedType: 'EDIT_FILLER',
           expectedParams: { include_pauses: true, confidence_threshold: 0.7 }
         },
         {
           input: 'Add animated captions for TikTok',
           expectedType: 'STYLE_CAPTIONS',
           expectedParams: { style: 'tiktok', animation: 'slideUp' }
         },
         {
           input: 'Make it vertical for mobile',
           expectedType: 'EXPORT',
           expectedParams: { format: 'tiktok', aspect_ratio: '9:16' }
         }
       ],
       expectedResults: [
         'Highlighted key features discussion starting at 2:14',
         'Polished technical explanation, removed hesitations',
         'Added eye-catching animated captions',
         'Reformatted to vertical 9:16 aspect ratio'
       ]
     }
   ];

   // Generate demo data files
   export const generateDemoData = () => {
     const demoDir = './public/demo';
     
     if (!fs.existsSync(demoDir)) {
       fs.mkdirSync(demoDir, { recursive: true });
     }
     
     // Save scenarios
     fs.writeFileSync(
       path.join(demoDir, 'scenarios.json'),
       JSON.stringify(DEMO_SCENARIOS, null, 2)
     );
     
     // Generate test commands for each scenario
     DEMO_SCENARIOS.forEach(scenario => {
       const testFile = `
   // Auto-generated test for ${scenario.name}
   describe('${scenario.name} Demo', () => {
     ${scenario.commands.map((cmd, i) => `
     it('should handle: "${cmd.input}"', async () => {
       const result = await nlpParser.parseCommand('${cmd.input}');
       expect(result.command_type).toBe('${cmd.expectedType}');
       expect(result.parameters).toEqual(${JSON.stringify(cmd.expectedParams)});
     });`).join('\n')}
   });
       `;
       
       fs.writeFileSync(
         path.join(demoDir, `${scenario.id}.test.ts`),
         testFile
       );
     });
     
     console.log('✅ Demo data generated successfully!');
   };
   ```

5. **Error Recovery & Fallbacks** (`utils/errorRecovery.ts`):
   ```typescript
   class ErrorRecoveryService {
     private retryAttempts: Map<string, number> = new Map();
     private maxRetries = 3;
     
     async withRetry<T>(
       operation: () => Promise<T>,
       operationId: string,
       customMessage?: string
     ): Promise<T> {
       const attempts = this.retryAttempts.get(operationId) || 0;
       
       try {
         const result = await operation();
         this.retryAttempts.delete(operationId); // Reset on success
         return result;
       } catch (error) {
         if (attempts < this.maxRetries) {
           this.retryAttempts.set(operationId, attempts + 1);
           
           // Exponential backoff
           const delay = Math.pow(2, attempts) * 1000;
           await new Promise(resolve => setTimeout(resolve, delay));
           
           return this.withRetry(operation, operationId, customMessage);
         }
         
         // Max retries exceeded - provide helpful error
         throw new Error(customMessage || `Operation failed after ${this.maxRetries} attempts: ${error.message}`);
       }
     }
     
     handleCommandFailure(