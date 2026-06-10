import { useEffect, useState } from "react";
import {
  fetchModuleQuiz,
  QuizQuestion,
  QuizResult,
  submitModuleQuiz,
} from "../api";
import "./QuizPanel.css";

type Props = {
  moduleId: number;
  moduleTitle: string;
  onClose: () => void;
  onComplete: (result: QuizResult) => void;
};

export default function QuizPanel({ moduleId, moduleTitle, onClose, onComplete }: Props) {
  const [questions, setQuestions] = useState<QuizQuestion[]>([]);
  const [answers, setAnswers] = useState<number[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<QuizResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    fetchModuleQuiz(moduleId)
      .then((data) => {
        setQuestions(data.questions);
        setAnswers(data.questions.map(() => -1));
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  }, [moduleId]);

  function selectAnswer(qIndex: number, optionIndex: number) {
    setAnswers((prev) => {
      const next = [...prev];
      next[qIndex] = optionIndex;
      return next;
    });
  }

  async function handleSubmit() {
    if (answers.some((a) => a < 0)) {
      setError("Please answer every question.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const res = await submitModuleQuiz(moduleId, answers);
      setResult(res);
      onComplete(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Submit failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="quiz-overlay" onClick={onClose}>
      <div className="quiz-panel" onClick={(e) => e.stopPropagation()}>
        <header className="quiz-header">
          <div>
            <h2>Lesson quiz</h2>
            <p>{moduleTitle}</p>
          </div>
          <button type="button" className="quiz-close" onClick={onClose}>
            ×
          </button>
        </header>

        {loading && <p className="quiz-status">Loading questions…</p>}
        {error && <p className="quiz-error">{error}</p>}

        {!loading && !result && questions.length > 0 && (
          <>
            <ol className="quiz-questions">
              {questions.map((q, qi) => (
                <li key={q.id}>
                  <p className="quiz-q">{q.question}</p>
                  <div className="quiz-options">
                    {q.options.map((opt, oi) => (
                      <label key={oi} className={answers[qi] === oi ? "selected" : ""}>
                        <input
                          type="radio"
                          name={`q-${q.id}`}
                          checked={answers[qi] === oi}
                          onChange={() => selectAnswer(qi, oi)}
                        />
                        {opt}
                      </label>
                    ))}
                  </div>
                </li>
              ))}
            </ol>
            <button
              type="button"
              className="quiz-submit"
              onClick={handleSubmit}
              disabled={submitting}
            >
              {submitting ? "Checking…" : "Submit answers"}
            </button>
          </>
        )}

        {result && (
          <div className={`quiz-result ${result.passed ? "passed" : "retry"}`}>
            <h3>
              {result.passed ? "Great job!" : "Keep studying — try again!"}
            </h3>
            <p className="quiz-score">
              {result.score}/{result.total} correct ({result.percent}%)
            </p>
            <ul className="quiz-feedback">
              {result.results.map((r, i) => (
                <li key={r.id} className={r.correct ? "ok" : "miss"}>
                  <strong>Q{i + 1}:</strong> {r.correct ? "Correct" : "Incorrect"}
                  {!r.correct && r.explanation && <span> — {r.explanation}</span>}
                </li>
              ))}
            </ul>
            <button type="button" className="quiz-submit" onClick={onClose}>
              Back to lesson
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
