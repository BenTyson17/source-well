import type { ChatMessage } from '../types';
import { Message } from './Message';

interface ChatWindowProps {
  messages: ChatMessage[];
  onClearHistory: () => void;
}

export function ChatWindow({ messages, onClearHistory }: ChatWindowProps) {
  return (
    <div className="chat" id="chat">
      <div className="chat-head">
        <div className="chat-title-row">
          <div>
            <div className="eyebrow">
              <span /> YOUR PERSONAL RESEARCH DESK
            </div>
            <h2>Ask your library.</h2>
          </div>
          <button
            id="clear-history"
            className="clear-history"
            type="button"
            onClick={onClearHistory}
          >
            Clear history
          </button>
        </div>
        <p>Answers are grounded in passages from your sources.</p>
      </div>

      <div id="messages" className="messages">
        {messages.map((message) => (
          <Message key={message.id} message={message} />
        ))}
      </div>
    </div>
  );
}
