
import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { getCourseAssessments } from "../../services/assessmentService";
import { getEnrolledCourses } from "../../services/courseService";

function StudentAssessments() {
  const { courseId } = useParams();
  const navigate = useNavigate();

  const [course, setCourse] = useState(null);
  const [assessments, setAssessments] = useState([]);
  const [search, setSearch] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    loadAssessments();
  }, [courseId]);

  const loadAssessments = async () => {
    try {
      setLoading(true);
      setError("");

      const [coursesData, assessmentsData] = await Promise.all([
        getEnrolledCourses(),
        getCourseAssessments(courseId),
      ]);

      const selectedCourse = coursesData.find(
        (item) => String(item.id) === String(courseId)
      );

      if (!selectedCourse) {
        setError("Course not found in your enrolled courses.");
        return;
      }

      setCourse(selectedCourse);

      const assessmentList = Array.isArray(assessmentsData)
        ? assessmentsData
        : assessmentsData?.assessments || [];

      const publishedAssessments = assessmentList
        .filter((assessment) => assessment.is_published === true)
        .sort(
          (a, b) =>
            new Date(b.created_at || 0) -
            new Date(a.created_at || 0)
        );

      setAssessments(publishedAssessments);
    } catch (err) {
      console.error("Assessment loading error:", err);

      setError(
        err.response?.data?.detail ||
        "Unable to load assessments. Please try again."
      );
    } finally {
      setLoading(false);
    }
  };

  const filteredAssessments = assessments.filter((assessment) =>
    assessment.title?.toLowerCase().includes(search.trim().toLowerCase())
  );

  const handleStart = (assessmentId) => {
    navigate(`/student/assessments/${assessmentId}`);
  };

  if (loading) {
    return (
      <div style={styles.center}>
        <h2>Loading assessments...</h2>
      </div>
    );
  }

  if (error) {
    return (
      <div style={styles.container}>
        <button
          style={styles.backButton}
          onClick={() => navigate(`/student/courses/${courseId}`)}
        >
          ← Back to Course
        </button>

        <p style={styles.error}>{error}</p>

        <button style={styles.retryButton} onClick={loadAssessments}>
          Try Again
        </button>
      </div>
    );
  }

  return (
    <div style={styles.container}>
      <button
        style={styles.backButton}
        onClick={() => navigate(`/student/courses/${courseId}`)}
      >
        ← Back to Course
      </button>

      <div style={styles.header}>
        <h1>Course Assessments</h1>
        <h2>{course?.title}</h2>
        <p>View and attempt your published assessments.</p>

        <p>
          <strong>Total Published Assessments:</strong>{" "}
          {assessments.length}
        </p>
      </div>

      <input
        type="text"
        placeholder="Search assessments..."
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        style={styles.search}
      />

      {filteredAssessments.length === 0 ? (
        <div style={styles.empty}>
          <h3>No assessments available</h3>
          <p>
            {assessments.length === 0
              ? "No published assessments were found for this course."
              : "No assessments match your search."}
          </p>
        </div>
      ) : (
        <div style={styles.grid}>
          {filteredAssessments.map((assessment) => (
            <div key={assessment.id} style={styles.card}>
              <h3>{assessment.title}</h3>

              <p>
                <strong>Duration:</strong>{" "}
                {assessment.duration_minutes} minutes
              </p>

              <p>
                <strong>Total Marks:</strong>{" "}
                {assessment.total_marks}
              </p>

              <p>
                <strong>Passing Marks:</strong>{" "}
                {assessment.passing_marks}
              </p>

              <span style={styles.publishedBadge}>
                Published
              </span>

              <button
                style={styles.startButton}
                onClick={() => handleStart(assessment.id)}
              >
                Start Assessment
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

const styles = {
  container: {
    maxWidth: "1100px",
    margin: "auto",
    padding: "35px",
    fontFamily: "Arial, sans-serif",
  },

  center: {
    textAlign: "center",
    padding: "80px 20px",
  },

  backButton: {
    padding: "10px 18px",
    background: "#64748b",
    color: "white",
    border: "none",
    borderRadius: "6px",
    cursor: "pointer",
    marginBottom: "25px",
  },

  header: {
    padding: "25px",
    background: "#eff6ff",
    borderRadius: "10px",
    marginBottom: "25px",
  },

  search: {
    width: "100%",
    boxSizing: "border-box",
    padding: "13px",
    border: "1px solid #cbd5e1",
    borderRadius: "6px",
    marginBottom: "25px",
  },

  grid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))",
    gap: "20px",
  },

  card: {
    padding: "22px",
    border: "1px solid #e2e8f0",
    borderRadius: "10px",
    boxShadow: "0 2px 8px rgba(0,0,0,0.05)",
  },

  publishedBadge: {
    display: "inline-block",
    padding: "5px 10px",
    background: "#dcfce7",
    color: "#166534",
    borderRadius: "5px",
    fontSize: "13px",
    fontWeight: "bold",
  },

  startButton: {
    width: "100%",
    padding: "12px",
    marginTop: "15px",
    background: "#0d9488",
    color: "white",
    border: "none",
    borderRadius: "6px",
    cursor: "pointer",
  },

  empty: {
    padding: "40px",
    textAlign: "center",
    background: "#f8fafc",
    borderRadius: "10px",
  },

  error: {
    color: "#dc2626",
  },

  retryButton: {
    padding: "10px 18px",
    background: "#2563eb",
    color: "white",
    border: "none",
    borderRadius: "6px",
    cursor: "pointer",
  },
};

export default StudentAssessments;
