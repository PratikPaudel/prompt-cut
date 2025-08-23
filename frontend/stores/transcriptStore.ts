import { create } from 'zustand';
import { TranscriptWord, SearchResult, TextSelection, FillerSegment } from '@/types/transcript';

interface TranscriptState {
  transcript: TranscriptWord[];
  isTranscribing: boolean;
  transcriptionProgress: number;
  searchQuery: string;
  searchResults: SearchResult[];
  currentSearchIndex: number;
  selectedWords: TranscriptWord[];
  selectedRange: { start: number; end: number } | null;
  fillerSegments: FillerSegment[];
  currentWord: TranscriptWord | null;
  
  // Actions
  setTranscript: (transcript: TranscriptWord[]) => void;
  updateTranscriptionProgress: (progress: number) => void;
  searchTranscript: (query: string) => void;
  setSearchResults: (results: SearchResult[]) => void;
  selectWordRange: (start: TranscriptWord, end: TranscriptWord) => void;
  clearSelection: () => void;
  setCurrentWord: (word: TranscriptWord | null) => void;
  getCurrentWord: (time: number) => TranscriptWord | null;
  getWordsInRange: (start: number, end: number) => TranscriptWord[];
  setFillerSegments: (segments: FillerSegment[]) => void;
  navigateSearchResult: (direction: 'next' | 'prev') => void;
  clearSearch: () => void;
}

export const useTranscriptStore = create<TranscriptState>((set, get) => ({
  // Initial state
  transcript: [],
  isTranscribing: false,
  transcriptionProgress: 0,
  searchQuery: '',
  searchResults: [],
  currentSearchIndex: -1,
  selectedWords: [],
  selectedRange: null,
  fillerSegments: [],
  currentWord: null,

  // Actions
  setTranscript: (transcript) => set({ 
    transcript,
    isTranscribing: false,
    transcriptionProgress: 100
  }),

  updateTranscriptionProgress: (progress) => set({ 
    transcriptionProgress: progress,
    isTranscribing: progress < 100 && progress > 0
  }),

  searchTranscript: (query) => set({ searchQuery: query }),

  setSearchResults: (results) => set({ 
    searchResults: results,
    currentSearchIndex: results.length > 0 ? 0 : -1
  }),

  selectWordRange: (start, end) => {
    const state = get();
    const startIdx = state.transcript.findIndex(w => w.id === start.id);
    const endIdx = state.transcript.findIndex(w => w.id === end.id);
    
    if (startIdx === -1 || endIdx === -1) return;
    
    const [minIdx, maxIdx] = startIdx < endIdx ? [startIdx, endIdx] : [endIdx, startIdx];
    const selectedWords = state.transcript.slice(minIdx, maxIdx + 1);
    
    set({
      selectedWords,
      selectedRange: { 
        start: selectedWords[0].start, 
        end: selectedWords[selectedWords.length - 1].end 
      }
    });
  },

  clearSelection: () => set({ 
    selectedWords: [], 
    selectedRange: null 
  }),

  setCurrentWord: (word) => set({ currentWord: word }),

  getCurrentWord: (time) => {
    const transcript = get().transcript;
    const word = transcript.find(w => time >= w.start && time <= w.end);
    set({ currentWord: word || null });
    return word || null;
  },

  getWordsInRange: (start, end) => {
    const transcript = get().transcript;
    return transcript.filter(w => 
      (w.start >= start && w.start <= end) || 
      (w.end >= start && w.end <= end) ||
      (w.start <= start && w.end >= end)
    );
  },

  setFillerSegments: (segments) => set({ fillerSegments: segments }),

  navigateSearchResult: (direction) => set((state) => {
    if (state.searchResults.length === 0) return state;
    
    let newIndex = state.currentSearchIndex;
    if (direction === 'next') {
      newIndex = (state.currentSearchIndex + 1) % state.searchResults.length;
    } else {
      newIndex = state.currentSearchIndex - 1;
      if (newIndex < 0) newIndex = state.searchResults.length - 1;
    }
    
    return { currentSearchIndex: newIndex };
  }),

  clearSearch: () => set({ 
    searchQuery: '', 
    searchResults: [], 
    currentSearchIndex: -1 
  })
}));