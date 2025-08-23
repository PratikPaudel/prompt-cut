import { useCallback } from 'react';
import { useMutation } from '@tanstack/react-query';
import { useChatStore } from '@/stores/chatStore';
import { useVideoStore } from '@/stores/videoStore';
import { useTranscriptStore } from '@/stores/transcriptStore';
import { apiService } from '@/services/api';
import { VideoContext } from '@/types/chat';
import toast from 'react-hot-toast';

export const useChat = () => {
  const chatStore = useChatStore();
  const videoStore = useVideoStore();
  const transcriptStore = useTranscriptStore();

  // Parse command mutation
  const parseCommandMutation = useMutation({
    mutationFn: async (input: string) => {
      const context: VideoContext = {
        videoId: videoStore.currentVideo?.id || '',
        duration: videoStore.duration,
        hasTranscript: transcriptStore.transcript.length > 0,
        transcriptLength: transcriptStore.transcript.length
      };
      return apiService.parseCommand(input, context);
    },
    onSuccess: (command) => {
      chatStore.addToHistory(command);
    }
  });

  // Execute command mutation
  const executeCommandMutation = useMutation({
    mutationFn: apiService.executeCommand,
    onSuccess: (result) => {
      if (result.success) {
        toast.success(result.message);
      }
    },
    onError: (error: any) => {
      toast.error(error.message || 'Failed to execute command');
    }
  });

  // Process user input
  const processCommand = useCallback(async (input: string) => {
    if (!input.trim()) return;

    // Add user message
    chatStore.addMessage({
      type: 'user',
      content: input
    });

    chatStore.setProcessingCommand(true);

    try {
      // Parse the command
      const parsedCommand = await parseCommandMutation.mutateAsync(input);
      
      // Show what we understood
      chatStore.addMessage({
        type: 'assistant',
        content: `I'll ${parsedCommand.commandType.replace('_', ' ')} for you.`,
        command: parsedCommand
      });

      // Execute the command
      const result = await executeCommandMutation.mutateAsync(parsedCommand);
      
      // Show result
      chatStore.addMessage({
        type: 'system',
        content: result.message,
        result
      });

      // Handle specific command types
      handleCommandResult(parsedCommand.commandType, result);

    } catch (error: any) {
      chatStore.addMessage({
        type: 'error',
        content: error.message || 'Something went wrong. Please try again.'
      });
    } finally {
      chatStore.setProcessingCommand(false);
    }
  }, [parseCommandMutation, executeCommandMutation]);

  // Handle specific command results
  const handleCommandResult = (commandType: string, result: any) => {
    switch (commandType) {
      case 'search':
        if (result.data?.results) {
          transcriptStore.setSearchResults(result.data.results);
          if (result.data.results.length > 0) {
            videoStore.seekTo(result.data.results[0].timestamp);
          }
        }
        break;
      case 'edit_cut':
      case 'edit_trim':
        if (result.data?.editAction) {
          videoStore.addEdit(result.data.editAction);
        }
        break;
      case 'edit_filler':
        if (result.data?.fillerSegments) {
          transcriptStore.setFillerSegments(result.data.fillerSegments);
        }
        break;
      default:
        break;
    }
  };

  // Get smart suggestions
  const getSmartSuggestions = useCallback(() => {
    const suggestions: string[] = [];
    
    if (!videoStore.currentVideo) {
      return ['Upload a video to get started'];
    }

    if (!transcriptStore.transcript.length) {
      suggestions.push('Generate transcript for this video');
    } else {
      // Basic suggestions
      suggestions.push(
        'Find key moments',
        'Remove filler words',
        'Create a 60-second highlight'
      );

      // Context-aware suggestions
      if (videoStore.duration > 300) {
        suggestions.push('Create a 2-minute summary');
      }
      
      if (transcriptStore.fillerSegments.length > 10) {
        suggestions.push(`Remove ${transcriptStore.fillerSegments.length} filler words`);
      }
    }

    return suggestions;
  }, [videoStore.currentVideo, videoStore.duration, transcriptStore.transcript, transcriptStore.fillerSegments]);

  return {
    // State
    ...chatStore,
    
    // Actions
    processCommand,
    getSmartSuggestions,
    
    // Loading states
    isParsingCommand: parseCommandMutation.isPending,
    isExecutingCommand: executeCommandMutation.isPending,
  };
};