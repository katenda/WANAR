import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { useAuth } from "./auth/AuthContext";
import AuthScreen from "./auth/AuthScreen";
import {
  ChatIntent,
  ChatSessionSummary,
  completeModule,
  createChatSession,
  fetchChatSession,
  fetchChatSessions,
  fetchHealth,
  fetchKnowledgeBase,
  fetchLearningPath,
  KnowledgeBase,
  LearningPath,
  QuizResult,
  sendChat,
  Source,
  startModule,
} from "./api";
import BookLibrary from "./learning/BookLibrary";
import ChatHistory from "./learning/ChatHistory";
import Onboarding from "./learning/Onboarding";
import QuizPanel from "./learning/QuizPanel";
import { bookThemeClass } from "./learning/bookTheme";
import "./learning/bookTheme.css";
import StudyPath from "./learning/StudyPath";
import "./App.css";

type Health = Awaited<ReturnType<typeof fetchHealth>>;

type Message = {
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
  grounded?: boolean;
  intent?: ChatIntent;
};

function intentLabel(intent?: ChatIntent): string | null {
  if (!intent || intent === "study") return null;
  const labels: Record<string, string> = {
    greeting: "welcome",
    help: "guide",
    thanks: "reply",
    goodbye: "farewell",
  };
  return labels[intent] ?? null;
}

function SourceList({ sources }: { sources: Source[] }) {
  if (!sources.length) return null;
  return (
    <details className="sources">
      <summary>{sources.length} source{sources.length !== 1 ? "s" : ""}</summary>
      <ul>
        {sources.map((s, i) => (
          <li key={i}>
            <strong>{s.document}</strong>
            {s.page_label && <> · p. {s.page_label}</>}
            {s.section_title && <> · {s.section_title}</>}
            {s.excerpt && <p className="source-excerpt">{s.excerpt}</p>}
          </li>
        ))}
      </ul>
    </details>
  );
}

export default function App() {
  const { token, learner, loading: authLoading, logout } = useAuth();
  const [health, setHealth] = useState<Health | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [knowledgeBase, setKnowledgeBase] = useState<KnowledgeBase | null>(null);
  const [learningPath, setLearningPath] = useState<LearningPath | null>(null);
  const [pathLoading, setPathLoading] = useState(false);
  const [chatSessions, setChatSessions] = useState<ChatSessionSummary[]>([]);
  const [sessionsLoading, setSessionsLoading] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sourceFilter, setSourceFilter] = useState("all");
  const [sessionId, setSessionId] = useState<number | null>(null);
  const [quizModuleId, setQuizModuleId] = useState<number | null>(null);
  const [quizModuleTitle, setQuizModuleTitle] = useState("");
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const loadPath = useCallback(async () => {
    if (!token) return;
    setPathLoading(true);
    try {
      const path = await fetchLearningPath(token);
      setLearningPath(path);
      const active = path.modules.find((m) => m.is_active);
      if (active) setSourceFilter(active.source_type);
    } catch {
      /* ignore */
    } finally {
      setPathLoading(false);
    }
  }, [token]);

  const loadSessions = useCallback(async () => {
    if (!token) return;
    setSessionsLoading(true);
    try {
      const sessions = await fetchChatSessions();
      setChatSessions(sessions);
    } catch {
      /* ignore */
    } finally {
      setSessionsLoading(false);
    }
  }, [token]);

  useEffect(() => {
    fetchHealth()
      .then(setHealth)
      .catch((e: Error) => setHealthError(e.message));
  }, []);

  useEffect(() => {
    if (!token) return;
    fetchKnowledgeBase().then(setKnowledgeBase).catch(() => {});
    loadPath();
    loadSessions();
  }, [token, loadPath, loadSessions]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const ask = useCallback(
    async (text: string, filterOverride?: string) => {
      if (!text.trim() || loading || !token) return;
      const filter = filterOverride ?? sourceFilter;
      setInput("");
      setMessages((prev) => [...prev, { role: "user", content: text }]);
      setLoading(true);
      try {
        const res = await sendChat(text, filter, sessionId);
        if (res.session_id) {
          setSessionId(res.session_id);
          loadSessions();
        }
        setMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            content: res.answer,
            sources: res.sources,
            grounded: res.grounded,
            intent: res.intent,
          },
        ]);
      } catch (err) {
        const msg = err instanceof Error ? err.message : "Request failed";
        setMessages((prev) => [
          ...prev,
          { role: "assistant", content: `Error: ${msg}` },
        ]);
      } finally {
        setLoading(false);
      }
    },
    [loading, token, sourceFilter, sessionId, loadSessions],
  );

  async function handleStartModule(id: number) {
    if (!token) return;
    const path = await startModule(id, token);
    setLearningPath(path);
    const mod = path.modules.find((m) => m.id === id);
    if (mod) setSourceFilter(mod.source_type);
  }

  async function handleCompleteModule(id: number) {
    if (!token) return;
    const path = await completeModule(id, token);
    setLearningPath(path);
    const next = path.modules.find((m) => m.is_active);
    if (next) {
      setSourceFilter(next.source_type);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: `Great work! Next up: "${next.title}". ${next.summary}\n\nTake the quiz when ready, or ask me a question from this lesson.`,
        },
      ]);
    }
  }

  async function handleResumeSession(id: number) {
    try {
      const detail = await fetchChatSession(id);
      setSessionId(id);
      setMessages(
        detail.messages.map((m) => ({
          role: m.role,
          content: m.content,
          sources: m.sources,
        })),
      );
    } catch {
      /* ignore */
    }
  }

  async function handleNewChat() {
    try {
      const session = await createChatSession();
      setSessionId(session.id);
      setMessages([]);
      loadSessions();
    } catch {
      /* ignore */
    }
  }

  function handleOpenQuiz(moduleId: number, title: string) {
    setQuizModuleId(moduleId);
    setQuizModuleTitle(title);
  }

  function handleQuizComplete(result: QuizResult) {
    if (result.learning_path) {
      setLearningPath(result.learning_path);
    } else {
      loadPath();
    }
    if (result.passed) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: `You scored ${result.score}/${result.total} on the lesson quiz — well done! Review any missed topics, then mark the lesson complete when you're ready.`,
        },
      ]);
    }
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    ask(input);
  }

  if (authLoading) {
    return <div className="app-loading">Loading…</div>;
  }

  if (!token || !learner) {
    return <AuthScreen />;
  }

  const showOnboarding = !learner.onboarding_completed;
  const activeModule = learningPath?.modules.find((m) => m.is_active);

  return (
    <div className="app">
      {showOnboarding && <Onboarding />}
      {quizModuleId && (
        <QuizPanel
          moduleId={quizModuleId}
          moduleTitle={quizModuleTitle}
          onClose={() => setQuizModuleId(null)}
          onComplete={handleQuizComplete}
        />
      )}

      <header className="dash-header">
        <div className="dash-brand">
          <div className="brand-mark">W</div>
          <div>
            <h1>WANAR Practice</h1>
            <p className="subtitle">
              Washington State Caregiver Certification · Guided Study
            </p>
          </div>
        </div>

        <div className="dash-stats">
          {learningPath && (
            <div className="stat-pill">
              <span className="stat-label">Progress</span>
              <span className="stat-value">{learningPath.percent_complete}%</span>
            </div>
          )}
          {activeModule && (
            <div className="stat-pill accent">
              <span className="stat-label">Lesson</span>
              <span className="stat-value">{activeModule.order}/{learningPath?.total_modules}</span>
            </div>
          )}
          {health && (
            <div className={`stat-pill ${health.openai_configured ? "ok" : "warn"}`}>
              <span className="stat-dot" />
              <span className="stat-value">{health.openai_configured ? "Tutor online" : "Offline"}</span>
            </div>
          )}
        </div>

        <div className="dash-user">
          <div className="user-chip">
            <span className="user-avatar">
              {(learner.display_name || learner.phone_display || "?")[0].toUpperCase()}
            </span>
            <span className="user-name">{learner.display_name || learner.phone_display}</span>
          </div>
          <button type="button" className="logout-btn" onClick={logout}>
            Sign out
          </button>
        </div>
      </header>

      {healthError && <p className="status-error">{healthError}</p>}

      <div className="dash-grid">
        <div className="left-column">
          <StudyPath
            path={learningPath}
            loading={pathLoading}
            onStartModule={handleStartModule}
            onCompleteModule={handleCompleteModule}
            onAskQuestion={(q, st) => {
              setSourceFilter(st);
              ask(q, st);
            }}
            onTakeQuiz={handleOpenQuiz}
            chatLoading={loading}
          />
        </div>

        <main className="main-panel">
          {activeModule && (
            <div className={`lesson-banner ${bookThemeClass(activeModule.source_type)}`}>
              <div>
                <span className="lesson-label">{activeModule.source_type_label}</span>
                <strong>{activeModule.title}</strong>
              </div>
              <div className="lesson-banner-actions">
                {activeModule.quiz_best && (
                  <span className="quiz-badge">
                    Quiz {activeModule.quiz_best.score}/{activeModule.quiz_best.total}
                  </span>
                )}
                {activeModule.quiz_count > 0 && (
                  <button
                    type="button"
                    className="banner-quiz-btn"
                    onClick={() => handleOpenQuiz(activeModule.id, activeModule.title)}
                  >
                    Take quiz
                  </button>
                )}
              </div>
            </div>
          )}

          <section
            className={`chat ${
              sourceFilter !== "all" ? bookThemeClass(sourceFilter) : ""
            }`}
          >
            <div className="chat-toolbar">
              <h2>Ask your tutor</h2>
              <label className="filter">
                Book
                <select
                  value={sourceFilter}
                  onChange={(e) => setSourceFilter(e.target.value)}
                  disabled={loading}
                >
                  {(knowledgeBase?.filters ?? [{ value: "all", label: "All books" }]).map(
                    (f) => (
                      <option key={f.value} value={f.value}>
                        {f.label}
                      </option>
                    ),
                  )}
                </select>
              </label>
            </div>

            <div className="messages">
              {messages.length === 0 && (
                <div className="welcome">
                  <p>
                    I&apos;ll teach you step by step from the official WA curriculum. Say{" "}
                    <button
                      type="button"
                      className="hint-btn"
                      onClick={() => ask("hi")}
                    >
                      hi
                    </button>{" "}
                    to begin, take a lesson quiz, or use a suggested question.
                  </p>
                  {activeModule && (
                    <div className="quick-questions">
                      {activeModule.suggested_questions.map((q) => (
                        <button
                          key={q}
                          type="button"
                          className="chip"
                          onClick={() => ask(q, activeModule.source_type)}
                          disabled={loading}
                        >
                          {q}
                        </button>
                      ))}
                      {activeModule.quiz_count > 0 && (
                        <button
                          type="button"
                          className="chip quiz-chip"
                          onClick={() =>
                            handleOpenQuiz(activeModule.id, activeModule.title)
                          }
                          disabled={loading}
                        >
                          Take lesson quiz ({activeModule.quiz_count} questions)
                        </button>
                      )}
                    </div>
                  )}
                </div>
              )}
              {messages.map((m, i) => (
                <div key={i} className={`message ${m.role}`}>
                  <div className="message-role">
                    {m.role === "user" ? "you" : "tutor"}
                    {intentLabel(m.intent) && (
                      <span className="badge intent">{intentLabel(m.intent)}</span>
                    )}
                    {m.role === "assistant" &&
                      m.intent === "study" &&
                      m.grounded === false && (
                        <span className="badge ungrounded">low context</span>
                      )}
                  </div>
                  <div className="message-body">{m.content}</div>
                  {m.sources && m.sources.length > 0 && (
                    <SourceList sources={m.sources} />
                  )}
                </div>
              ))}
              {loading && (
                <div className="message assistant">
                  <div className="message-role">tutor</div>
                  <div className="message-body typing">Thinking…</div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>

            <form className="chat-form" onSubmit={handleSubmit}>
              <input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about your current lesson…"
                disabled={loading}
              />
              <button type="submit" disabled={loading || !input.trim()}>
                Send
              </button>
            </form>
          </section>
        </main>

        <div className="right-column">
          {knowledgeBase && knowledgeBase.documents.length > 0 && (
            <BookLibrary documents={knowledgeBase.documents} />
          )}
          <ChatHistory
            sessions={chatSessions}
            activeSessionId={sessionId}
            loading={sessionsLoading}
            onSelect={handleResumeSession}
            onNewChat={handleNewChat}
          />
        </div>
      </div>

      <p className="disclaimer">
        Study aid only. Verify answers with official DSHS and Department of Health materials.
      </p>
    </div>
  );
}
