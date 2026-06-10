import { ChatSessionSummary } from "../api";
import "./ChatHistory.css";

type Props = {
  sessions: ChatSessionSummary[];
  activeSessionId: number | null;
  loading: boolean;
  onSelect: (id: number) => void;
  onNewChat: () => void;
};

export default function ChatHistory({
  sessions,
  activeSessionId,
  loading,
  onSelect,
  onNewChat,
}: Props) {
  return (
    <aside className="chat-history-panel">
      <div className="history-header">
        <div>
          <h2>Conversations</h2>
          <p className="history-sub">Resume a past study chat</p>
        </div>
        <button type="button" className="new-chat-btn" onClick={onNewChat}>
          + New chat
        </button>
      </div>

      <div className="history-body">
        {loading && <p className="history-loading">Loading conversations…</p>}
        {!loading && sessions.length === 0 && (
          <div className="history-empty">
            <p>No conversations yet</p>
            <span>Say hi to your tutor to start your first session.</span>
          </div>
        )}
        <ul className="history-list">
          {sessions.map((s) => (
            <li key={s.id}>
              <button
                type="button"
                className={`history-item ${activeSessionId === s.id ? "active" : ""}`}
                onClick={() => onSelect(s.id)}
              >
                <span className="history-title">{s.title}</span>
                {s.preview && <span className="history-preview">{s.preview}</span>}
                <span className="history-meta">
                  {s.message_count} messages · {formatDate(s.updated_at)}
                </span>
              </button>
            </li>
          ))}
        </ul>
      </div>
    </aside>
  );
}

function formatDate(iso: string): string {
  const d = new Date(iso);
  const now = new Date();
  if (d.toDateString() === now.toDateString()) {
    return d.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
  }
  return d.toLocaleDateString([], { month: "short", day: "numeric" });
}
