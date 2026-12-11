import type { AppStatus, ChatTurn, DocumentSummary } from '../types';

async function parseJson<T>(response: Response, fallbackError: string): Promise<T> {
  let payload: unknown = null;
  try {
    payload = await response.json();
  } catch {
    // Non-JSON error body
  }
  if (!response.ok) {
    const detail =
      payload && typeof payload === 'object' && 'detail' in payload
        ? String((payload as { detail: unknown }).detail)
        : fallbackError;
    throw new Error(detail || fallbackError);
  }
  return payload as T;
}

export async function fetchStatus(): Promise<AppStatus> {
  const response = await fetch('/api/status');
  return parseJson<AppStatus>(response, 'Could not load server status.');
}

export async function fetchDocuments(): Promise<DocumentSummary[]> {
  const response = await fetch('/api/documents');
  const data = await parseJson<{ documents?: DocumentSummary[] }>(
    response,
    'Could not load documents.',
  );
  return data.documents ?? [];
}

export async function uploadDocument(file: File): Promise<DocumentSummary> {
  const body = new FormData();
  body.append('file', file);
  const response = await fetch('/api/documents', { method: 'POST', body });
  const data = await parseJson<{ document: DocumentSummary }>(response, 'Upload failed.');
  return data.document;
}

export async function deleteDocument(documentId: string): Promise<void> {
  const response = await fetch(`/api/documents/${encodeURIComponent(documentId)}`, {
    method: 'DELETE',
  });
  await parseJson<{ ok: boolean }>(response, 'Could not remove this document.');
}

export async function fetchChatHistory(): Promise<ChatTurn[]> {
  const response = await fetch('/api/chat/history');
  const data = await parseJson<{ turns?: ChatTurn[] }>(
    response,
    'Could not load chat history.',
  );
  return data.turns ?? [];
}

export async function clearChatHistory(): Promise<void> {
  const response = await fetch('/api/chat/history', { method: 'DELETE' });
  await parseJson<{ ok: boolean }>(response, 'Could not clear the conversation.');
}

export async function askQuestion(question: string): Promise<ChatTurn> {
  const response = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ question }),
  });
  return parseJson<ChatTurn>(response, 'The request failed.');
}
