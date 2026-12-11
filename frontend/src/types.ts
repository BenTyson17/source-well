export interface DocumentSummary {
  id: string;
  name: string;
  chunks: number;
  characters: number;
}

export interface ChatSource {
  number: number;
  name: string;
  passage: number;
  text: string;
}

export interface ChatTurn {
  question: string;
  answer: string;
  sources: ChatSource[];
  mode?: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  text: string;
  sources: ChatSource[];
  pending?: boolean;
}

export interface AppStatus {
  generation: 'openai' | 'extractive';
  model: string | null;
  retrieval: string;
  embedding_model: string;
  embedding_state: string;
  vector_store: string;
  vector_store_state: string;
  history_store: string;
  history_store_state: string;
}
