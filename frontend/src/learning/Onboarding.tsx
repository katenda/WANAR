import { useState } from "react";
import { useAuth } from "../auth/AuthContext";
import "./Onboarding.css";

export default function Onboarding() {
  const { learner, finishOnboarding } = useAuth();
  const [step, setStep] = useState(0);
  const [submitting, setSubmitting] = useState(false);

  const steps = [
    {
      title: `Welcome${learner?.display_name ? `, ${learner.display_name}` : ""}!`,
      body: (
        <>
          <p>
            You&apos;re preparing for Washington State caregiver certification. I&apos;ll be
            your personal tutor — guiding you through every lesson in order.
          </p>
          <p>We cover three official DSHS books:</p>
          <ul>
            <li>Fundamentals of Caregiving</li>
            <li>Mental Health Level 1</li>
            <li>Dementia Level 1</li>
          </ul>
        </>
      ),
    },
    {
      title: "How your study path works",
      body: (
        <>
          <ol>
            <li>
              <strong>Follow the lessons</strong> on the left — 11 steps from basics to exam
              review.
            </li>
            <li>
              <strong>Ask me anything</strong> in the chat. I answer from the official curriculum
              with page citations.
            </li>
            <li>
              <strong>Mark lessons complete</strong> when you feel ready — I&apos;ll move you to
              the next topic.
            </li>
          </ol>
          <p>Take it at your own pace. Say &quot;hi&quot; anytime if you need help.</p>
        </>
      ),
    },
    {
      title: "Ready to begin?",
      body: (
        <>
          <p>
            Your first lesson is <strong>Welcome &amp; Your Role as a Caregiver</strong>.
          </p>
          <p>
            Tap suggested questions, or type your own. I&apos;ll teach step by step and check
            your understanding along the way.
          </p>
        </>
      ),
    },
  ];

  async function handleStart() {
    setSubmitting(true);
    try {
      await finishOnboarding();
    } finally {
      setSubmitting(false);
    }
  }

  const current = steps[step];

  return (
    <div className="onboarding-overlay">
      <div className="onboarding-card">
        <p className="onboarding-step">
          Step {step + 1} of {steps.length}
        </p>
        <h2>{current.title}</h2>
        <div className="onboarding-body">{current.body}</div>
        <div className="onboarding-actions">
          {step > 0 && (
            <button type="button" className="secondary" onClick={() => setStep(step - 1)}>
              Back
            </button>
          )}
          {step < steps.length - 1 ? (
            <button type="button" onClick={() => setStep(step + 1)}>
              Next
            </button>
          ) : (
            <button type="button" onClick={handleStart} disabled={submitting}>
              {submitting ? "Starting…" : "Start lesson 1"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
