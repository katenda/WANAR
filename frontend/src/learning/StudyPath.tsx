import { LearningModule, LearningPath } from "../api";
import { bookThemeClass } from "./bookTheme";
import "./StudyPath.css";

type Props = {
  path: LearningPath | null;
  loading: boolean;
  onStartModule: (id: number) => void;
  onCompleteModule: (id: number) => void;
  onAskQuestion: (question: string, sourceType: string) => void;
  onTakeQuiz: (moduleId: number, title: string) => void;
  chatLoading: boolean;
};

function statusIcon(status: string, isActive: boolean): string {
  if (status === "completed") return "✓";
  if (isActive || status === "in_progress") return "→";
  return "○";
}

export default function StudyPath({
  path,
  loading,
  onStartModule,
  onCompleteModule,
  onAskQuestion,
  onTakeQuiz,
  chatLoading,
}: Props) {
  if (loading || !path) {
    return (
      <aside className="study-path">
        <div className="path-header">
          <h2>Study path</h2>
        </div>
        <p className="path-loading">Loading your lessons…</p>
      </aside>
    );
  }

  const activeModule = path.modules.find((m) => m.is_active);

  return (
    <aside className="study-path">
      <div className="path-header">
        <h2>Study path</h2>
        <p className="path-progress">
          {path.completed_modules} of {path.total_modules} lessons · {path.percent_complete}%
        </p>
        <div className="path-bar">
          <div className="path-bar-fill" style={{ width: `${path.percent_complete}%` }} />
        </div>
      </div>

      <div className="path-scroll">
      {activeModule && (
        <section className={`current-lesson ${bookThemeClass(activeModule.source_type)}`}>
          <h3>Current lesson · {activeModule.source_type_label}</h3>
          <p className="lesson-title">{activeModule.title}</p>
          <p className="lesson-summary">{activeModule.summary}</p>
          {activeModule.objectives.length > 0 && (
            <ul className="lesson-objectives">
              {activeModule.objectives.map((o) => (
                <li key={o}>{o}</li>
              ))}
            </ul>
          )}
          <div className="lesson-actions">
            {activeModule.suggested_questions.slice(0, 2).map((q) => (
              <button
                key={q}
                type="button"
                className="lesson-q"
                onClick={() => onAskQuestion(q, activeModule.source_type)}
                disabled={chatLoading}
              >
                {q}
              </button>
            ))}
            {activeModule.quiz_count > 0 && (
              <button
                type="button"
                className="quiz-btn"
                onClick={() => onTakeQuiz(activeModule.id, activeModule.title)}
                disabled={chatLoading}
              >
                {activeModule.quiz_best
                  ? `Retake quiz (${activeModule.quiz_best.score}/${activeModule.quiz_best.total})`
                  : `Take quiz (${activeModule.quiz_count} questions)`}
              </button>
            )}
            {activeModule.status !== "completed" && (
              <button
                type="button"
                className="complete-btn"
                onClick={() => onCompleteModule(activeModule.id)}
                disabled={chatLoading}
              >
                Mark lesson complete
              </button>
            )}
          </div>
        </section>
      )}

      <ol className="module-list">
        {path.modules.map((m: LearningModule) => (
          <li
            key={m.id}
            className={`module-item ${m.status} ${m.is_active ? "active" : ""} ${bookThemeClass(m.source_type)}`}
          >
            <button
              type="button"
              className="module-btn"
              onClick={() => onStartModule(m.id)}
              disabled={chatLoading}
            >
              <span className="module-icon">{statusIcon(m.status, m.is_active)}</span>
              <span className="module-text">
                <span className="module-title">{m.title}</span>
                <span className="module-book">{m.source_type_label}</span>
              </span>
            </button>
          </li>
        ))}
      </ol>
      </div>
    </aside>
  );
}
