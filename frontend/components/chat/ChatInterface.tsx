'use client';

import { useChat } from '@/hooks/useChat';
import { useChatStore } from '@/stores/chatStore';
import { useTranscriptStore } from '@/stores/transcriptStore';
import { useVideoStore } from '@/stores/videoStore';
import { ChatMessage } from '@/types/chat';
import { Clock, Download, Loader2, Play, Send, Sparkles } from 'lucide-react';
import React, { useCallback, useEffect, useRef, useState } from 'react';

export const ChatInterface: React.FC = () => {
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const [input, setInput] = useState('');

  const {
    messages,
    isProcessingCommand,
    suggestions,
    addMessage,
    setProcessingCommand
  } = useChatStore();

  const { currentVideo } = useVideoStore();
  const { transcript } = useTranscriptStore();
  const { processCommand, isSearching } = useChat();

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Generate smart suggestions based on context
  useEffect(() => {
    const generateSuggestions = () => {
      const suggestions: string[] = [];

      if (!currentVideo) {
        suggestions.push('Upload a video to get started');
      } else {
        if (!transcript.length) {
          suggestions.push('Generate transcript for this video');
        } else {
          suggestions.push(
            'Find where they talk about...',
            'Remove all filler words',
            'Create a 60-second highlight',
            'Add captions to the video',
            'Export for TikTok'
          );
        }
      }

      return suggestions;
    };

    // Update suggestions when context changes
    const newSuggestions = generateSuggestions();
    // Store would handle this in a real app
  }, [currentVideo, transcript]);

  const handleSubmit = useCallback(async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isProcessingCommand || isSearching) return;

    const userMessage = input.trim();
    setInput('');

    // Use the real chat processing
    await processCommand(userMessage);
  }, [input, isProcessingCommand, isSearching, processCommand]);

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
          Tell me what you'd like to do with your video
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
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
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
  );
};

const MessageBubble: React.FC<{ message: ChatMessage }> = ({ message }) => {
  const { seekTo } = useVideoStore();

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

  // Check if this is a semantic search result
  const isSemanticSearch = (message.result as any)?.action === 'semantic_search';
  const searchData = (message.result as any)?.data;

  return (
    <div className={`flex ${message.type === 'user' ? 'justify-end' : message.type === 'system' || message.type === 'error' ? 'justify-center' : 'justify-start'}`}>
      <div className={`max-w-xs lg:max-w-md px-4 py-2 rounded-lg ${getMessageStyle()}`}>
        <p className="text-sm whitespace-pre-wrap">{message.content}</p>

        {/* Semantic Search Results */}
        {isSemanticSearch && searchData && (
          <div className="mt-3 space-y-2">
            <div className="text-xs font-semibold text-blue-300 mb-2">
              🔍 Search Results ({searchData.total_results} matches)
            </div>

            {searchData.results?.map((result: any, index: number) => (
              <div key={index} className="bg-gray-800 rounded-lg p-3 border border-gray-600">
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center space-x-2">
                    <Clock className="w-4 h-4 text-gray-400" />
                    <span className="text-sm font-mono text-blue-300">
                      {formatTime(result.start_time)} - {formatTime(result.end_time)}
                    </span>
                    <span className="text-xs bg-blue-600 px-2 py-1 rounded">
                      {Math.round(result.similarity * 100)}% match
                    </span>
                  </div>
                  <button
                    onClick={() => handleSeekTo(result.start_time)}
                    className="flex items-center space-x-1 px-2 py-1 bg-blue-600 hover:bg-blue-700 rounded text-xs transition-colors"
                  >
                    <Play className="w-3 h-3" />
                    <span>Jump</span>
                  </button>
                </div>
                <p className="text-xs text-gray-300 leading-relaxed">
                  {result.text}
                </p>
              </div>
            ))}

            {/* Video Compilation */}
            {searchData.compilation_url && (
              <div className="mt-3 bg-purple-900/50 border border-purple-600 rounded-lg p-3">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="text-sm font-semibold text-purple-300 mb-1">
                      🎬 Highlight Reel Created
                    </div>
                    <div className="text-xs text-purple-200">
                      {searchData.compilation_info?.total_segments} segments • {Math.round(searchData.compilation_info?.total_duration || 0)}s total
                    </div>
                  </div>
                  <button
                    onClick={() => handleDownload(
                      `http://localhost:8000${searchData.compilation_url}`,
                      `${searchData.query}_highlights.mp4`
                    )}
                    className="flex items-center space-x-1 px-3 py-2 bg-purple-600 hover:bg-purple-700 rounded text-sm transition-colors"
                  >
                    <Download className="w-4 h-4" />
                    <span>Download</span>
                  </button>
                </div>
              </div>
            )}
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