import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react';
import {
  askQuestion,
  clearChatHistory,
  deleteDocument,
  fetchChatHistory,
  fetchDocuments,
  fetchStatus,
  uploadDocument,
} from './api/client';
import { ChatWindow } from './components/ChatWindow';
import { Composer } from './components/Composer';
import { Dropzone } from './components/Dropzone';
import { Sidebar } from './components/Sidebar';
import { Toast } from './components/Toast';
import type { ChatMessage, DocumentSummary } from './types';

const DEFAULT_MODE_NOTE =
  'Upload files to begin. Text is extracted locally by this server.';

function nextMessageId(): string {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

export function App() {
  const [documents, setDocuments] = useState<DocumentSummary[]>([]);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inChatMode, setInChatMode] = useState(false);
  const [question, setQuestion] = useState('');
  const [isSending, setIsSending] = useState(false);
  const [defaultModeNote, setDefaultModeNote] = useState(DEFAULT_MODE_NOTE);
  const [uploadNote, setUploadNote] = useState<string | null>(null);
  const [toastState, setToastState] = useState({ message: '', visible: false });

  const fileInputRef = useRef<HTMLInputElement>(null);
  const questionInputRef = useRef<HTMLInputElement>(null);
  const toastTimerRef = useRef<number | undefined>(undefined);

  const showToast = useCallback((message: string) => {
    setToastState({ message, visible: true });
    window.clearTimeout(toastTimerRef.current);
    toastTimerRef.current = window.setTimeout(() => {
      setToastState((prev) => ({ ...prev, visible: false }));
    }, 2800);
  }, []);

  const refreshDocuments = useCallback(async () => {
    const docs = await fetchDocuments();
    setDocuments(docs);
  }, []);

  useEffect(() => {
    let active = true;

    async function initialize() {
      try {
        const [docs, turns] = await Promise.all([
          fetchDocuments(),
          fetchChatHistory(),
        ]);
        if (!active) return;
        setDocuments(docs);
        if (turns.length > 0) {
          setInChatMode(true);
          setMessages(
            turns.flatMap((turn) => [
              {
                id: nextMessageId(),
                role: 'user',
                text: turn.question,
                sources: [],
              },
              {
                id: nextMessageId(),
                role: 'assistant',
                text: turn.answer,
                sources: turn.sources ?? [],
              },
            ]),
          );
        }
      } catch {
        if (active) {
          showToast('Could not connect to the server. Refresh after starting it.');
        }
      }

      try {
        const status = await fetchStatus();
        if (!active) return;
        setDefaultModeNote(
          status.generation === 'openai'
            ? `Hybrid search · generated with ${status.model} · citations open source passages.`
            : 'Hybrid search · cited extractive answers · no API key or credits needed. First upload downloads a small local embedding model.',
        );
      } catch {
        // Ignore status note failures
      }
    }

    void initialize();

    return () => {
      active = false;
      window.clearTimeout(toastTimerRef.current);
    };
  }, [showToast]);

  const handleUploadFiles = async (files: File[]) => {
    if (!files.length) return;
    for (const file of files) {
      setUploadNote(`Reading and indexing ${file.name} locally…`);
      try {
        const doc = await uploadDocument(file);
        showToast(`${doc.name} added · ${doc.chunks} passages`);
      } catch (error) {
        const msg = error instanceof Error ? error.message : 'Upload failed.';
        showToast(`${file.name}: ${msg}`);
      }
    }
    setUploadNote(null);
    try {
      await refreshDocuments();
    } catch {
      showToast('Could not refresh documents.');
    }
  };

  const handleDeleteDocument = async (doc: DocumentSummary) => {
    try {
      await deleteDocument(doc.id);
      await refreshDocuments();
      showToast('Document removed.');
    } catch {
      showToast('Could not remove this document.');
    }
  };

  const handleSubmitQuestion = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmed = question.trim();
    if (!trimmed) return;
    if (documents.length === 0) {
      showToast('Add at least one document first.');
      return;
    }

    setInChatMode(true);
    setQuestion('');
    setIsSending(true);

    const userMsg: ChatMessage = {
      id: nextMessageId(),
      role: 'user',
      text: trimmed,
      sources: [],
    };
    const pendingId = nextMessageId();
    const pendingMsg: ChatMessage = {
      id: pendingId,
      role: 'assistant',
      text: 'Searching your sources…',
      sources: [],
      pending: true,
    };

    setMessages((prev) => [...prev, userMsg, pendingMsg]);

    try {
      const result = await askQuestion(trimmed);
      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === pendingId
            ? {
                id: pendingId,
                role: 'assistant',
                text: result.answer,
                sources: result.sources ?? [],
              }
            : msg,
        ),
      );
    } catch (error) {
      const msg = error instanceof Error ? error.message : 'The request failed.';
      setMessages((prev) =>
        prev.map((item) =>
          item.id === pendingId
            ? { id: pendingId, role: 'assistant', text: msg, sources: [] }
            : item,
        ),
      );
    } finally {
      setIsSending(false);
    }
  };

  const handleClearHistory = async () => {
    try {
      await clearChatHistory();
      setMessages([]);
      setInChatMode(false);
      showToast('Conversation cleared.');
    } catch (error) {
      const msg =
        error instanceof Error ? error.message : 'Could not clear the conversation.';
      showToast(msg);
    }
  };

  const handleSelectSuggestion = (suggested: string) => {
    setQuestion(suggested);
    questionInputRef.current?.focus();
  };

  const triggerFilePicker = () => {
    fileInputRef.current?.click();
  };

  return (
    <div className="shell">
      <Sidebar documents={documents} onDeleteDocument={handleDeleteDocument} />

      <main className="main">
        <header className="topbar">
          <span>
            Workspace <i>/</i> <b>Ask your library</b>
          </span>
          <span className="session">
            <i /> LOCAL SESSION
          </span>
        </header>

        <section className="workspace">
          {!inChatMode ? (
            <Dropzone
              onBrowseClick={triggerFilePicker}
              onFilesDropped={handleUploadFiles}
              onSelectSuggestion={handleSelectSuggestion}
            />
          ) : (
            <ChatWindow messages={messages} onClearHistory={handleClearHistory} />
          )}
        </section>

        <Composer
          ref={questionInputRef}
          question={question}
          isSending={isSending}
          modeNote={uploadNote ?? defaultModeNote}
          onQuestionChange={setQuestion}
          onAttachClick={triggerFilePicker}
          onSubmit={handleSubmitQuestion}
        />

        <input
          ref={fileInputRef}
          id="file-input"
          type="file"
          accept=".pdf,.txt,.md,.markdown,application/pdf,text/plain,text/markdown"
          multiple
          hidden
          onChange={(event) => {
            const files = Array.from(event.target.files ?? []);
            event.target.value = '';
            void handleUploadFiles(files);
          }}
        />
      </main>

      <Toast message={toastState.message} visible={toastState.visible} />
    </div>
  );
}

export default App;
