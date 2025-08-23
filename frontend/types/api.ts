export interface ApiResponse<T = any> {
  data?: T;
  error?: string;
  status: number;
}

export interface UploadResponse {
  video: {
    id: string;
    filename: string;
    url: string;
    duration: number;
  };
  transcriptionJobId?: string;
}

export interface TranscriptionJob {
  id: string;
  videoId: string;
  status: 'pending' | 'processing' | 'complete' | 'error';
  progress: number;
  result?: any;
}

export interface WebSocketMessage {
  type: 'transcription_progress' | 'transcription_complete' | 'export_progress' | 'error';
  data: any;
  timestamp: Date;
}