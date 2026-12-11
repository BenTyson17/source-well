import { useEffect, useRef, useState } from 'react';
import type { ChatMessage } from '../types';
import { SourceCard } from './SourceCard';

interface MessageProps {
  message: ChatMessage;
}

export function Message({ message }: MessageProps) {
  const rowRef = useRef<HTMLDivElement>(null);
  const sourceRefs = useRef<Record<number, HTMLDetailsElement | null>>({});
  const [openSources, setOpenSources] = useState<Record<number, boolean>>({});

  useEffect(() => {
    rowRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }, []);

  const handleCitationClick = (sourceNumber: number) => {
    setOpenSources((prev) => ({ ...prev, [sourceNumber]: true }));
    requestAnimationFrame(() => {
      sourceRefs.current[sourceNumber]?.scrollIntoView({
        behavior: 'smooth',
        block: 'center',
      });
    });
  };

  if (message.role === 'user') {
    return (
      <div className="message user" ref={rowRef}>
        <div className="bubble">{message.text}</div>
        <span className="avatar">B</span>
      </div>
    );
  }

  const parts = message.text.split(/(\[\d+\])/g);

  return (
    <div className="message assistant" ref={rowRef}>
      <span className="avatar">✳</span>
      <div className={`bubble${message.pending ? ' typing' : ''}`}>
        <span className="answer-text">
          {parts.map((part, index) => {
            const match = part.match(/^\[(\d+)\]$/);
            if (!match) {
              return <span key={index}>{part}</span>;
            }
            const sourceNumber = Number(match[1]);
            return (
              <button
                key={index}
                type="button"
                className="citation-chip"
                aria-label={`Show source ${sourceNumber}`}
                onClick={() => handleCitationClick(sourceNumber)}
              >
                {part}
              </button>
            );
          })}
        </span>

        {message.sources.length > 0 && (
          <div className="source-list">
            {message.sources.map((source) => (
              <SourceCard
                key={source.number}
                ref={(el) => {
                  sourceRefs.current[source.number] = el;
                }}
                source={source}
                isOpen={Boolean(openSources[source.number])}
                onToggle={(open) =>
                  setOpenSources((prev) => ({ ...prev, [source.number]: open }))
                }
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
