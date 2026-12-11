import type { DocumentSummary } from '../types';
import { DocumentList } from './DocumentList';

interface SidebarProps {
  documents: DocumentSummary[];
  onDeleteDocument: (doc: DocumentSummary) => void;
}

export function Sidebar({ documents, onDeleteDocument }: SidebarProps) {
  return (
    <aside className="sidebar">
      <a className="brand" href="/">
        <span className="brand-mark">s</span>
        <span>
          <b>sourcewell</b>
          <small>DOCUMENT INTELLIGENCE</small>
        </span>
      </a>

      <div className="section-label">WORKSPACE</div>
      <div className="nav active">
        <span>✳</span> Ask your library
      </div>

      <div className="library-title">
        <span>YOUR SOURCES</span>
        <span id="doc-count">{documents.length}</span>
      </div>

      <DocumentList documents={documents} onDelete={onDeleteDocument} />

      <div className="sidebar-note">
        <span className="note-mark">●</span>
        <span>
          <b>Session isolated</b>
          <small>This browser has its own temporary library.</small>
        </span>
      </div>
    </aside>
  );
}
