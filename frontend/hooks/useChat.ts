import { apiService } from '@/services/api';
import { useChatStore } from '@/stores/chatStore';
import { useTranscriptStore } from '@/stores/transcriptStore';
import { useVideoStore } from '@/stores/videoStore';
import { VideoContext } from '@/types/chat';
import { useMutation } from '@tanstack/react-query';
import { useCallback } from 'react';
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

  // Semantic search mutation
  const semanticSearchMutation = useMutation({
    mutationFn: async (query: string) => {
      console.log('🔍 semanticSearchMutation called with query:', query);
      const localVideoId = videoStore.currentVideo?.id;
      console.log('🔍 Local video ID:', localVideoId);
      if (!localVideoId) {
        throw new Error('No video selected');
      }

      // Get the Convex video ID from the local video ID
      console.log('🔍 Getting Convex video ID...');
      const convexVideoInfo = await apiService.getConvexVideoId(localVideoId);
      console.log('🔍 Convex video info:', convexVideoInfo);
      const convexVideoId = convexVideoInfo.convex_video_id;

      if (!convexVideoId) {
        throw new Error('Video not found in database. Please wait for processing to complete.');
      }

      console.log('🔍 Calling semantic search API with:', { convexVideoId, query });
      const result = await apiService.semanticSearch(convexVideoId, query, {
        minSimilarity: 0.3,
        limit: 5,
        createCompilation: true,
        bufferSeconds: 2.0
      });
      console.log('🔍 API response:', result);
      return result;
    },
    onSuccess: (result) => {
      if (result.compilation_url) {
        toast.success(`Found ${result.total_results} matches and created highlight reel!`);
      } else {
        toast.success(`Found ${result.total_results} semantic matches`);
      }
    },
    onError: (error: any) => {
      toast.error(error.message || 'Semantic search failed');
    }
  });

  // Process user input
  const processCommand = useCallback(async (input: string) => {
    console.log('🔍 processCommand called with:', input);
    if (!input.trim()) return;

    // Add user message
    chatStore.addMessage({
      type: 'user',
      content: input
    });

    chatStore.setProcessingCommand(true);
    console.log('🔍 Processing command, current video:', videoStore.currentVideo?.id);

    try {
      // Check if this looks like a search query
      const searchPatterns = [
        /find.*where/i,
        /search.*for/i,
        /look.*for/i,
        /show.*me/i,
        /where.*they.*talk.*about/i,
        /when.*do.*they.*mention/i
      ];

      const isSearchQuery = searchPatterns.some(pattern => pattern.test(input));
      console.log('🔍 Search patterns matched:', isSearchQuery, 'Contains find:', input.toLowerCase().includes('find'));

      if (isSearchQuery || input.toLowerCase().includes('find')) {
        console.log('🔍 Detected search query, starting semantic search...');
        // Use semantic search directly
        chatStore.addMessage({
          type: 'assistant',
          content: `I'll search for "${input}" using semantic search and create a highlight reel...`
        });

        console.log('🔍 Calling semanticSearchMutation...');
        const result = await semanticSearchMutation.mutateAsync(input);
        console.log('🔍 Search result:', result);

        // Show search results
        if (result.total_results > 0) {
          chatStore.addMessage({
            type: 'system',
            content: result.message,
            result: {
              action: 'semantic_search',
              data: result
            } as any
          });

          // Set search results in transcript store
          transcriptStore.setSearchResults(result.results);

          // Jump to first result
          if (result.results.length > 0) {
            videoStore.seekTo(result.results[0].start_time);
          }

          // If compilation was created, show it
          if (result.compilation_url) {
            chatStore.addMessage({
              type: 'assistant',
              content: `🎬 Created a highlight reel with ${result.results.length} segments! You can download it or watch the trimmed video.`,
              result: {
                action: 'video_compilation',
                data: {
                  url: result.compilation_url,
                  segments: result.results,
                  query: input
                }
              } as any
            });
          }
        } else {
          chatStore.addMessage({
            type: 'system',
            content: `No semantic matches found for "${input}". Try a different search term or phrase.`
          });
        }
      } else {
        // Use the original chat flow for non-search commands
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
      }

    } catch (error: any) {
      chatStore.addMessage({
        type: 'error',
        content: error.message || 'Something went wrong. Please try again.'
      });
    } finally {
      chatStore.setProcessingCommand(false);
    }
  }, [parseCommandMutation, executeCommandMutation, semanticSearchMutation, chatStore, transcriptStore, videoStore]);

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
    semanticSearch: semanticSearchMutation.mutateAsync,

    // Loading states
    isParsingCommand: parseCommandMutation.isPending,
    isExecutingCommand: executeCommandMutation.isPending,
    isSearching: semanticSearchMutation.isPending,
  };
};