export interface TranscriptWord {
  id: string;
  word: string;
  start: number;
  end: number;
  confidence: number;
}

export interface TranscriptSegment {
  id: string;
  text: string;
  words: TranscriptWord[];
  startTime: number;
  endTime: number;
  speaker?: string;
}

export interface SearchResult {
  id: string;
  word: TranscriptWord;
  context: string;
  relevance: number;
  timestamp: number;
}

export interface TextSelection {
  startWord: TranscriptWord;
  endWord: TranscriptWord;
  text: string;
  startTime: number;
  endTime: number;
}

export interface FillerSegment {
  type: 'word' | 'pause';
  word?: string;
  start: number;
  end: number;
  duration?: number;
  confidence?: number;
}