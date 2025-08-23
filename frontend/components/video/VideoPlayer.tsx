'use client';

import { useTranscriptStore } from '@/stores/transcriptStore';
import { useVideoStore } from '@/stores/videoStore';
import { EditMarker } from '@/types/video';
import React, { useEffect, useRef, useState } from 'react';
import videojs from 'video.js';
import Player from 'video.js/dist/types/player';
import 'video.js/dist/video-js.css';

interface VideoPlayerProps {
  videoUrl?: string;
  className?: string;
}

export const VideoPlayer: React.FC<VideoPlayerProps> = ({ videoUrl, className = '' }) => {
  const videoRef = useRef<HTMLVideoElement>(null);
  const playerRef = useRef<Player | null>(null);
  const [isReady, setIsReady] = useState(false);

  const {
    currentVideo,
    isPlaying,
    currentTime,
    volume,
    editMarkers,
    play,
    pause,
    seekTo,
    setVolume,
    updatePlayback
  } = useVideoStore();

  const { getCurrentWord } = useTranscriptStore();

  // Initialize Video.js player
  useEffect(() => {
    // Make sure we have a video element and it's in the DOM
    if (!videoRef.current || playerRef.current) return;

    // Small delay to ensure DOM is ready
    const initPlayer = () => {
      if (!videoRef.current) return;

      const player = videojs(videoRef.current, {
        controls: false, // We'll use custom controls
        fluid: true,
        responsive: true,
        autoplay: false,
        preload: 'auto',
        playbackRates: [0.5, 1, 1.5, 2],
      });

      playerRef.current = player;

      // Set up event listeners
      player.on('ready', () => {
        setIsReady(true);
      });

      player.on('play', () => play());
      player.on('pause', () => pause());

      player.on('timeupdate', () => {
        const time = player.currentTime() || 0;
        updatePlayback({ currentTime: time });
        getCurrentWord(time);
      });

      player.on('volumechange', () => {
        setVolume(player.volume() || 1);
      });

      player.on('loadedmetadata', () => {
        updatePlayback({ duration: player.duration() || 0 });
      });

      player.on('error', (error: unknown) => {
        console.error('Video.js error:', error);
      });
    };

    // Use requestAnimationFrame to ensure DOM is ready
    requestAnimationFrame(initPlayer);

    return () => {
      if (playerRef.current) {
        playerRef.current.dispose();
        playerRef.current = null;
        setIsReady(false);
      }
    };
  }, [getCurrentWord, pause, play, setVolume, updatePlayback]); // Include all dependencies

  // Update video source
  useEffect(() => {
    if (!playerRef.current || !isReady) return;

    const sourceUrl = currentVideo?.url || videoUrl;

    if (sourceUrl) {
      // Set the source
      playerRef.current.src({
        type: 'video/mp4',
        src: sourceUrl
      });

      // Load the video
      playerRef.current.load();
    }
  }, [currentVideo?.url, videoUrl, isReady]);

  // Sync playback state
  useEffect(() => {
    if (!playerRef.current || !isReady) return;

    if (isPlaying && playerRef.current?.paused()) {
      const player = playerRef.current;
      if (player) {
        const playPromise = player.play?.();
        if (playPromise) {
          playPromise.catch(e => {
            console.error('Play failed:', e);
          });
        }
      }
    } else if (!isPlaying && !playerRef.current?.paused()) {
      playerRef.current?.pause();
    }
  }, [isPlaying, isReady]);

  // Handle seeking
  useEffect(() => {
    if (!playerRef.current || !isReady) return;

    const playerTime = playerRef.current.currentTime() || 0;
    if (Math.abs(playerTime - currentTime) > 0.5) {
      playerRef.current.currentTime(currentTime);
    }
  }, [currentTime, isReady]);

  // Handle volume changes
  useEffect(() => {
    if (!playerRef.current || !isReady) return;
    playerRef.current.volume(volume);
  }, [volume, isReady]);

  // Keyboard shortcuts
  useEffect(() => {
    const handleKeyPress = (e: KeyboardEvent) => {
      if (!playerRef.current || !isReady) return;

      // Don't handle if user is typing in an input
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) {
        return;
      }

      switch (e.key) {
        case ' ':
          e.preventDefault();
          if (isPlaying) {
            pause();
          } else {
            play();
          }
          break;
        case 'ArrowLeft':
          e.preventDefault();
          seekTo(Math.max(0, currentTime - 5));
          break;
        case 'ArrowRight':
          e.preventDefault();
          seekTo(Math.min(playerRef.current?.duration() || 0, currentTime + 5));
          break;
        case 'ArrowUp':
          e.preventDefault();
          setVolume(Math.min(1, volume + 0.1));
          break;
        case 'ArrowDown':
          e.preventDefault();
          setVolume(Math.max(0, volume - 0.1));
          break;
        case 'j':
          e.preventDefault();
          seekTo(Math.max(0, currentTime - 10));
          break;
        case 'k':
          e.preventDefault();
          if (isPlaying) {
            pause();
          } else {
            play();
          }
          break;
        case 'l':
          e.preventDefault();
          seekTo(Math.min(playerRef.current?.duration() || 0, currentTime + 10));
          break;
        case 'm':
          e.preventDefault();
          if (volume === 0) {
            setVolume(1);
          } else {
            setVolume(0);
          }
          break;
      }
    };

    window.addEventListener('keydown', handleKeyPress);
    return () => window.removeEventListener('keydown', handleKeyPress);
  }, [isPlaying, currentTime, volume, isReady, pause, play, seekTo, setVolume]);

  return (
    <div className={`relative bg-black rounded-lg overflow-hidden w-full h-full ${className}`}>
      <div data-vjs-player className="w-full h-full">
        <video
          ref={videoRef}
          className="video-js vjs-big-play-centered vjs-theme-forest w-full h-full"
          playsInline
          style={{ width: '100%', height: '100%' }}
        />
      </div>

      {/* Edit markers overlay */}
      {editMarkers.length > 0 && isReady && (
        <div className="absolute bottom-16 left-0 right-0 h-2 bg-gray-800/50 pointer-events-none">
          {editMarkers.map((marker) => (
            <EditMarkerIndicator
              key={marker.id}
              marker={marker}
              duration={currentVideo?.duration || 0}
            />
          ))}
        </div>
      )}
    </div>
  );
};

const EditMarkerIndicator: React.FC<{ marker: EditMarker; duration: number }> = ({ marker, duration }) => {
  const left = (marker.startTime / duration) * 100;
  const width = ((marker.endTime - marker.startTime) / duration) * 100;

  return (
    <div
      className="absolute h-full opacity-75"
      style={{
        left: `${left}%`,
        width: `${width}%`,
        backgroundColor: marker.color
      }}
      title={`${marker.type}: ${marker.startTime.toFixed(1)}s - ${marker.endTime.toFixed(1)}s`}
    />
  );
};