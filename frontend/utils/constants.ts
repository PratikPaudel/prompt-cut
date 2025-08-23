export const SUPPORTED_VIDEO_FORMATS = ['video/mp4', 'video/quicktime', 'video/x-msvideo'];
export const MAX_FILE_SIZE = parseInt(process.env.NEXT_PUBLIC_MAX_FILE_SIZE || '524288000');
export const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
export const WS_URL = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000';

export const FILLER_WORDS = [
  'um', 'uh', 'ah', 'er', 'hmm',
  'like', 'you know', 'so', 'well', 'actually',
  'basically', 'literally', 'right', 'okay'
];

export const KEYBOARD_SHORTCUTS = {
  'Space': 'Play/Pause',
  'ArrowLeft': 'Seek backward 5s',
  'ArrowRight': 'Seek forward 5s',
  'ArrowUp': 'Volume up',
  'ArrowDown': 'Volume down',
  'J': 'Seek backward 10s',
  'K': 'Play/Pause',
  'L': 'Seek forward 10s',
  'M': 'Mute/Unmute'
};

export const EXPORT_PRESETS = {
  tiktok: {
    name: 'TikTok',
    aspectRatio: '9:16',
    resolution: '1080x1920',
    maxDuration: 60,
    format: 'mp4'
  },
  youtube: {
    name: 'YouTube',
    aspectRatio: '16:9',
    resolution: '1920x1080',
    format: 'mp4'
  },
  linkedin: {
    name: 'LinkedIn',
    aspectRatio: '1:1',
    resolution: '1080x1080',
    maxDuration: 600,
    format: 'mp4'
  }
};