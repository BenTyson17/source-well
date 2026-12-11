import { useState, type DragEvent, type MouseEvent } from 'react';

interface DropzoneProps {
  onBrowseClick: () => void;
  onFilesDropped: (files: File[]) => void;
  onSelectSuggestion: (question: string) => void;
}

const SAMPLE_SUGGESTIONS = [
  {
    label: 'Find a policy detail',
    question: "Which days are the team's in-office collaboration days?",
  },
  {
    label: 'Summarize the library',
    question: 'What are the main topics in these documents?',
  },
];

export function Dropzone({
  onBrowseClick,
  onFilesDropped,
  onSelectSuggestion,
}: DropzoneProps) {
  const [isDragging, setIsDragging] = useState(false);

  const handleDragOver = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setIsDragging(false);
  };

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setIsDragging(false);
    const files = Array.from(event.dataTransfer.files);
    if (files.length) {
      onFilesDropped(files);
    }
  };

  const handleContainerClick = (event: MouseEvent<HTMLDivElement>) => {
    if (!(event.target as HTMLElement).closest('button')) {
      onBrowseClick();
    }
  };

  return (
    <div className="hero" id="hero">
      <div className="eyebrow">
        <span /> YOUR PERSONAL RESEARCH DESK
      </div>
      <h1>
        Good questions
        <br />
        find <em>good answers.</em>
      </h1>
      <p className="intro">
        Bring your documents together. Ask naturally.
        <br />
        Every answer points back to its source.
      </p>

      <div
        id="dropzone"
        className={`upload${isDragging ? ' drag' : ''}`}
        role="button"
        tabIndex={0}
        onClick={handleContainerClick}
        onKeyDown={(event) => {
          if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault();
            onBrowseClick();
          }
        }}
        onDragEnter={handleDragOver}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        <div className="upload-glyph">↑</div>
        <b>Start with your sources</b>
        <p>
          Drop files here, or{' '}
          <button
            id="browse"
            className="link-button"
            type="button"
            onClick={onBrowseClick}
          >
            browse files
          </button>
        </p>
        <div className="formats">
          <span>PDF</span>
          <span>TXT</span>
          <span>MD</span>
          <small>Up to 8 MB per file</small>
        </div>
      </div>

      <div className="suggestion-label">TRY A QUESTION</div>
      <div className="suggestions">
        {SAMPLE_SUGGESTIONS.map((item) => (
          <button
            key={item.question}
            type="button"
            onClick={() => onSelectSuggestion(item.question)}
          >
            {item.label} <span>↗</span>
          </button>
        ))}
      </div>
    </div>
  );
}
