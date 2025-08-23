export type CommandType = 
  | 'search'
  | 'edit_cut'
  | 'edit_trim'
  | 'edit_filler'
  | 'style_captions'
  | 'export'
  | 'unknown';

export interface ParsedCommand {
  id: string;
  commandType: CommandType;
  parameters: Record<string, any>;
  confidence: number;
  rawQuery: string;
}

export interface ChatMessage {
  id: string;
  type: 'user' | 'assistant' | 'system' | 'error';
  content: string;
  timestamp: Date;
  command?: ParsedCommand;
  result?: CommandResult;
}

export interface CommandResult {
  success: boolean;
  message: string;
  data?: any;
  error?: string;
}

export interface VideoContext {
  videoId: string;
  duration: number;
  hasTranscript: boolean;
  transcriptLength?: number;
}