import { apiService } from "@/services/api";
import { useChatStore } from "@/stores/chatStore";
import { useTranscriptStore } from "@/stores/transcriptStore";
import { useVideoStore } from "@/stores/videoStore";
import { VideoContext } from "@/types/chat";
import { useMutation } from "@tanstack/react-query";
import { useCallback } from "react";
import toast from "react-hot-toast";

export const useChat = () => {
  const chatStore = useChatStore();
  const videoStore = useVideoStore();
  const transcriptStore = useTranscriptStore();

  // Parse command mutation
  const parseCommandMutation = useMutation({
    mutationFn: async (input: string) => {
      const context: VideoContext = {
        videoId: videoStore.currentVideo?.id || "",
        duration: videoStore.duration,
        hasTranscript: transcriptStore.transcript.length > 0,
        transcriptLength: transcriptStore.transcript.length,
      };
      return apiService.parseCommand(input, context);
    },
    onSuccess: (command) => {
      chatStore.addToHistory(command);
    },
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
      toast.error(error.message || "Failed to execute command");
    },
  });

  // Create compilation mutation
  const createCompilationMutation = useMutation({
    mutationFn: async ({
      query,
      results,
      videoId,
    }: {
      query: string;
      results: any[];
      videoId: string;
    }) => {
      console.log("🎬 createCompilationMutation.mutationFn START");
      console.log("🎬 Query:", query);
      console.log("🎬 Results count:", results.length);
      console.log("🎬 Video ID:", videoId);

      const searchOptions = {
        minSimilarity: 0.2,
        limit: results.length,
        createCompilation: true, // Now we want to create compilation
        bufferSeconds: 2.0,
      };

      try {
        const result = await apiService.semanticSearch(
          videoId,
          query,
          searchOptions,
        );
        console.log("🎬 Compilation API response received:", result);
        return result;
      } catch (apiError) {
        console.error("🎬 Compilation API call failed:", apiError);
        throw apiError;
      }
    },
    onSuccess: (result) => {
      console.log(
        "🎬 createCompilationMutation.onSuccess called with:",
        result,
      );
      if (result.compilation_url) {
        toast.success(
          `🎬 Highlight reel created with ${result.total_results} segments!`,
        );

        // Automatically load the compilation video in the player
        const { setCurrentVideo } = useVideoStore.getState();
        const compilationUrl = `http://localhost:8000${result.compilation_url}`;
        const compilationVideo = {
          id: "compilation",
          filename: `${result.query}_highlights.mp4`,
          url: compilationUrl,
          duration: Math.round(result.compilation_info?.total_duration || 0),
          transcriptStatus: "complete" as const,
          createdAt: new Date(),
          updatedAt: new Date(),
        };

        console.log("🎬 Auto-loading compilation video:", compilationVideo);
        setCurrentVideo(compilationVideo);
        toast.success("🎬 Compilation loaded in video player!");
      } else {
        toast("💡 Compilation not created - showing individual results");
      }
    },
    onError: (error: any) => {
      console.error("🎬 createCompilationMutation.onError called with:", error);
      toast.error(error.message || "Failed to create highlight reel");
    },
  });

  // Semantic search mutation
  const semanticSearchMutation = useMutation({
    mutationFn: async (query: string) => {
      console.log("🔍 semanticSearchMutation.mutationFn START");
      console.log("🔍 Query:", query);

      const localVideoId = videoStore.currentVideo?.id;
      console.log("🔍 Local video ID from store:", localVideoId);

      if (!localVideoId) {
        console.error("🔍 No video selected - throwing error");
        throw new Error("No video selected");
      }

      const searchOptions = {
        minSimilarity: 0.2,
        limit: 5,
        createCompilation: true, // Auto-create compilation for every search
        bufferSeconds: 2.0,
      };

      console.log("🔍 About to call apiService.semanticSearch with:", {
        videoId: localVideoId,
        query: query,
        options: searchOptions,
      });

      try {
        const result = await apiService.semanticSearch(
          localVideoId,
          query,
          searchOptions,
        );
        console.log("🔍 API response received:", result);
        return result;
      } catch (apiError) {
        console.error("🔍 API call failed:", apiError);
        throw apiError;
      }
    },
    onSuccess: (result) => {
      console.log("🔍 semanticSearchMutation.onSuccess called with:", result);
      if (result.compilation_url) {
        toast.success(
          `Found ${result.total_results} matches and created highlight reel!`,
        );

        // Automatically load the compilation video in the player
        const { setCurrentVideo } = useVideoStore.getState();
        const compilationUrl = `http://localhost:8000${result.compilation_url}`;
        const compilationVideo = {
          id: "compilation",
          filename: `${result.query}_highlights.mp4`,
          url: compilationUrl,
          duration: Math.round(result.compilation_info?.total_duration || 0),
          transcriptStatus: "complete" as const,
          createdAt: new Date(),
          updatedAt: new Date(),
        };

        console.log(
          "🔍 Auto-loading compilation video from semantic search:",
          compilationVideo,
        );
        setCurrentVideo(compilationVideo);
        toast.success("🎬 Compilation loaded in video player!");
      } else {
        toast.success(`Found ${result.total_results} semantic matches`);
        toast("💡 Compilation not created - showing individual results");
      }
    },
    onError: (error: any) => {
      console.error("🔍 semanticSearchMutation.onError called with:", error);
      toast.error(error.message || "Semantic search failed");
    },
  });

  // Process user input
  const processCommand = useCallback(
    async (input: string) => {
      console.log("🔍 processCommand called with:", input);
      console.log("🔍 Current video state:", {
        id: videoStore.currentVideo?.id,
        filename: videoStore.currentVideo?.filename,
        transcriptStatus: videoStore.currentVideo?.transcriptStatus,
        hasVideo: !!videoStore.currentVideo,
        duration: videoStore.currentVideo?.duration,
        url: videoStore.currentVideo?.url,
      });

      if (!input.trim()) {
        console.log("🔍 Empty input, returning early");
        return;
      }

      if (!videoStore.currentVideo) {
        console.log("🔍 No current video, showing error");
        chatStore.addMessage({
          type: "error",
          content:
            "Please upload a video first before using search or other commands.",
        });
        return;
      }

      // Add user message
      chatStore.addMessage({
        type: "user",
        content: input,
      });

      chatStore.setProcessingCommand(true);
      console.log(
        "🔍 Processing command, current video:",
        videoStore.currentVideo?.id,
      );

      try {
        // Check if user is responding to a compilation prompt
        const lastMessage = chatStore.messages[chatStore.messages.length - 1];
        const isCompilationResponse =
          lastMessage &&
          lastMessage.result &&
          (lastMessage.result as any).action === "compilation_prompt" &&
          (/yes|create|make|generate|build/i.test(input) ||
            /highlight|reel|video/i.test(input));

        if (isCompilationResponse) {
          console.log("🎬 User wants to create compilation!");
          const compilationData = (lastMessage.result as any).data;

          chatStore.addMessage({
            type: "assistant",
            content: `Creating your highlight reel with ${compilationData.results.length} segments...`,
          });

          try {
            const result = await createCompilationMutation.mutateAsync({
              query: compilationData.query,
              results: compilationData.results,
              videoId: compilationData.videoId,
            });

            if (result.compilation_url) {
              chatStore.addMessage({
                type: "assistant",
                content: `🎬 Highlight reel created successfully! You can watch or download it below.`,
                result: {
                  action: "video_compilation",
                  data: {
                    url: result.compilation_url,
                    segments: result.results,
                    query: compilationData.query,
                    compilation_info: result.compilation_info,
                    original_video_id: compilationData.videoId,
                  },
                } as any,
              });
            }
          } catch (error) {
            console.error("🎬 Compilation creation failed:", error);
            throw error;
          }

          return; // Exit early since we handled the compilation request
        }

        // Check if user is declining compilation
        const isCompilationDecline =
          lastMessage &&
          lastMessage.result &&
          (lastMessage.result as any).action === "compilation_prompt" &&
          /no|skip|not now|maybe later|cancel/i.test(input);

        if (isCompilationDecline) {
          console.log("🎬 User declined compilation");
          chatStore.addMessage({
            type: "assistant",
            content: `No problem! You can always ask me to create a highlight reel later. The search results are still available above.`,
          });
          return; // Exit early
        }

        // Check if this looks like a search query - be more flexible
        const searchPatterns = [
          /find/i,
          /search/i,
          /look.*for/i,
          /show.*me/i,
          /where/i,
          /when/i,
          /technology/i,
          /skills/i,
          /training/i,
          /talk.*about/i,
          /mention/i,
          /discuss/i,
        ];

        const isSearchQuery = searchPatterns.some((pattern) =>
          pattern.test(input),
        );
        console.log("🔍 Search pattern detection:");
        console.log("🔍   Input:", input);
        console.log("🔍   Is search query:", isSearchQuery);
        console.log(
          "🔍   Matching patterns:",
          searchPatterns
            .filter((pattern) => pattern.test(input))
            .map((p) => p.toString()),
        );

        // For debugging, let's also force search behavior for common queries
        const forceSearchKeywords = [
          "technology",
          "skills",
          "training",
          "key",
          "important",
          "summary",
          "find",
          "search",
          "gpt",
        ];
        const shouldForceSearch = forceSearchKeywords.some((keyword) =>
          input.toLowerCase().includes(keyword),
        );

        // For now, let's treat ALL queries as search queries to bypass OpenAI parsing
        const finalIsSearch = true; // Always use semantic search to avoid OpenAI quota issues

        console.log("🔍   Should force search:", shouldForceSearch);
        console.log(
          "🔍   Final decision - is search (forced to true):",
          finalIsSearch,
        );

        if (finalIsSearch) {
          console.log("🔍 Detected search query, starting semantic search...");
          console.log("🔍 Video ID for search:", videoStore.currentVideo?.id);

          // Use semantic search directly
          chatStore.addMessage({
            type: "assistant",
            content: `I'll search for "${input}" using semantic search and create a highlight reel...`,
          });

          console.log("🔍 About to call semanticSearchMutation.mutateAsync...");
          let result;
          try {
            result = await semanticSearchMutation.mutateAsync(input);
            console.log("🔍 Search result received:", result);
          } catch (searchError) {
            console.error("🔍 Search error:", searchError);
            throw searchError;
          }

          // Show search results
          if (result && result.total_results > 0) {
            chatStore.addMessage({
              type: "system",
              content: result.message,
              result: {
                action: "semantic_search",
                data: result,
              } as any,
            });

            // Set search results in transcript store
            transcriptStore.setSearchResults(result.results);

            // Jump to first result
            if (result.results.length > 0) {
              videoStore.seekTo(result.results[0].start_time);
            }

            // Show results with download option
            console.log("🔍 Adding message with compilation data:", {
              compilation_url: result.compilation_url,
              compilation_info: result.compilation_info,
              total_results: result.total_results,
            });

            chatStore.addMessage({
              type: "assistant",
              content: `Found ${result.total_results} matching segments! The highlight reel is now playing in the video player above.`,
              result: {
                action: "semantic_search",
                data: {
                  query: input,
                  results: result.results,
                  compilation_url: result.compilation_url,
                  compilation_info: result.compilation_info,
                  videoId: videoStore.currentVideo?.id,
                },
              } as any,
            });

            // Add a separate message with the download link
            chatStore.addMessage({
              type: "assistant",
              content: `http://localhost:8000${result.compilation_url}`,
            });
          } else {
            chatStore.addMessage({
              type: "system",
              content: `No semantic matches found for "${input}". Try a different search term or phrase.`,
            });
          }
        } else {
          // Use the original chat flow for non-search commands
          const parsedCommand = await parseCommandMutation.mutateAsync(input);

          // Show what we understood
          chatStore.addMessage({
            type: "assistant",
            content: `I'll ${parsedCommand.commandType.replace("_", " ")} for you.`,
            command: parsedCommand,
          });

          // Execute the command
          const result =
            await executeCommandMutation.mutateAsync(parsedCommand);

          // Show result
          chatStore.addMessage({
            type: "system",
            content: result.message,
            result,
          });

          // Handle specific command types
          handleCommandResult(parsedCommand.commandType, result);
        }
      } catch (error: any) {
        console.error("🔍 processCommand caught error:", error);
        chatStore.addMessage({
          type: "error",
          content: error.message || "Something went wrong. Please try again.",
        });
      } finally {
        console.log(
          "🔍 processCommand finally block - setting processing to false",
        );
        chatStore.setProcessingCommand(false);
      }
    },
    [
      parseCommandMutation,
      executeCommandMutation,
      semanticSearchMutation,
      chatStore,
      transcriptStore,
      videoStore,
    ],
  );

  // Handle specific command results
  const handleCommandResult = (commandType: string, result: any) => {
    switch (commandType) {
      case "search":
        if (result.data?.results) {
          transcriptStore.setSearchResults(result.data.results);
          if (result.data.results.length > 0) {
            videoStore.seekTo(result.data.results[0].timestamp);
          }
        }
        break;
      case "edit_cut":
      case "edit_trim":
        if (result.data?.editAction) {
          videoStore.addEdit(result.data.editAction);
        }
        break;
      case "edit_filler":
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
      return ["Upload a video to get started"];
    }

    if (!transcriptStore.transcript.length) {
      suggestions.push("Generate transcript for this video");
    } else {
      // Basic suggestions
      suggestions.push(
        "Find key moments",
        "Remove filler words",
        "Create a 60-second highlight",
      );

      // Context-aware suggestions
      if (videoStore.duration > 300) {
        suggestions.push("Create a 2-minute summary");
      }

      if (transcriptStore.fillerSegments.length > 10) {
        suggestions.push(
          `Remove ${transcriptStore.fillerSegments.length} filler words`,
        );
      }
    }

    return suggestions;
  }, [
    videoStore.currentVideo,
    videoStore.duration,
    transcriptStore.transcript,
    transcriptStore.fillerSegments,
  ]);

  return {
    // State
    ...chatStore,

    // Actions
    processCommand,
    getSmartSuggestions,
    semanticSearch: semanticSearchMutation.mutateAsync,
    createCompilation: createCompilationMutation.mutateAsync,

    // Loading states
    isParsingCommand: parseCommandMutation.isPending,
    isExecutingCommand: executeCommandMutation.isPending,
    isSearching: semanticSearchMutation.isPending,
    isCreatingCompilation: createCompilationMutation.isPending,
  };
};
