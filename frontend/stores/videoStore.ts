import { create } from 'zustand';
import { Video, EditAction, ExportOptions, EditMarker } from '@/types/video';

interface PlaybackState {
  isPlaying: boolean;
  currentTime: number;
  duration: number;
  volume: number;
  playbackRate: number;
}

interface VideoState extends PlaybackState {
  currentVideo: Video | null;
  videos: Video[];
  editHistory: EditAction[];
  editMarkers: EditMarker[];
  hasUnsavedChanges: boolean;
  isExporting: boolean;
  exportProgress: number;
  
  // Actions
  setCurrentVideo: (video: Video) => void;
  addVideo: (video: Video) => void;
  updatePlayback: (state: Partial<PlaybackState>) => void;
  addEdit: (edit: EditAction) => void;
  undoEdit: () => void;
  redoEdit: () => void;
  addEditMarker: (marker: EditMarker) => void;
  removeEditMarker: (markerId: string) => void;
  setExportProgress: (progress: number) => void;
  play: () => void;
  pause: () => void;
  seekTo: (time: number) => void;
  setVolume: (volume: number) => void;
  clearState: () => void;
}

export const useVideoStore = create<VideoState>((set, get) => ({
  // Initial state
  currentVideo: null,
  videos: [],
  isPlaying: false,
  currentTime: 0,
  duration: 0,
  volume: 1,
  playbackRate: 1,
  editHistory: [],
  editMarkers: [],
  hasUnsavedChanges: false,
  isExporting: false,
  exportProgress: 0,

  // Actions
  setCurrentVideo: (video) => set({ 
    currentVideo: video, 
    duration: video.duration,
    currentTime: 0,
    editHistory: [],
    editMarkers: [],
    hasUnsavedChanges: false
  }),

  addVideo: (video) => set((state) => ({ 
    videos: [...state.videos, video] 
  })),

  updatePlayback: (playbackUpdate) => set((state) => ({ 
    ...state, 
    ...playbackUpdate 
  })),

  addEdit: (edit) => set((state) => ({ 
    editHistory: [...state.editHistory, edit],
    hasUnsavedChanges: true
  })),

  undoEdit: () => set((state) => {
    if (state.editHistory.length === 0) return state;
    const newHistory = state.editHistory.slice(0, -1);
    return {
      editHistory: newHistory,
      hasUnsavedChanges: newHistory.length > 0
    };
  }),

  redoEdit: () => set((state) => state),

  addEditMarker: (marker) => set((state) => ({
    editMarkers: [...state.editMarkers, marker]
  })),

  removeEditMarker: (markerId) => set((state) => ({
    editMarkers: state.editMarkers.filter(m => m.id !== markerId)
  })),

  setExportProgress: (progress) => set({ 
    exportProgress: progress,
    isExporting: progress < 100 && progress > 0
  }),

  play: () => set({ isPlaying: true }),
  
  pause: () => set({ isPlaying: false }),
  
  seekTo: (time) => set({ currentTime: time }),
  
  setVolume: (volume) => set({ volume }),

  clearState: () => set({
    currentVideo: null,
    videos: [],
    isPlaying: false,
    currentTime: 0,
    duration: 0,
    volume: 1,
    playbackRate: 1,
    editHistory: [],
    editMarkers: [],
    hasUnsavedChanges: false,
    isExporting: false,
    exportProgress: 0,
  })
}));