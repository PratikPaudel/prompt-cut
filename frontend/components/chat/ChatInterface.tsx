'use client';

import { useChat } from '@/hooks/useChat';
import { useChatStore } from '@/stores/chatStore';
import { useTranscriptStore } from '@/stores/transcriptStore';
import { useVideoStore } from '@/stores/videoStore';
import { ChatMessage } from '@/types/chat';
import { Clock, Download, Loader2, Play, Send, Sparkles } from 'lucide-react';
import React, { useCallback, useEffect, useRef, useState } from 'react';
import toast from 'react-hot-toast';

export const ChatInterface: React.FC = () => {
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const [input, setInput] = useState('');

  const {
    messages,
    isProcessingCommand
  } = useChatStore();

  const { currentVideo } = useVideoStore();
  const { transcript } = useTranscriptStore();
  const { processCommand, isSearching } = useChat();

  // Debug current video state
  console.log('🎥 ChatInterface render - currentVideo:', currentVideo);
  console.log('🎥 Video ID:', currentVideo?.id);
  console.log('🎥 Transcript status:', currentVideo?.transcriptStatus);

  // Add a global test function for debugging
  useEffect(() => {
    (window as unknown as Record<string, unknown>).testSemanticSearch = async (query: string = 'technology') => {
      console.log('🧪 Testing semantic search with query:', query);
      console.log('🧪 Current video:', currentVideo);

      if (!currentVideo?.id) {
        console.error('🧪 No video loaded for testing');
        return;
      }

      try {
        console.log('🧪 Calling processCommand...');
        await processCommand(query);
        console.log('🧪 processCommand completed');
      } catch (error) {
        console.error('🧪 Test failed:', error);
      }
    };

    console.log('🧪 Added window.testSemanticSearch() function for debugging');
  }, [currentVideo, processCommand]);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Generate smart suggestions based on context
  useEffect(() => {
    // Suggestions logic would be handled by the store in a real app
  }, [currentVideo, transcript]);

  const handleSubmit = useCallback(async (e: React.FormEvent) => {
    console.log('🚀 FORM SUBMIT TRIGGERED!');
    console.log('🚀 Input value:', input);
    console.log('🚀 isProcessingCommand:', isProcessingCommand);
    console.log('🚀 isSearching:', isSearching);
    console.log('🚀 currentVideo:', currentVideo?.id);

    e.preventDefault();
    if (!input.trim() || isProcessingCommand || isSearching) {
      console.log('🚀 EARLY RETURN - conditions not met');
      return;
    }

    const userMessage = input.trim();
    console.log('💬 Chat submit:', userMessage, 'Current video:', currentVideo?.id);
    setInput('');

    // Use the real chat processing
    console.log('🚀 About to call processCommand...');
    await processCommand(userMessage);
    console.log('🚀 processCommand completed');
  }, [input, isProcessingCommand, isSearching, processCommand, currentVideo]);

  const handleSuggestionClick = (suggestion: string) => {
    setInput(suggestion);
    inputRef.current?.focus();
  };

  return (
    <div className="flex flex-col h-full bg-gray-900">
      {/* Header */}
      <div className="p-4 border-b border-gray-700">
        <h2 className="text-lg font-semibold text-white flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-blue-500" />
          AI Assistant
        </h2>
        <p className="text-sm text-gray-400 mt-1">
          Tell me what you&apos;d like to do with your video
        </p>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 ? (
          <div className="text-center py-8">
            <Sparkles className="w-12 h-12 text-blue-500 mx-auto mb-4" />
            <p className="text-gray-400 mb-4">
              I can help you edit your video with natural language commands
            </p>
            <div className="space-y-2">
              <p className="text-sm text-gray-500">Try commands like:</p>
              <div className="flex flex-wrap gap-2 justify-center mt-3">
                {[
                  'Find key moments',
                  'Remove silences',
                  'Add captions',
                  'Create highlights'
                ].map((suggestion) => (
                  <button
                    key={suggestion}
                    onClick={() => handleSuggestionClick(suggestion)}
                    className="px-3 py-1 bg-gray-800 text-gray-300 rounded-full text-sm hover:bg-gray-700 transition-colors"
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          </div>
        ) : (
          <>
            {messages.map((message) => (
              <MessageBubble key={message.id} message={message} />
            ))}
            {isProcessingCommand && (
              <div className="flex items-center gap-2 text-gray-400">
                <Loader2 className="w-4 h-4 animate-spin" />
                <span className="text-sm">Processing...</span>
              </div>
            )}
            <div ref={messagesEndRef} />
          </>
        )}
      </div>

      {/* Input */}
      <form onSubmit={handleSubmit} className="p-4 border-t border-gray-700">
        <div className="flex gap-2">
          <input
            ref={inputRef}
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={currentVideo ? "What would you like to do?" : "Upload a video to get started"}
            disabled={!currentVideo || isProcessingCommand}
            className="flex-1 px-4 py-2 bg-gray-800 text-white rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
          />
          <button
            type="submit"
            disabled={!currentVideo || !input.trim() || isProcessingCommand}
            onClick={async () => {
              console.log('🔘 BUTTON CLICKED!');
              console.log('🔘 Button disabled?', !currentVideo || !input.trim() || isProcessingCommand);
              console.log('🔘 currentVideo exists?', !!currentVideo);
              console.log('🔘 input has content?', !!input.trim());
              console.log('🔘 isProcessingCommand?', isProcessingCommand);

              // Force trigger the search if conditions are met
              if (currentVideo && input.trim() && !isProcessingCommand) {
                console.log('🔘 Force triggering handleSubmit...');
                // Don't prevent default here since we want the form to submit naturally
              }
            }}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {isProcessingCommand ? (
              <Loader2 className="w-5 h-5 animate-spin" />
            ) : (
              <Send className="w-5 h-5" />
            )}
          </button>

          {/* Temporary test button for debugging */}
          <button
            type="button"
            onClick={async () => {
              console.log('🧪 TEST BUTTON CLICKED!');
              const testQuery = input.trim() || 'technology';
              console.log('🧪 Testing with query:', testQuery);
              try {
                await processCommand(testQuery);
                console.log('🧪 Test completed successfully');
              } catch (error) {
                console.error('🧪 Test failed:', error);
              }
            }}
            disabled={!currentVideo || isProcessingCommand}
            className="px-3 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors text-sm"
          >
            Test
          </button>
        </div>
      </form>
    </div>
  );
};

const MessageBubble: React.FC<{ message: ChatMessage }> = ({ message }) => {
  const { seekTo, setCurrentVideo } = useVideoStore();
  const { processCommand } = useChat();

  const getMessageStyle = () => {
    switch (message.type) {
      case 'user':
        return 'ml-auto bg-blue-600 text-white';
      case 'assistant':
        return 'mr-auto bg-gray-700 text-gray-100';
      case 'system':
        return 'mx-auto bg-green-900/50 text-green-400 border border-green-700';
      case 'error':
        return 'mx-auto bg-red-900/50 text-red-400 border border-red-700';
      default:
        return 'bg-gray-700 text-gray-100';
    }
  };

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const handleSeekTo = (timestamp: number) => {
    seekTo(timestamp);
  };

  const handleDownload = (url: string, filename: string) => {
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  // Check message types
  const isSemanticSearch = (message.result as unknown as { action?: string })?.action === 'semantic_search';
  const isCompilationPrompt = (message.result as unknown as { action?: string })?.action === 'compilation_prompt';
  const isVideoCompilation = (message.result as unknown as { action?: string })?.action === 'video_compilation';
  const searchData = (message.result as unknown as { data?: Record<string, unknown> })?.data;
  const compilationData = (message.result as unknown as { data?: Record<string, unknown> })?.data;

  // Debug logging
  if (isSemanticSearch) {
    console.log('🎬 Semantic search message detected:', {
      isSemanticSearch,
      searchData,
      compilation_url: searchData?.compilation_url,
      compilation_info: searchData?.compilation_info
    });
  }

  return (
    <div className={`flex ${message.type === 'user' ? 'justify-end' : message.type === 'system' || message.type === 'error' ? 'justify-center' : 'justify-start'}`}>
      <div className={`max-w-xs lg:max-w-md px-4 py-2 rounded-lg ${getMessageStyle()}`}>
        <p className="text-sm whitespace-pre-wrap" dangerouslySetInnerHTML={{ __html: message.content }}></p>

        {/* Compilation Prompt Buttons */}
        {isCompilationPrompt && compilationData && (
          <div className="mt-3 space-y-2">
            <div className="flex gap-2">
              <button
                onClick={() => {
                  // Simulate user typing "yes"
                  processCommand('yes');
                }}
                className="flex-1 px-4 py-2 bg-green-600 hover:bg-green-700 rounded-lg text-sm font-medium transition-colors"
              >
                ✅ Yes, create highlight reel
              </button>
              <button
                onClick={() => {
                  // Simulate user typing "no"
                  processCommand('no');
                }}
                className="flex-1 px-4 py-2 bg-gray-600 hover:bg-gray-700 rounded-lg text-sm font-medium transition-colors"
              >
                ❌ No, just show results
              </button>
            </div>
            <div className="text-xs text-gray-400 text-center">
              Found {(compilationData as { results?: Array<unknown> })?.results?.length || 0} segments for &quot;{(compilationData as { query?: string })?.query}&quot;
            </div>
          </div>
        )}

        {/* Semantic Search Results */}
        {isSemanticSearch && searchData && (
          <div className="mt-3 space-y-2">
            <div className="text-xs font-semibold text-blue-300 mb-2">
              🔍 Search Results ({(searchData as { total_results?: number })?.total_results || 0} matches)
            </div>

            {(searchData as { results?: Array<Record<string, unknown>> })?.results?.map((result: Record<string, unknown>, index: number) => (
              <div key={index} className="bg-gray-800 rounded-lg p-3 border border-gray-600">
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center space-x-2">
                    <Clock className="w-4 h-4 text-gray-400" />
                    <span className="text-sm font-mono text-blue-300">
                      {formatTime((result as { start_time?: number }).start_time || 0)} - {formatTime((result as { end_time?: number }).end_time || 0)}
                    </span>
                    <span className="text-xs bg-blue-600 px-2 py-1 rounded">
                      {Math.round(((result as { similarity?: number }).similarity || 0) * 100)}% match
                    </span>
                  </div>
                  <button
                    onClick={() => handleSeekTo((result as { start_time?: number }).start_time || 0)}
                    className="flex items-center space-x-1 px-2 py-1 bg-blue-600 hover:bg-blue-700 rounded text-xs transition-colors"
                  >
                    <Play className="w-3 h-3" />
                    <span>Jump</span>
                  </button>
                </div>
                <p className="text-xs text-gray-300 leading-relaxed">
                  {(result as { text?: string }).text || ''}
                </p>
              </div>
            ))}

            {/* Video Compilation */}
            {(searchData as { compilation_url?: string }).compilation_url && (
              <div className="mt-3 bg-purple-900/50 border border-purple-600 rounded-lg p-3 overflow-hidden">
                <div className="flex items-center justify-between gap-2">
                  <div className="min-w-0 max-w-[60%]">
                    <div className="text-sm font-semibold text-purple-300 mb-1">
                      🎬 Now Playing in Video Player
                    </div>
                    <div className="text-xs text-purple-200 truncate">
                      {(searchData as { compilation_info?: { total_segments?: number; total_duration?: number } }).compilation_info?.total_segments} segments • {Math.round((searchData as { compilation_info?: { total_segments?: number; total_duration?: number } }).compilation_info?.total_duration || 0)}s total
                    </div>
                    <a 
                      href={`http://localhost:8000${(searchData as { compilation_url?: string }).compilation_url}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs text-blue-400 hover:text-blue-300 mt-1 inline-block underline truncate max-w-full"
                      title={`http://localhost:8000${(searchData as { compilation_url?: string }).compilation_url}`}
                    >
                      View compilation
                    </a>
                  </div>
                  <div className="flex flex-col sm:flex-row items-stretch sm:items-center space-y-2 sm:space-y-0 sm:space-x-2 flex-shrink-0">
                    <button
                      onClick={() => {
                        const compilationUrl = `http://localhost:8000${(searchData as { compilation_url?: string }).compilation_url}`;
                        navigator.clipboard.writeText(compilationUrl);
                        toast.success('📋 Video URL copied to clipboard!');
                      }}
                      className="flex items-center justify-center space-x-1 px-3 py-2 bg-gray-600 hover:bg-gray-700 rounded text-sm transition-colors"
                      title="Copy video URL to clipboard"
                    >
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                      </svg>
                      <span>Copy URL</span>
                    </button>
                    <button
                      onClick={() => handleDownload(
                        `http://localhost:8000${(searchData as { compilation_url?: string }).compilation_url}`,
                        `${(searchData as { query?: string }).query}_highlights.mp4`
                      )}
                      className="flex items-center justify-center space-x-1 px-3 py-2 bg-green-600 hover:bg-green-700 rounded text-sm font-medium transition-colors"
                      title="Download compilation video"
                    >
                      <Download className="w-4 h-4" />
                      <span>Download Video</span>
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Video Compilation Results */}
        {isVideoCompilation && compilationData && (
          <div className="mt-3 bg-purple-900/50 border border-purple-600 rounded-lg p-3">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-sm font-semibold text-purple-300 mb-1">
                  🎬 Highlight Reel Ready
                </div>
                <div className="text-xs text-purple-200">
                  Query: &quot;{(compilationData as { query?: string })?.query}&quot; •
                  {(compilationData as { compilation_info?: { total_segments?: number; total_duration?: number } })?.compilation_info?.total_segments} segments •
                  {Math.round((compilationData as { compilation_info?: { total_segments?: number; total_duration?: number } })?.compilation_info?.total_duration || 0)}s total
                </div>
              </div>
              <div className="flex items-center space-x-2">
                <button
                  onClick={() => {
                    const compilationUrl = `http://localhost:8000${(compilationData as { url?: string })?.url}`;
                    // Load compilation in the main video player
                    setCurrentVideo({
                      id: `compilation-${Date.now()}`,
                      filename: `${(compilationData as { query?: string })?.query}_highlights.mp4`,
                      url: compilationUrl,
                      duration: Math.round((compilationData as { compilation_info?: { total_duration?: number } })?.compilation_info?.total_duration || 0),
                      transcriptStatus: 'complete',
                      createdAt: new Date(),
                      updatedAt: new Date()
                    });
                  }}
                  className="flex items-center space-x-1 px-3 py-2 bg-green-600 hover:bg-green-700 rounded text-sm transition-colors"
                >
                  <Play className="w-4 h-4" />
                  <span>Load in Player</span>
                </button>
                <button
                  onClick={() => handleDownload(
                    `http://localhost:8000${(compilationData as { url?: string })?.url}`,
                    `${(compilationData as { query?: string })?.query}_highlights.mp4`
                  )}
                  className="flex items-center space-x-1 px-3 py-2 bg-purple-600 hover:bg-purple-700 rounded text-sm transition-colors"
                >
                  <Download className="w-4 h-4" />
                  <span>Download</span>
                </button>
              </div>
            </div>
          </div>
        )}

        {message.command && (
          <div className="mt-2 pt-2 border-t border-gray-600">
            <p className="text-xs opacity-75">
              Command: {message.command.commandType}
            </p>
          </div>
        )}
      </div>
    </div>
  );
};