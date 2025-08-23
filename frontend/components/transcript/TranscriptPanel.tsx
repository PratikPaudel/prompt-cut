'use client';

import React, { useEffect, useRef, useState, useCallback } from 'react';
import { useTranscriptStore } from '@/stores/transcriptStore';
import { useVideoStore } from '@/stores/videoStore';
import { TranscriptWord, TextSelection } from '@/types/transcript';
import { Search, X } from 'lucide-react';

export const TranscriptPanel: React.FC = () => {
  const containerRef = useRef<HTMLDivElement>(null);
  const [isSelecting, setIsSelecting] = useState(false);
  const [searchInput, setSearchInput] = useState('');
  
  const {
    transcript,
    currentWord,
    searchResults,
    currentSearchIndex,
    selectedWords,
    searchTranscript,
    setSearchResults,
    selectWordRange,
    clearSelection,
    navigateSearchResult,
    clearSearch
  } = useTranscriptStore();
  
  const { seekTo } = useVideoStore();

  // Auto-scroll to current word
  useEffect(() => {
    if (currentWord && containerRef.current) {
      const wordElement = document.getElementById(`word-${currentWord.id}`);
      if (wordElement) {
        const container = containerRef.current;
        const wordTop = wordElement.offsetTop;
        const wordBottom = wordTop + wordElement.offsetHeight;
        const containerTop = container.scrollTop;
        const containerBottom = containerTop + container.clientHeight;
        
        if (wordTop < containerTop || wordBottom > containerBottom) {
          wordElement.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
      }
    }
  }, [currentWord]);

  // Handle word click
  const handleWordClick = useCallback((word: TranscriptWord) => {
    if (!isSelecting) {
      seekTo(word.start);
    }
  }, [seekTo, isSelecting]);

  // Handle text selection
  const handleMouseUp = useCallback(() => {
    const selection = window.getSelection();
    if (selection && selection.rangeCount > 0 && selection.toString().trim()) {
      const range = selection.getRangeAt(0);
      const startElement = range.startContainer.parentElement;
      const endElement = range.endContainer.parentElement;
      
      if (startElement && endElement) {
        const startWordId = startElement.getAttribute('data-word-id');
        const endWordId = endElement.getAttribute('data-word-id');
        
        if (startWordId && endWordId) {
          const startWord = transcript.find(w => w.id === startWordId);
          const endWord = transcript.find(w => w.id === endWordId);
          
          if (startWord && endWord) {
            selectWordRange(startWord, endWord);
          }
        }
      }
    }
    setIsSelecting(false);
  }, [transcript, selectWordRange]);

  // Handle search
  const handleSearch = useCallback((query: string) => {
    setSearchInput(query);
    if (query.trim()) {
      searchTranscript(query);
      // Simple local search for demo
      const results = transcript
        .filter(word => word.word.toLowerCase().includes(query.toLowerCase()))
        .map((word, index) => ({
          id: `result-${index}`,
          word,
          context: getWordContext(word, transcript),
          relevance: 1,
          timestamp: word.start
        }));
      setSearchResults(results);
    } else {
      clearSearch();
    }
  }, [transcript, searchTranscript, setSearchResults, clearSearch]);

  // Get context around a word
  const getWordContext = (word: TranscriptWord, allWords: TranscriptWord[]) => {
    const index = allWords.findIndex(w => w.id === word.id);
    const start = Math.max(0, index - 5);
    const end = Math.min(allWords.length, index + 6);
    return allWords.slice(start, end).map(w => w.word).join(' ');
  };

  // Navigate to search result
  useEffect(() => {
    if (searchResults.length > 0 && currentSearchIndex >= 0) {
      const result = searchResults[currentSearchIndex];
      seekTo(result.timestamp);
      const wordElement = document.getElementById(`word-${result.word.id}`);
      wordElement?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }, [currentSearchIndex, searchResults, seekTo]);

  // Handle context menu
  const handleContextMenu = useCallback((e: React.MouseEvent, word: TranscriptWord) => {
    e.preventDefault();
    // Could show a custom context menu here
  }, []);

  // Get word styling based on confidence
  const getWordStyle = (word: TranscriptWord) => {
    const isCurrentWord = currentWord?.id === word.id;
    const isSelected = selectedWords.some(w => w.id === word.id);
    const isSearchResult = searchResults.some(r => r.word.id === word.id);
    
    let className = 'cursor-pointer px-0.5 rounded transition-colors ';
    
    if (isCurrentWord) {
      className += 'bg-blue-600 text-white ';
    } else if (isSelected) {
      className += 'bg-yellow-500/30 ';
    } else if (isSearchResult) {
      className += 'bg-green-500/30 ';
    } else if (word.confidence > 0.9) {
      className += 'text-gray-100 hover:bg-gray-700 ';
    } else if (word.confidence > 0.7) {
      className += 'text-gray-300 hover:bg-gray-700 ';
    } else {
      className += 'text-gray-500 hover:bg-gray-700 ';
    }
    
    return className;
  };

  return (
    <div className="flex flex-col h-full bg-gray-900">
      {/* Search bar */}
      <div className="p-4 border-b border-gray-700">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-4 h-4" />
          <input
            type="text"
            value={searchInput}
            onChange={(e) => handleSearch(e.target.value)}
            placeholder="Search transcript..."
            className="w-full pl-10 pr-10 py-2 bg-gray-800 text-white rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          {searchInput && (
            <button
              onClick={() => {
                setSearchInput('');
                clearSearch();
              }}
              className="absolute right-3 top-1/2 transform -translate-y-1/2 text-gray-400 hover:text-white"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>
        
        {searchResults.length > 0 && (
          <div className="mt-2 flex items-center justify-between text-sm text-gray-400">
            <span>{searchResults.length} results</span>
            <div className="flex gap-2">
              <button
                onClick={() => navigateSearchResult('prev')}
                className="px-2 py-1 bg-gray-800 rounded hover:bg-gray-700"
              >
                ← Prev
              </button>
              <span>{currentSearchIndex + 1} / {searchResults.length}</span>
              <button
                onClick={() => navigateSearchResult('next')}
                className="px-2 py-1 bg-gray-800 rounded hover:bg-gray-700"
              >
                Next →
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Transcript content */}
      <div
        ref={containerRef}
        className="flex-1 overflow-y-auto p-4 text-base leading-relaxed"
        onMouseUp={handleMouseUp}
        onMouseDown={() => setIsSelecting(true)}
      >
        {transcript.length === 0 ? (
          <div className="text-center text-gray-500 mt-8">
            <p>No transcript available</p>
            <p className="text-sm mt-2">Upload a video to see its transcript here</p>
          </div>
        ) : (
          <div className="space-y-2">
            {transcript.map((word, index) => (
              <span
                key={word.id}
                id={`word-${word.id}`}
                data-word-id={word.id}
                className={getWordStyle(word)}
                onClick={() => handleWordClick(word)}
                onContextMenu={(e) => handleContextMenu(e, word)}
                title={`${word.start.toFixed(1)}s - Confidence: ${(word.confidence * 100).toFixed(0)}%`}
              >
                {word.word}
                {index < transcript.length - 1 && ' '}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* Selection actions */}
      {selectedWords.length > 0 && (
        <div className="p-3 border-t border-gray-700 bg-gray-800">
          <div className="flex items-center justify-between text-sm">
            <span className="text-gray-400">
              {selectedWords.length} words selected
            </span>
            <div className="flex gap-2">
              <button
                onClick={() => {
                  // Could trigger cut action here
                  clearSelection();
                }}
                className="px-3 py-1 bg-red-600 text-white rounded hover:bg-red-700"
              >
                Cut
              </button>
              <button
                onClick={clearSelection}
                className="px-3 py-1 bg-gray-700 text-white rounded hover:bg-gray-600"
              >
                Clear
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};