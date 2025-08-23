import { create } from 'zustand';

interface UIState {
  isSidebarOpen: boolean;
  isFullscreen: boolean;
  showTranscript: boolean;
  showChat: boolean;
  showTimeline: boolean;
  showGuidedTour: boolean;
  activePanel: 'transcript' | 'chat' | 'settings' | null;
  theme: 'dark' | 'light';
  
  // Actions
  toggleSidebar: () => void;
  toggleFullscreen: () => void;
  toggleTranscript: () => void;
  toggleChat: () => void;
  toggleTimeline: () => void;
  setActivePanel: (panel: 'transcript' | 'chat' | 'settings' | null) => void;
  setTheme: (theme: 'dark' | 'light') => void;
  setShowGuidedTour: (show: boolean) => void;
}

export const useUIStore = create<UIState>((set) => ({
  // Initial state
  isSidebarOpen: true,
  isFullscreen: false,
  showTranscript: true,
  showChat: true,
  showTimeline: true,
  showGuidedTour: false,
  activePanel: 'chat',
  theme: 'dark',

  // Actions
  toggleSidebar: () => set((state) => ({ 
    isSidebarOpen: !state.isSidebarOpen 
  })),

  toggleFullscreen: () => set((state) => ({ 
    isFullscreen: !state.isFullscreen 
  })),

  toggleTranscript: () => set((state) => ({ 
    showTranscript: !state.showTranscript 
  })),

  toggleChat: () => set((state) => ({ 
    showChat: !state.showChat 
  })),

  toggleTimeline: () => set((state) => ({ 
    showTimeline: !state.showTimeline 
  })),

  setActivePanel: (panel) => set({ activePanel: panel }),

  setTheme: (theme) => set({ theme }),

  setShowGuidedTour: (show) => set({ showGuidedTour: show })
}));