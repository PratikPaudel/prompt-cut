import { TranscriptionJob } from '@/types/api';
import { CommandResult, ParsedCommand, VideoContext } from '@/types/chat';
import { SearchResult, TranscriptWord } from '@/types/transcript';
import { ExportOptions, Video } from '@/types/video';
import axios, { AxiosInstance } from 'axios';

class ApiService {
  private client: AxiosInstance;
  private baseURL: string;

  constructor() {
    // Point to Python backend API
    this.baseURL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
    this.client = axios.create({
      baseURL: this.baseURL,
      timeout: 30000,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Request interceptor
    this.client.interceptors.request.use(
      (config) => {
        // Add auth token if available
        const token = localStorage.getItem('auth_token');
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
      },
      (error) => Promise.reject(error)
    );

    // Response interceptor
    this.client.interceptors.response.use(
      (response) => response.data,
      (error) => {
        console.error('API Error:', error);
        return Promise.reject(error.response?.data || error.message);
      }
    );
  }

  // Video operations
  async uploadVideo(file: File, onProgress?: (progress: number) => void): Promise<any> {
    const formData = new FormData();
    formData.append('file', file);

    return this.client.post('/api/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
          onProgress(progress);
        }
      },
    });
  }

  async getVideo(id: string): Promise<Video> {
    return this.client.get(`/api/videos/${id}`);
  }

  async deleteVideo(id: string): Promise<void> {
    return this.client.delete(`/api/videos/${id}`);
  }

  // Transcript operations
  async transcribeVideo(videoId: string): Promise<TranscriptionJob> {
    return this.client.post(`/api/transcribe/${videoId}`);
  }

  async getTranscript(videoId: string): Promise<TranscriptWord[]> {
    return this.client.get(`/api/transcript/${videoId}`);
  }

  async searchTranscript(videoId: string, query: string): Promise<SearchResult[]> {
    return this.client.post(`/api/search`, { videoId, query });
  }

  // Editing operations
  async trimVideo(videoId: string, segments: Array<{ start: number; end: number }>): Promise<any> {
    return this.client.post(`/api/edit/trim`, { videoId, segments });
  }

  async removeFillerWords(videoId: string): Promise<any> {
    return this.client.post(`/api/edit/filler`, { videoId });
  }

  async addCaptions(videoId: string, style: any): Promise<any> {
    return this.client.post(`/api/edit/captions`, { videoId, style });
  }

  // Chat operations
  async parseCommand(input: string, context: VideoContext): Promise<ParsedCommand> {
    return this.client.post('/api/chat', { message: input, video_id: context.videoId });
  }

  async executeCommand(command: ParsedCommand): Promise<CommandResult> {
    return this.client.post('/api/execute', { command });
  }

  // Semantic search operations
  async semanticSearch(
    videoId: string,
    query: string,
    options?: {
      minSimilarity?: number;
      limit?: number;
      createCompilation?: boolean;
      bufferSeconds?: number;
    }
  ): Promise<any> {
    const params = new URLSearchParams({
      video_id: videoId,
      query: query,
      min_similarity: (options?.minSimilarity ?? 0.3).toString(),
      limit: (options?.limit ?? 5).toString(),
      create_compilation: (options?.createCompilation ?? true).toString(),
      buffer_seconds: (options?.bufferSeconds ?? 2.0).toString()
    });

    return this.client.post(`/api/search/semantic?${params}`);
  }

  async getSearchableVideos(): Promise<any> {
    return this.client.get('/api/search/videos');
  }

  async getCompilationVideo(filename: string): Promise<string> {
    return `${this.baseURL}/api/files/compilation/${filename}`;
  }

  async getConvexVideoId(localVideoId: string): Promise<any> {
    return this.client.get(`/api/video/${localVideoId}/convex-id`);
  }

  // Export operations
  async exportVideo(videoId: string, options: ExportOptions): Promise<{ jobId: string }> {
    return this.client.post('/api/edit/export', { videoId, ...options });
  }

  async getExportStatus(jobId: string): Promise<any> {
    return this.client.get(`/api/export/status/${jobId}`);
  }

  // Health check
  async healthCheck(): Promise<boolean> {
    try {
      await this.client.get('/health');
      return true;
    } catch {
      return false;
    }
  }
}

export const apiService = new ApiService();