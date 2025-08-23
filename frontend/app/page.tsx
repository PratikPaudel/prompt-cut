'use client';

import { MainLayout } from '@/components/layout/MainLayout';
import { VideoPlayer } from '@/components/video/VideoPlayer';
import { useChat } from '@/hooks/useChat';
import { apiService } from '@/services/api';
import { useChatStore } from '@/stores/chatStore';
import { useVideoStore } from '@/stores/videoStore';
import {
  Film,
  Loader2,
  Maximize2,
  Pause,
  Play,
  Plus,
  SkipBack,
  SkipForward,
  Upload,
  Volume2
} from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import toast from 'react-hot-toast';

export default function Home() {
  const { currentVideo, isPlaying, currentTime, duration, play, pause, seekTo, setCurrentVideo } = useVideoStore();
  const { messages, addMessage, isProcessingCommand } = useChatStore();
  const { processCommand, isSearching, isCreatingCompilation } = useChat();
  const [prompt, setPrompt] = useState('');
  const [isDragging, setIsDragging] = useState(false);
  const [isDraggingPlayhead, setIsDraggingPlayhead] = useState(false);
  const [timelineHoverX, setTimelineHoverX] = useState<number | null>(null);
  const [isUploading, setIsUploading] = useState(false);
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
    console.log('🚀 Main page handleSubmit triggered!');
    console.log('🚀 Prompt:', prompt);
    console.log('🚀 Current video:', currentVideo?.id);
    console.log('🚀 Is processing:', isProcessingCommand);

    e.preventDefault();
    if (!prompt.trim() || isProcessingCommand) {
      console.log('🚀 Early return - no prompt or already processing');
      return;
    }

    if (!currentVideo) {
      console.log('🚀 No current video, showing error');
      toast.error('Please upload a video first before using AI commands.');
      return;
    }

    const userPrompt = prompt.trim();
    console.log('🚀 Processing user prompt:', userPrompt);
    setPrompt('');

    try {
      console.log('🚀 Calling processCommand from useChat hook...');
      await processCommand(userPrompt);
      console.log('🚀 processCommand completed successfully');
    } catch (error: unknown) {
      console.error('🚀 processCommand failed:', error);
      const errorMessage = error instanceof Error ? error.message : 'Failed to process command. Please try again.';
      toast.error(errorMessage);
    }
  };

  const handleFileSelect = async (file: File) => {
    if (!file.type.startsWith('video/')) {
      toast.error('Please select a valid video file');
      return;
    }

    setIsUploading(true);

    try {
      console.log('Starting upload for file:', file.name);

      // Call the API service to upload the video
      const response = await apiService.uploadVideo(file, (progress) => {
        console.log('Upload progress:', progress);
      });

      console.log('Upload response from backend:', response);

      // Create video object from backend response
      const backendBase = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
      const fileUrl = response.file_url ? `${backendBase}${response.file_url}` : '';
      const video = {
        id: response.video_id,
        filename: response.filename,
        url: fileUrl,
        duration: response.duration || 0,
        transcriptStatus: response.transcription_status as 'pending' | 'processing' | 'complete' | 'error',
        createdAt: new Date(),
        updatedAt: new Date()
      };

      // Update the video store with the uploaded video
      setCurrentVideo(video);

      toast.success('Video uploaded successfully! Transcription started.');

      // Add a system message about the upload
      addMessage({
        type: 'system',
        content: `✅ Uploaded "${file.name}" (${(file.size / 1024 / 1024).toFixed(1)}MB). Transcription in progress...`
      });

    } catch (error: unknown) {
      console.error('Upload failed:', error);
      const errorMessage = error instanceof Error ? error.message : 'Unknown error';
      toast.error(errorMessage || 'Failed to upload video. Please try again.');

      addMessage({
        type: 'error',
        content: `❌ Failed to upload "${file.name}": ${errorMessage || 'Unknown error'}`
      });
    } finally {
      setIsUploading(false);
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
                  disabled={isUploading}
                  className="px-4 py-2 bg-gradient-to-br from-gray-600 to-gray-700 text-white rounded-lg hover:from-gray-500 hover:to-gray-600 disabled:opacity-50 disabled:cursor-not-allowed transition-all shadow-lg inline-flex items-center gap-2"
                >
                  {isUploading ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Uploading...
                    </>
                  ) : (
                    <>
                      <Upload className="w-4 h-4" />
                      Choose Video
                    </>
                  )}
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
                  disabled={isUploading}
                />
              </div>
            )}

            {/* Video Controls Overlay */}
            {currentVideo && (
              <div className="absolute bottom-4 left-4 right-4 bg-gradient-to-r from-gray-900/95 to-gray-800/95 backdrop-blur-md rounded-lg p-3 shadow-2xl border border-gray-700">
                <div className="flex items-center gap-3">
                  <button
                    onClick={() => isPlaying ? pause() : play()}
                    className="text-white hover:text-gray-400 transition-colors"
                  >
                    {isPlaying ? <Pause className="w-5 h-5" /> : <Play className="w-5 h-5" />}
                  </button>
                  <button
                    onClick={() => seekTo(Math.max(0, currentTime - 10))}
                    className="text-white hover:text-gray-400 transition-colors"
                  >
                    <SkipBack className="w-5 h-5" />
                  </button>
                  <button
                    onClick={() => seekTo(Math.min(duration, currentTime + 10))}
                    className="text-white hover:text-gray-400 transition-colors"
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
                        className="absolute top-0 left-0 h-full bg-gray-500 rounded-full pointer-events-none"
                        style={{ width: duration > 0 ? `${(currentTime / duration) * 100}%` : '0%' }}
                      />
                    </div>
                    <span className="text-xs text-gray-400">{formatTime(duration)}</span>
                  </div>
                  <button className="text-white hover:text-gray-400 transition-colors">
                    <Volume2 className="w-5 h-5" />
                  </button>
                  <button className="text-white hover:text-gray-400 transition-colors">
                    <Maximize2 className="w-5 h-5" />
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* Timeline Track Editor */}
          <div className="h-48 bg-gradient-to-b from-gray-900 to-gray-950 border-t border-gray-800 p-4">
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
                  <div className="absolute inset-0 bg-gradient-to-r from-gray-600/20 to-gray-500/20" />

                  {/* Hover indicator */}
                  {timelineHoverX !== null && !isDraggingPlayhead && (
                    <div
                      className="absolute top-0 bottom-0 w-0.5 bg-gray-500 opacity-50 pointer-events-none"
                      style={{ left: `${timelineHoverX}px` }}
                    />
                  )}

                  {/* Playhead */}
                  <div
                    className={`absolute top-0 bottom-0 w-1 pointer-events-none z-10 transition-none ${isDraggingPlayhead ? 'bg-red-600' : 'bg-red-500'
                      }`}
                    style={{
                      left: duration > 0 ? `${(currentTime / duration) * 100}%` : '0%',
                      transform: 'translateX(-50%)'
                    }}
                  >
                    <div className={`absolute -top-1 left-1/2 transform -translate-x-1/2 w-3 h-3 rotate-45 ${isDraggingPlayhead ? 'bg-red-600 scale-125' : 'bg-red-500'
                      } transition-transform`} />
                  </div>

                  {/* Waveform visualization placeholder */}
                  <div className="absolute inset-x-0 top-1/2 transform -translate-y-1/2 h-12 flex items-end gap-0.5 px-2">
                    {Array.from({ length: 50 }).map((_, i) => (
                      <div
                        key={i}
                        className="flex-1 bg-gray-500/30 rounded-t"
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
        <div className="w-[400px] flex flex-col border-l border-gray-800 bg-gradient-to-b from-gray-900 to-gray-950">
          {/* Header */}
          <div className="p-4 border-b border-gray-800 bg-gradient-to-r from-gray-800 to-gray-850">
            <h2 className="text-lg font-semibold text-white">
              Prompt-Cut
            </h2>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 bg-gray-900/50">
            {messages.length === 0 ? (
              <div className="text-center py-8">
                <p className="text-gray-400 mb-4">
                  I can help you edit your video with natural language
                </p>
                <div className="space-y-2 text-sm">
                  <div className="text-gray-500">Try commands like:</div>
                  <div className="space-y-1">
                    <div className="text-gray-400">• &quot;Remove all filler words&quot;</div>
                    <div className="text-gray-400">• &quot;Find where they mention pricing&quot;</div>
                    <div className="text-gray-400">• &quot;Create a 60-second highlight&quot;</div>
                    <div className="text-gray-400">• &quot;Export for TikTok&quot;</div>
                  </div>
                </div>
              </div>
            ) : (
              <div className="space-y-3">
                {messages.map((message) => (
                  <div
                    key={message.id}
                    className={`${message.type === 'user'
                      ? 'ml-auto bg-gradient-to-br from-gray-600 to-gray-650 text-white shadow-md'
                      : message.type === 'system'
                        ? 'mx-auto bg-green-900/50 text-green-400 border border-green-700'
                        : 'mr-auto bg-gradient-to-br from-gray-700 to-gray-750 text-gray-100 shadow-md'
                      } px-3 py-2 rounded-lg max-w-[85%] text-sm`}
                  >
                    {message.content}
                  </div>
                ))}
                {isProcessingCommand && (
                  <div className="mr-auto bg-gradient-to-br from-gray-700 to-gray-750 text-gray-100 px-3 py-2 rounded-lg max-w-[85%] text-sm flex items-center gap-2 shadow-md">
                    <Loader2 className="w-3 h-3 animate-spin" />
                    Processing...
                  </div>
                )}
                <div ref={messagesEndRef} />
              </div>
            )}
          </div>

          {/* Input Area */}
          <form onSubmit={handleSubmit} className="p-4">
            <div className="relative">
              <input
                type="text"
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder="Ask AI to edit your video..."
                disabled={isProcessingCommand}
                className="w-full px-6 py-4 pr-14 bg-gradient-to-r from-gray-700 to-gray-750 text-white rounded-full focus:outline-none focus:ring-2 focus:ring-gray-500 disabled:opacity-50 placeholder-gray-400 text-base shadow-lg border border-gray-600"
              />
              <button
                type="submit"
                disabled={!currentVideo || !prompt.trim() || isProcessingCommand || isSearching || isCreatingCompilation}
                onClick={() => {
                  console.log('🔘 Main page send button clicked!');
                  console.log('🔘 Current video:', currentVideo?.id);
                  console.log('🔘 Prompt:', prompt);
                  console.log('🔘 Is processing:', isProcessingCommand);
                  console.log('🔘 Is searching:', isSearching);
                }}
                className="absolute right-2 top-1/2 -translate-y-1/2 p-2 bg-gradient-to-br from-gray-600 to-gray-700 hover:from-gray-500 hover:to-gray-600 rounded-full text-gray-200 hover:text-white disabled:opacity-50 disabled:cursor-not-allowed transition-all shadow-inner"
              >
                {(isProcessingCommand || isSearching || isCreatingCompilation) ? (
                  <Loader2 className="w-5 h-5 animate-spin" />
                ) : (
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 11l5-5m0 0l5 5m-5-5v12" />
                  </svg>
                )}
              </button>
            </div>
          </form>
        </div>
      </div>
    </MainLayout>
  );
}