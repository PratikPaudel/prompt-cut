import { create } from 'zustand';
import { ChatMessage, ParsedCommand, CommandResult } from '@/types/chat';

interface ChatState {
  messages: ChatMessage[];
  isProcessingCommand: boolean;
  commandHistory: ParsedCommand[];
  lastCommand: ParsedCommand | null;
  suggestions: string[];
  
  // Actions
  addMessage: (message: Omit<ChatMessage, 'id' | 'timestamp'>) => void;
  updateMessage: (messageId: string, updates: Partial<ChatMessage>) => void;
  deleteMessage: (messageId: string) => void;
  setProcessingCommand: (isProcessing: boolean) => void;
  addToHistory: (command: ParsedCommand) => void;
  setSuggestions: (suggestions: string[]) => void;
  clearHistory: () => void;
  clearMessages: () => void;
}

export const useChatStore = create<ChatState>((set, get) => ({
  // Initial state
  messages: [],
  isProcessingCommand: false,
  commandHistory: [],
  lastCommand: null,
  suggestions: [],

  // Actions
  addMessage: (message) => {
    const newMessage: ChatMessage = {
      ...message,
      id: `msg-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
      timestamp: new Date()
    };
    
    set((state) => ({ 
      messages: [...state.messages, newMessage] 
    }));
  },

  updateMessage: (messageId, updates) => set((state) => ({
    messages: state.messages.map(msg => 
      msg.id === messageId ? { ...msg, ...updates } : msg
    )
  })),

  deleteMessage: (messageId) => set((state) => ({
    messages: state.messages.filter(msg => msg.id !== messageId)
  })),

  setProcessingCommand: (isProcessing) => set({ 
    isProcessingCommand: isProcessing 
  }),

  addToHistory: (command) => set((state) => ({ 
    commandHistory: [...state.commandHistory, command],
    lastCommand: command
  })),

  setSuggestions: (suggestions) => set({ suggestions }),

  clearHistory: () => set({ 
    commandHistory: [], 
    lastCommand: null 
  }),

  clearMessages: () => set({ messages: [] })
}));