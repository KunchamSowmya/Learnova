
import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";

import {
  startAssessment,
  getAttemptQuestions,
  submitAssessment,
  getAssessmentResult,
} from "../../services/assessmentService";

function AssessmentAttempt() {
  const { assessmentId } = useParams();
  const navigate = useNavigate();

  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [remainingSeconds, setRemainingSeconds] = useState(0);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [resultPending, setResultPending] = useState(false);

  // Load released result first, otherwise load assessment
  useEffect(() => {
    let isMounted = true;

    const loadAttempt = async () => {
      try {
        setLoading(true);
        setError("");
        setResultPending(false);

        // Check whether a released result already exists
        try {
          const resultData = await getAssessmentResult(assessmentId);

          if (isMounted) {
            setResult(resultData);
          }

          return;
        } catch (resultError) {
          console.log(
            "Result not available yet:",
            resultError.response?.data || resultError
          );
        }

        // No released result: load the assessment attempt
        await startAssessment(assessmentId);

        const data = await getAttemptQuestions(assessmentId);

        if (!isMounted) return;

        setQuestions(data.questions || []);
        setRemainingSeconds(
          Math.max(0, data.remaining_seconds || 0)
        );
      } catch (err) {
        console.error(
          "Assessment loading error:",
          err.response?.data || err
        );

        if (isMounted) {
          setError(
            err.response?.data?.detail ||
              "Unable to load assessment. Please try again."
          );
        }
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    };

    loadAttempt();

    return () => {
      isMounted = false;
    };
  }, [assessmentId]);

  // Countdown timer
  useEffect(() => {
    if (
      loading ||
      result ||
      resultPending ||
      error ||
      remainingSeconds <= 0
    ) {
      return;
    }

    const timer = setInterval(() => {
      setRemainingSeconds((previous) =>
        Math.max(0, previous - 1)
      );
    }, 1000);

    return () => clearInterval(timer);
  }, [
    loading,
    result,
    resultPending,
    error,
    remainingSeconds,
  ]);

  // Format timer
  const formatTime = (seconds) => {
    const minutes = Math.floor(seconds / 60);
    const remaining = seconds % 60;

    return `${String(minutes).padStart(2, "0")}:${String(
      remaining
    ).padStart(2, "0")}`;
  };

  // Handle answer selection
  const handleAnswerChange = (questionId, selectedAnswer) => {
    setAnswers((previous) => ({
      ...previous,
      [questionId]: selectedAnswer,
    }));

    setError("");
  };

  // Submit assessment
  const handleSubmit = async () => {
    if (submitting || result || resultPending) return;

    const unansweredQuestions = questions.filter(
      (question) => !answers[question.id]
    );

    if (unansweredQuestions.length > 0) {
      setError(
        `Please answer all questions. ${unansweredQuestions.length} question(s) remaining.`
      );
      return;
    }

    if (remainingSeconds <= 0) {
      setError("Your assessment time has expired.");
      return;
    }

    try {
      setSubmitting(true);
      setError("");

      const formattedAnswers = questions.map((question) => ({
        question_id: Number(question.id),
        selected_answer: answers[question.id],
      }));

      // Submit answers
      const submissionResponse = await submitAssessment(
        assessmentId,
        formattedAnswers
      );

      console.log("Submission response:", submissionResponse);

      // If submission already contains the score, display it
      if (
        submissionResponse.score !== undefined &&
        submissionResponse.total_marks !== undefined
      ) {
        setResult(submissionResponse);
        return;
      }

      // Otherwise fetch the released result
      try {
        const resultData = await getAssessmentResult(assessmentId);

        setResult(resultData);
      } catch (resultError) {
        console.log(
          "Result is not released:",
          resultError.response?.data || resultError
        );

        setResultPending(true);
      }
    } catch (err) {
      console.error(
        "Submission error:",
        err.response?.data || err
      );

      const detail = err.response?.data?.detail;

      setError(
        typeof detail === "string"
          ? detail
          : Array.isArray(detail)
          ? detail.map((item) => item.msg).join(", ")
          : "Unable to submit assessment. Please try again."
      );
    } finally {
      setSubmitting(false);
    }
  };

  // Loading screen
  if (loading) {
    return (
      <div style={styles.center}>
        <h2>Loading assessment...</h2>
      </div>
    );
  }

  // Assessment unavailable
  if (error && questions.length === 0 && !result) {
    return (
      <div style={styles.container}>
        <h2>Assessment unavailable</h2>

        <p style={styles.error}>{error}</p>

        <button
          style={styles.backButton}
          onClick={() => navigate(-1)}
        >
          Go Back
        </button>
      </div>
    );
  }

  // Released result screen
  if (result) {
    const percentage = Number(result.percentage ?? 0);
    const passed = result.passed === true;

    return (
      <div style={styles.container}>
        <div style={styles.resultCard}>
          <h1>Assessment Result</h1>

          <h2>
            {result.assessment_title || "Assessment"}
          </h2>

          <div style={styles.score}>
            {result.score} / {result.total_marks}
          </div>

          <h2>{percentage}%</h2>

          <div
            style={{
              ...styles.progressTrack,
            }}
          >
            <div
              style={{
                ...styles.progressFill,
                width: `${Math.min(100, Math.max(0, percentage))}%`,
              }}
            />
          </div>

          <div
            style={{
              ...styles.status,
              background: passed ? "#dcfce7" : "#fee2e2",
              color: passed ? "#166534" : "#991b1b",
            }}
          >
            {passed ? "Passed" : "Not Passed"}
          </div>

          <p>
            <strong>Evaluated At:</strong>{" "}
            {result.evaluated_at
              ? new Date(result.evaluated_at).toLocaleString()
              : "Not available"}
          </p>

          <button
            style={styles.backButton}
            onClick={() => navigate(-1)}
          >
            Back to Assessments
          </button>
        </div>
      </div>
    );
  }

  // Result waiting for release
  if (resultPending) {
    return (
      <div style={styles.container}>
        <div style={styles.resultCard}>
          <h1>Assessment Submitted!</h1>

          <h3>Your answers were submitted successfully.</h3>

          <p>
            Your result is waiting for the instructor to release it.
          </p>

          <button
            style={styles.backButton}
            onClick={() => navigate(-1)}
          >
            Back to Assessments
          </button>
        </div>
      </div>
    );
  }

  // Assessment questions screen
  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <h1>Assessment</h1>

        <h2
          style={
            remainingSeconds <= 60
              ? styles.warning
              : styles.timer
          }
        >
          Time Remaining: {formatTime(remainingSeconds)}
        </h2>
      </div>

      <p style={styles.progressText}>
        Answered:{" "}
        {Object.values(answers).filter(Boolean).length} /{" "}
        {questions.length}
      </p>

      {error && (
        <p style={styles.error}>
          {error}
        </p>
      )}

      {questions.length === 0 ? (
        <p>No questions are available.</p>
      ) : (
        questions.map((question, index) => (
          <div
            key={question.id}
            style={styles.questionCard}
          >
            <h3>Question {index + 1}</h3>

            <p>{question.question_text}</p>

            {question.options?.map((option, optionIndex) => (
              <label
                key={optionIndex}
                style={styles.option}
              >
                <input
                  type="radio"
                  name={`question-${question.id}`}
                  value={option}
                  checked={answers[question.id] === option}
                  onChange={() =>
                    handleAnswerChange(question.id, option)
                  }
                  disabled={submitting}
                />

                <span>{option}</span>
              </label>
            ))}

            <p>
              <strong>Marks:</strong> {question.marks}
            </p>
          </div>
        ))
      )}

      <button
        style={{
          ...styles.submitButton,
          opacity:
            submitting || remainingSeconds <= 0 ? 0.6 : 1,
        }}
        onClick={handleSubmit}
        disabled={
          submitting ||
          remainingSeconds <= 0 ||
          questions.length === 0
        }
      >
        {submitting ? "Submitting..." : "Submit Assessment"}
      </button>
    </div>
  );
}

// Styles
const styles = {
  container: {
    maxWidth: "900px",
    margin: "auto",
    padding: "30px",
    fontFamily: "Arial, sans-serif",
  },

  center: {
    textAlign: "center",
    padding: "80px 20px",
  },

  header: {
    padding: "25px",
    background: "#eff6ff",
    borderRadius: "10px",
    marginBottom: "25px",
  },

  timer: {
    color: "#1e293b",
  },

  warning: {
    color: "#dc2626",
  },

  progressText: {
    marginBottom: "20px",
    fontWeight: "bold",
    color: "#475569",
  },

  questionCard: {
    padding: "22px",
    marginBottom: "20px",
    border: "1px solid #e2e8f0",
    borderRadius: "10px",
  },

  option: {
    display: "flex",
    gap: "10px",
    alignItems: "center",
    padding: "10px",
    cursor: "pointer",
  },

  submitButton: {
    width: "100%",
    padding: "14px",
    background: "#0d9488",
    color: "white",
    border: "none",
    borderRadius: "7px",
    cursor: "pointer",
    marginTop: "15px",
    fontSize: "16px",
  },

  backButton: {
    padding: "12px 20px",
    background: "#2563eb",
    color: "white",
    border: "none",
    borderRadius: "6px",
    cursor: "pointer",
  },

  resultCard: {
    textAlign: "center",
    padding: "40px",
    background: "#f0fdf4",
    borderRadius: "12px",
  },

  score: {
    fontSize: "42px",
    fontWeight: "bold",
    margin: "20px 0",
    color: "#1d4ed8",
  },

  progressTrack: {
    width: "100%",
    height: "10px",
    background: "#e2e8f0",
    borderRadius: "10px",
    overflow: "hidden",
    margin: "20px 0",
  },

  progressFill: {
    height: "100%",
    background: "#2563eb",
    borderRadius: "10px",
  },

  status: {
    display: "inline-block",
    padding: "10px 20px",
    borderRadius: "20px",
    fontWeight: "bold",
    margin: "10px 0",
  },

  error: {
    color: "#dc2626",
    background: "#fef2f2",
    padding: "12px",
    borderRadius: "6px",
    marginBottom: "15px",
  },
};

export default AssessmentAttempt;
