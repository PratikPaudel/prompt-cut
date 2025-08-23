export interface Video {
  id: string;
  filename: string;
  duration: number;
  url: string;
  thumbnail?: string;
  transcriptStatus: 'pending' | 'processing' | 'complete' | 'error';
  createdAt: Date;
  updatedAt: Date;
}

export interface EditMarker {
  id: string;
  type: 'cut' | 'trim' | 'caption';
  startTime: number;
  endTime: number;
  color: string;
}

export interface EditAction {
  id: string;
  videoId: string;
  actionType: 'cut' | 'trim' | 'filler_removal';
  parameters: Record<string, any>;
  timestampOffset: number;
  appliedAt: Date;
}

export interface ExportOptions {
  format: 'mp4' | 'webm' | 'mov';
  preset: 'tiktok' | 'youtube' | 'linkedin' | 'custom';
  aspectRatio?: string;
  resolution?: string;
  maxDuration?: number;
  includeCaption?: boolean;
}

export interface ExportJob {
  id: string;
  videoId: string;
  status: 'pending' | 'processing' | 'complete' | 'error';
  progress: number;
  resultUrl?: string;
  error?: string;
}