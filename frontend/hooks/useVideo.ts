import { apiService } from '@/services/api';
import { useTranscriptStore } from '@/stores/transcriptStore';
import { useVideoStore } from '@/stores/videoStore';
import { Video } from '@/types/video';
import { useMutation, useQuery } from '@tanstack/react-query';
import { useCallback, useEffect } from 'react';
import toast from 'react-hot-toast';

export const useVideo = () => {
  const videoStore = useVideoStore();
  const transcriptStore = useTranscriptStore();

  // Upload video mutation
  const uploadMutation = useMutation({
    mutationFn: (file: File) => {
      return apiService.uploadVideo(file, (progress) => {
        // Could update progress in UI
        console.log('Upload progress:', progress);
      });
    },
    onSuccess: (response) => {
      const video: Video = {
        id: response.video.id,
        filename: response.video.filename,
        url: response.video.url,
        duration: response.video.duration,
        transcriptStatus: 'pending',
        createdAt: new Date(),
        updatedAt: new Date()
      };
      videoStore.setCurrentVideo(video);
      toast.success('Video uploaded successfully!');
    },
    onError: (error: any) => {
      toast.error(error.message || 'Failed to upload video');
    }
  });

  // Transcribe video mutation
  const transcribeMutation = useMutation({
    mutationFn: (videoId: string) => apiService.transcribeVideo(videoId),
    onSuccess: (job) => {
      toast.success('Transcription started');
      // Would normally start polling for transcription status here
    },
    onError: (error: any) => {
      toast.error(error.message || 'Failed to start transcription');
    }
  });

  // Get transcript query
  const { data: transcript, isLoading: isLoadingTranscript } = useQuery({
    queryKey: ['transcript', videoStore.currentVideo?.id],
    queryFn: () => apiService.getTranscript(videoStore.currentVideo!.id),
    enabled: !!videoStore.currentVideo?.id && videoStore.currentVideo.transcriptStatus === 'complete'
  });

  // Update transcript store when data changes
  useEffect(() => {
    if (transcript) {
      transcriptStore.setTranscript(transcript);
    }
  }, [transcript, transcriptStore]);

  // Upload and transcribe workflow
  const uploadAndTranscribe = useCallback(async (file: File) => {
    try {
      const uploadResult = await uploadMutation.mutateAsync(file);
      if (uploadResult.video.id) {
        await transcribeMutation.mutateAsync(uploadResult.video.id);
      }
    } catch (error) {
      console.error('Upload and transcribe failed:', error);
    }
  }, [uploadMutation, transcribeMutation]);

  // Playback controls
  const togglePlayback = useCallback(() => {
    if (videoStore.isPlaying) {
      videoStore.pause();
    } else {
      videoStore.play();
    }
  }, [videoStore.isPlaying]);

  const seekToTime = useCallback((time: number) => {
    videoStore.seekTo(time);
  }, []);

  const skipForward = useCallback((seconds: number = 10) => {
    const newTime = Math.min(
      videoStore.currentTime + seconds,
      videoStore.duration
    );
    videoStore.seekTo(newTime);
  }, [videoStore.currentTime, videoStore.duration]);

  const skipBackward = useCallback((seconds: number = 10) => {
    const newTime = Math.max(videoStore.currentTime - seconds, 0);
    videoStore.seekTo(newTime);
  }, [videoStore.currentTime]);

  return {
    // State
    ...videoStore,
    transcript,
    isLoadingTranscript,

    // Actions
    uploadVideo: uploadMutation.mutate,
    transcribeVideo: transcribeMutation.mutate,
    uploadAndTranscribe,
    togglePlayback,
    seekToTime,
    skipForward,
    skipBackward,

    // Loading states
    isUploading: uploadMutation.isPending,
    isTranscribing: transcribeMutation.isPending,
  };
};