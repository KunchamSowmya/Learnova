
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import {
  getAvailableCourses,
  getEnrolledCourses,
  enrollInCourse,
} from "../../services/courseService";

function StudentCourses() {
  const navigate = useNavigate();

  const [availableCourses, setAvailableCourses] = useState([]);
  const [enrolledCourses, setEnrolledCourses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [search, setSearch] = useState("");
  const [enrollingId, setEnrollingId] = useState(null);

  const loadCourses = async () => {
    try {
      setLoading(true);
      setError("");

      const [available, enrolled] = await Promise.all([
        getAvailableCourses(),
        getEnrolledCourses(),
      ]);

      setAvailableCourses(available);
      setEnrolledCourses(enrolled);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to load courses. Please try again."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCourses();
  }, []);

  const handleEnroll = async (courseId) => {
    try {
      setEnrollingId(courseId);
      setMessage("");
      setError("");

      const response = await enrollInCourse(courseId);

      setMessage(response.message || "Enrollment successful!");

      await loadCourses();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Enrollment failed. Please try again."
      );
    } finally {
      setEnrollingId(null);
    }
  };

  const filteredAvailable = availableCourses.filter((course) =>
    `${course.title} ${course.description || ""}`
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  const filteredEnrolled = enrolledCourses.filter((course) =>
    `${course.title} ${course.description || ""}`
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  if (loading) {
    return <div>Loading courses...</div>;
  }

  return (
    <div style={styles.container}>
      <h1>Learnova AI - Student Courses</h1>

      <p>Explore courses and continue your learning journey.</p>

      <input
        type="text"
        placeholder="Search courses..."
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        style={styles.search}
      />

      {message && <p style={styles.success}>{message}</p>}
      {error && <p style={styles.error}>{error}</p>}

      <h2>My Enrolled Courses</h2>

      {filteredEnrolled.length === 0 ? (
        <p>You haven't enrolled in any courses yet.</p>
      ) : (
        <div style={styles.grid}>
          {filteredEnrolled.map((course) => (
            <div key={course.id} style={styles.card}>
              <h3>{course.title}</h3>

              <p>
                {course.description || "No description available."}
              </p>

              <span style={styles.enrolled}>
                ✓ Enrolled
              </span>

              <br />

              <button
                onClick={() =>
                  navigate(`/student/courses/${course.id}`)
                }
                style={styles.detailsButton}
              >
                View Details
              </button>
            </div>
          ))}
        </div>
      )}

      <h2>Available Courses</h2>

      {filteredAvailable.length === 0 ? (
        <p>No available courses found.</p>
      ) : (
        <div style={styles.grid}>
          {filteredAvailable.map((course) => (
            <div key={course.id} style={styles.card}>
              <h3>{course.title}</h3>

              <p>
                {course.description || "No description available."}
              </p>

              <button
                onClick={() => handleEnroll(course.id)}
                disabled={enrollingId !== null}
                style={styles.button}
              >
                {enrollingId === course.id
                  ? "Enrolling..."
                  : "Enroll Now"}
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
    padding: "30px",
    fontFamily: "Arial, sans-serif",
  },

  search: {
    padding: "12px",
    width: "100%",
    maxWidth: "400px",
    marginBottom: "20px",
    border: "1px solid #ccc",
    borderRadius: "6px",
  },

  grid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(250px, 1fr))",
    gap: "20px",
    marginBottom: "30px",
  },

  card: {
    border: "1px solid #ddd",
    borderRadius: "10px",
    padding: "20px",
    background: "#fff",
  },

  button: {
    background: "#4f46e5",
    color: "#fff",
    border: "none",
    padding: "10px 16px",
    borderRadius: "6px",
    cursor: "pointer",
  },

  detailsButton: {
    background: "#0891b2",
    color: "#fff",
    border: "none",
    padding: "10px 16px",
    borderRadius: "6px",
    cursor: "pointer",
    marginTop: "15px",
  },

  enrolled: {
    color: "green",
    fontWeight: "bold",
  },

  success: {
    color: "green",
  },

  error: {
    color: "red",
  },
};

export default StudentCourses;
