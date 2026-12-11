import { forwardRef } from 'react';
import type { ChatSource } from '../types';

interface SourceCardProps {
  source: ChatSource;
  isOpen: boolean;
  onToggle: (open: boolean) => void;
}

export const SourceCard = forwardRef<HTMLDetailsElement, SourceCardProps>(
  function SourceCard({ source, isOpen, onToggle }, ref) {
    return (
      <details
        ref={ref}
        className="source-card"
        open={isOpen}
        onToggle={(event) => onToggle(event.currentTarget.open)}
      >
        <summary>
          Source {source.number} · {source.name} (passage {source.passage})
        </summary>
        <p>{source.text}</p>
      </details>
    );
  },
);
