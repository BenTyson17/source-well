import { forwardRef, type FormEvent } from 'react';

interface ComposerProps {
  question: string;
  isSending: boolean;
  modeNote: string;
  onQuestionChange: (value: string) => void;
  onAttachClick: () => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
}

export const Composer = forwardRef<HTMLInputElement, ComposerProps>(function Composer(
  { question, isSending, modeNote, onQuestionChange, onAttachClick, onSubmit },
  ref,
) {
  return (
    <footer className="composer-area">
      <form id="question-form" className="composer" onSubmit={onSubmit}>
        <button
          id="attach"
          className="plus"
          type="button"
          aria-label="Add sources"
          onClick={onAttachClick}
        >
          ＋
        </button>
        <input
          ref={ref}
          id="question"
          type="text"
          value={question}
          onChange={(event) => onQuestionChange(event.target.value)}
          placeholder="Ask a question about your documents…"
          autoComplete="off"
        />
        <button
          id="send"
          className="send"
          type="submit"
          aria-label="Send question"
          disabled={isSending}
        >
          →
        </button>
      </form>
      <p id="mode-note">{modeNote}</p>
    </footer>
  );
});
