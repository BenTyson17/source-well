import type { DocumentSummary } from '../types';

interface DocumentListProps {
  documents: DocumentSummary[];
  onDelete: (doc: DocumentSummary) => void;
}

export function DocumentList({ documents, onDelete }: DocumentListProps) {
  if (!documents.length) {
    return (
      <div className="documents" id="documents">
        <p className="empty-docs">
          Documents you add
          <br />
          will appear here.
        </p>
      </div>
    );
  }

  return (
    <div className="documents" id="documents">
      {documents.map((docInfo) => {
        const ext = docInfo.name.split('.').pop()?.slice(0, 3).toUpperCase() || 'DOC';
        return (
          <div className="doc" key={docInfo.id}>
            <span className="doc-badge">{ext}</span>
            <span className="doc-name" title={docInfo.name}>
              {docInfo.name}
            </span>
            <button
              className="delete-doc"
              type="button"
              aria-label={`Remove ${docInfo.name}`}
              onClick={() => onDelete(docInfo)}
            >
              ×
            </button>
          </div>
        );
      })}
    </div>
  );
}
