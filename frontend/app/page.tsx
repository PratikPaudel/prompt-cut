'use client';

import { useState, useRef, useEffect } from 'react';
import { MainLayout } from '@/components/layout/MainLayout';
import { VideoPlayer } from '@/components/video/VideoPlayer';
import { useVideoStore } from '@/stores/videoStore';
import { useChatStore } from '@/stores/chatStore';
import { 
  Sparkles, 
  Film, 
  Upload, 
  Send, 
  Loader2,
  Play,
  Pause,
  SkipBack,
  SkipForward,
  Volume2,
  Maximize2,
  Plus
} from 'lucide-react';

export default function Home() {
  const { currentVideo, isPlaying, currentTime, duration, play, pause, seekTo } = useVideoStore();
  const { messages, addMessage, isProcessingCommand, setProcessingCommand } = useChatStore();
  const [prompt, setPrompt] = useState('');
  const [isDragging, setIsDragging] = useState(false);
  const [isDraggingPlayhead, setIsDraggingPlayhead] = useState(false);
  const [timelineHoverX, setTimelineHoverX] = useState<number | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const timelineRef = useRef<HTMLDivElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Auto-scroll chat to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Handle global mouse events for timeline dragging
  useEffect(() => {
    const handleGlobalMouseMove = (e: MouseEvent) => {
      if (!isDraggingPlayhead || !currentVideo || !timelineRef.current) return;
      const rect = timelineRef.current.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const percentage = Math.max(0, Math.min(1, x / rect.width));
      const newTime = percentage * duration;
      seekTo(newTime);
    };

    const handleGlobalMouseUp = () => {
      setIsDraggingPlayhead(false);
    };

    if (isDraggingPlayhead) {
      document.addEventListener('mousemove', handleGlobalMouseMove);
      document.addEventListener('mouseup', handleGlobalMouseUp);
    }

    return () => {
      document.removeEventListener('mousemove', handleGlobalMouseMove);
      document.removeEventListener('mouseup', handleGlobalMouseUp);
    };
  }, [isDraggingPlayhead, currentVideo, duration, seekTo]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!prompt.trim() || isProcessingCommand) return;

    const userPrompt = prompt.trim();
    setPrompt('');

    // Add user message
    addMessage({
      type: 'user',
      content: userPrompt
    });

    // Process command
    setProcessingCommand(true);

    try {
      // Simulate processing
      await new Promise(resolve => setTimeout(resolve, 1500));

      // Add assistant response
      addMessage({
        type: 'assistant',
        content: `I'll help you with: "${userPrompt}"`
      });

      // Handle specific commands
      if (userPrompt.toLowerCase().includes('remove filler')) {
        addMessage({
          type: 'system',
          content: '✅ Removed 23 filler words, video is now 15 seconds shorter'
        });
      }
    } catch (error) {
      addMessage({
        type: 'error',
        content: 'Failed to process command. Please try again.'
      });
    } finally {
      setProcessingCommand(false);
    }
  };

  const handleFileSelect = (file: File) => {
    if (file.type.startsWith('video/')) {
      // Create a video element to get duration
      const videoElement = document.createElement('video');
      videoElement.preload = 'metadata';
      
      videoElement.onloadedmetadata = () => {
        // Create the video object with actual duration
        const mockVideo = {
          id: 'demo-video',
          filename: file.name,
          url: URL.createObjectURL(file),
          duration: videoElement.duration || 120,
          transcriptStatus: 'pending' as const,
          createdAt: new Date(),
          updatedAt: new Date()
        };
        useVideoStore.getState().setCurrentVideo(mockVideo);
        
        // Clean up
        URL.revokeObjectURL(videoElement.src);
      };
      
      videoElement.src = URL.createObjectURL(file);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files[0];
    if (file) handleFileSelect(file);
  };

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <MainLayout>
      <div className="h-screen flex bg-gray-950">
        {/* Main Editor Area */}
        <div className="flex-1 flex flex-col">
          {/* Video Preview Window */}
          <div 
            className="flex-1 bg-black relative flex items-center justify-center border-b border-gray-800"
            onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
          >
            {currentVideo ? (
              <div className="w-full h-full flex items-center justify-center">
                <VideoPlayer />
              </div>
            ) : (
              <div className={`text-center p-8 ${isDragging ? 'bg-blue-900/20' : ''}`}>
                <Film className="w-16 h-16 mx-auto mb-4 text-gray-600" />
                <p className="text-gray-400 mb-4">Drop a video here to get started</p>
                <button
                  onClick={() => fileInputRef.current?.click()}
                  className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors inline-flex items-center gap-2"
                >
                  <Upload className="w-4 h-4" />
                  Choose Video
                </button>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="video/*"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) handleFileSelect(file);
                  }}
                  className="hidden"
                />
              </div>
            )}

            {/* Video Controls Overlay */}
            {currentVideo && (
              <div className="absolute bottom-4 left-4 right-4 bg-gray-900/90 backdrop-blur rounded-lg p-3">
                <div className="flex items-center gap-3">
                  <button
                    onClick={() => isPlaying ? pause() : play()}
                    className="text-white hover:text-blue-400 transition-colors"
                  >
                    {isPlaying ? <Pause className="w-5 h-5" /> : <Play className="w-5 h-5" />}
                  </button>
                  <button 
                    onClick={() => seekTo(Math.max(0, currentTime - 10))}
                    className="text-white hover:text-blue-400 transition-colors"
                  >
                    <SkipBack className="w-5 h-5" />
                  </button>
                  <button 
                    onClick={() => seekTo(Math.min(duration, currentTime + 10))}
                    className="text-white hover:text-blue-400 transition-colors"
                  >
                    <SkipForward className="w-5 h-5" />
                  </button>
                  <div className="flex-1 flex items-center gap-2">
                    <span className="text-xs text-gray-400">{formatTime(currentTime)}</span>
                    <div 
                      className="flex-1 h-1 bg-gray-700 rounded-full relative cursor-pointer"
                      onClick={(e) => {
                        const rect = e.currentTarget.getBoundingClientRect();
                        const x = e.clientX - rect.left;
                        const percentage = x / rect.width;
                        const newTime = percentage * duration;
                        seekTo(Math.max(0, Math.min(duration, newTime)));
                      }}
                    >
                      <div 
                        className="absolute top-0 left-0 h-full bg-blue-500 rounded-full pointer-events-none"
                        style={{ width: duration > 0 ? `${(currentTime / duration) * 100}%` : '0%' }}
                      />
                    </div>
                    <span className="text-xs text-gray-400">{formatTime(duration)}</span>
                  </div>
                  <button className="text-white hover:text-blue-400 transition-colors">
                    <Volume2 className="w-5 h-5" />
                  </button>
                  <button className="text-white hover:text-blue-400 transition-colors">
                    <Maximize2 className="w-5 h-5" />
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* Timeline Track Editor */}
          <div className="h-48 bg-gray-900 border-t border-gray-800 p-4">
            <div className="flex items-center gap-3 mb-3">
              <span className="text-sm text-gray-400">Timeline</span>
              <button className="text-gray-400 hover:text-white transition-colors">
                <Plus className="w-4 h-4" />
              </button>
            </div>
            
            {/* Timeline Track */}
            <div 
              ref={timelineRef}
              className="bg-gray-800 rounded-lg h-20 relative overflow-hidden cursor-pointer"
              onMouseDown={(e) => {
                if (!currentVideo || !timelineRef.current) return;
                const rect = timelineRef.current.getBoundingClientRect();
                const x = e.clientX - rect.left;
                const percentage = x / rect.width;
                const newTime = percentage * duration;
                seekTo(Math.max(0, Math.min(duration, newTime)));
                setIsDraggingPlayhead(true);
              }}
              onMouseMove={(e) => {
                if (!currentVideo || !timelineRef.current) return;
                const rect = timelineRef.current.getBoundingClientRect();
                const x = e.clientX - rect.left;
                setTimelineHoverX(x);
                
                if (isDraggingPlayhead) {
                  e.preventDefault();
                  const percentage = Math.max(0, Math.min(1, x / rect.width));
                  const newTime = percentage * duration;
                  seekTo(newTime);
                }
              }}
              onMouseLeave={() => setTimelineHoverX(null)}
            >
              {currentVideo ? (
                <div className="relative h-full">
                  {/* Track content */}
                  <div className="absolute inset-0 bg-gradient-to-r from-blue-600/20 to-purple-600/20" />
                  
                  {/* Hover indicator */}
                  {timelineHoverX !== null && !isDraggingPlayhead && (
                    <div 
                      className="absolute top-0 bottom-0 w-0.5 bg-gray-500 opacity-50 pointer-events-none"
                      style={{ left: `${timelineHoverX}px` }}
                    />
                  )}
                  
                  {/* Playhead */}
                  <div 
                    className={`absolute top-0 bottom-0 w-1 pointer-events-none z-10 transition-none ${
                      isDraggingPlayhead ? 'bg-red-600' : 'bg-red-500'
                    }`}
                    style={{ 
                      left: duration > 0 ? `${(currentTime / duration) * 100}%` : '0%',
                      transform: 'translateX(-50%)'
                    }}
                  >
                    <div className={`absolute -top-1 left-1/2 transform -translate-x-1/2 w-3 h-3 rotate-45 ${
                      isDraggingPlayhead ? 'bg-red-600 scale-125' : 'bg-red-500'
                    } transition-transform`} />
                  </div>
                  
                  {/* Waveform visualization placeholder */}
                  <div className="absolute inset-x-0 top-1/2 transform -translate-y-1/2 h-12 flex items-end gap-0.5 px-2">
                    {Array.from({ length: 50 }).map((_, i) => (
                      <div
                        key={i}
                        className="flex-1 bg-blue-500/30 rounded-t"
                        style={{ height: `${Math.random() * 100}%` }}
                      />
                    ))}
                  </div>
                </div>
              ) : (
                <div className="flex items-center justify-center h-full text-gray-600 text-sm">
                  No video loaded
                </div>
              )}
            </div>

            {/* Timeline controls */}
            <div className="flex items-center gap-2 mt-2">
              <button className="px-2 py-1 text-xs bg-gray-800 text-gray-400 rounded hover:bg-gray-700 transition-colors">
                Split
              </button>
              <button className="px-2 py-1 text-xs bg-gray-800 text-gray-400 rounded hover:bg-gray-700 transition-colors">
                Delete
              </button>
              <button className="px-2 py-1 text-xs bg-gray-800 text-gray-400 rounded hover:bg-gray-700 transition-colors">
                Zoom In
              </button>
              <button className="px-2 py-1 text-xs bg-gray-800 text-gray-400 rounded hover:bg-gray-700 transition-colors">
                Zoom Out
              </button>
            </div>
          </div>
        </div>

        {/* AI Assistant Panel */}
        <div className="w-[400px] flex flex-col border-l border-gray-800 bg-gray-900">
          {/* Header */}
          <div className="p-4 border-b border-gray-800">
            <h2 className="text-lg font-semibold text-white flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-blue-500" />
              AI Assistant
            </h2>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4">
            {messages.length === 0 ? (
              <div className="text-center py-8">
                <Sparkles className="w-12 h-12 text-blue-500 mx-auto mb-4" />
                <p className="text-gray-400 mb-4">
                  I can help you edit your video with natural language
                </p>
                <div className="space-y-2 text-sm">
                  <div className="text-gray-500">Try commands like:</div>
                  <div className="space-y-1">
                    <div className="text-gray-400">• "Remove all filler words"</div>
                    <div className="text-gray-400">• "Find where they mention pricing"</div>
                    <div className="text-gray-400">• "Create a 60-second highlight"</div>
                    <div className="text-gray-400">• "Export for TikTok"</div>
                  </div>
                </div>
              </div>
            ) : (
              <div className="space-y-3">
                {messages.map((message) => (
                  <div
                    key={message.id}
                    className={`${
                      message.type === 'user' 
                        ? 'ml-auto bg-blue-600 text-white' 
                        : message.type === 'system'
                        ? 'mx-auto bg-green-900/50 text-green-400 border border-green-700'
                        : 'mr-auto bg-gray-800 text-gray-100'
                    } px-3 py-2 rounded-lg max-w-[85%] text-sm`}
                  >
                    {message.content}
                  </div>
                ))}
                {isProcessingCommand && (
                  <div className="mr-auto bg-gray-800 text-gray-100 px-3 py-2 rounded-lg max-w-[85%] text-sm flex items-center gap-2">
                    <Loader2 className="w-3 h-3 animate-spin" />
                    Processing...
                  </div>
                )}
                <div ref={messagesEndRef} />
              </div>
            )}
          </div>

          {/* Input Area */}
          <form onSubmit={handleSubmit} className="p-4 border-t border-gray-800">
            <div className="flex gap-2">
              <input
                type="text"
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder="Ask AI to edit your video..."
                disabled={isProcessingCommand}
                className="flex-1 px-3 py-2 bg-gray-800 text-white rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 placeholder-gray-500 text-sm"
              />
              <button
                type="submit"
                disabled={!prompt.trim() || isProcessingCommand}
                className="px-3 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                {isProcessingCommand ? (
                  <Loader2 className="w-5 h-5 animate-spin" />
                ) : (
                  <Send className="w-5 h-5" />
                )}
              </button>
            </div>
          </form>
        </div>
      </div>
    </MainLayout>
  );
}