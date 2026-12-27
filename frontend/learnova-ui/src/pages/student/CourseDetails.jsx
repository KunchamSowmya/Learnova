import { useEffect, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router-dom";

import {
  getCourseMaterials,
  downloadMaterial,
} from "../../services/materialService";

import { getEnrolledCourses } from "../../services/courseService";

function CourseDetails() {
  const { courseId } = useParams();
  const navigate = useNavigate();
  const location = useLocation();

  const [course, setCourse] = useState(location.state?.course || null);
  const [materials, setMaterials] = useState([]);

  const [search, setSearch] = useState("");
  const [fileType, setFileType] = useState("");

  const [loading, setLoading] = useState(true);
  const [downloadingId, setDownloadingId] = useState(null);
  const [error, setError] = useState("");
  const [downloadError, setDownloadError] = useState("");

  // Load course information if the page is refreshed directly.
  useEffect(() => {
    const loadCourseDetails = async () => {
      if (course) return;

      try {
        const enrolledCourses = await getEnrolledCourses();

        const selectedCourse = enrolledCourses.find(
          (item) => String(item.id) === String(courseId)
        );

        if (selectedCourse) {
          setCourse(selectedCourse);
        }
      } catch (err) {
        console.error("Failed to load course information:", err);
      }
    };

    loadCourseDetails();
  }, [courseId, course]);

  // Load learning materials whenever search or file type changes.
  useEffect(() => {
    const loadMaterials = async () => {
      try {
        setLoading(true);
        setError("");

        const data = await getCourseMaterials(
          courseId,
          search,
          fileType
        );

        setMaterials(data);
      } catch (err) {
        console.error("Failed to load materials:", err);

        if (err.response?.status === 403) {
          setError(
            "You do not have permission to access this course's materials."
          );
        } else if (err.response?.status === 404) {
          setError("Course or learning materials were not found.");
        } else {
          setError(
            err.response?.data?.detail ||
              "Unable to load learning materials. Please try again."
          );
        }

        setMaterials([]);
      } finally {
        setLoading(false);
      }
    };

    loadMaterials();
  }, [courseId, search, fileType]);

  // Download a selected learning material.
  const handleDownload = async (material) => {
    try {
      setDownloadingId(material.id);
      setDownloadError("");

      const extension = material.material_type
        ? `.${material.material_type.replace(/^\./, "")}`
        : "";

      await downloadMaterial(
        material.id,
        `${material.title}${extension}`
      );
    } catch (err) {
      console.error("Download failed:", err);

      setDownloadError(
        err.response?.data?.detail ||
          "Unable to download this material. Please try again."
      );
    } finally {
      setDownloadingId(null);
    }
  };

  const formatDate = (date) => {
    if (!date) return "Date unavailable";

    const parsedDate = new Date(date);

    if (Number.isNaN(parsedDate.getTime())) {
      return "Date unavailable";
    }

    return parsedDate.toLocaleDateString();
  };

  return (
    <div style={styles.container}>
      <button
        onClick={() => navigate("/student")}
        style={styles.backButton}
      >
        ← Back to Courses
      </button>

      <div style={styles.header}>
        <h1 style={styles.heading}>
          {course?.title || course?.course_title || `Course ${courseId}`}
        </h1>

        <p style={styles.subtitle}>
          Learning Materials
        </p>

        {course?.description && (
          <p style={styles.description}>
            {course.description}
          </p>
        )}
      </div>

      <div style={styles.filters}>
        <input
          type="text"
          placeholder="Search learning materials..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          style={styles.searchInput}
        />

        <select
          value={fileType}
          onChange={(e) => setFileType(e.target.value)}
          style={styles.select}
        >
          <option value="">All File Types</option>
          <option value="pdf">PDF</option>
          <option value="ppt">PPT</option>
          <option value="pptx">PPTX</option>
          <option value="doc">DOC</option>
          <option value="docx">DOCX</option>
          <option value="txt">TXT</option>
        </select>
      </div>

      {downloadError && (
        <p style={styles.error}>{downloadError}</p>
      )}

      {loading ? (
        <p style={styles.message}>
          Loading learning materials...
        </p>
      ) : error ? (
        <p style={styles.error}>{error}</p>
      ) : materials.length === 0 ? (
        <div style={styles.empty}>
          <h3>No Learning Materials Found</h3>
          <p>
            Your instructor has not uploaded materials matching
            your search.
          </p>
        </div>
      ) : (
        <div style={styles.materialGrid}>
          {materials.map((material) => (
            <div
              key={material.id}
              style={styles.materialCard}
            >
              <div style={styles.fileIcon}>
                {material.material_type?.toLowerCase() === "pdf"
                  ? "📕"
                  : "📄"}
              </div>

              <h3 style={styles.materialTitle}>
                {material.title}
              </h3>

              <p style={styles.fileType}>
                File type:{" "}
                {material.material_type?.toUpperCase() || "Unknown"}
              </p>

              <p style={styles.uploadDate}>
                Uploaded: {formatDate(material.uploaded_at)}
              </p>

              <button
                onClick={() => handleDownload(material)}
                disabled={downloadingId === material.id}
                style={{
                  ...styles.downloadButton,
                  opacity:
                    downloadingId === material.id ? 0.6 : 1,
                  cursor:
                    downloadingId === material.id
                      ? "not-allowed"
                      : "pointer",
                }}
              >
                {downloadingId === material.id
                  ? "Downloading..."
                  : "Download Material"}
              </button>
              <button
  style={styles.assessmentButton}
  onClick={() =>
    navigate(`/student/courses/${courseId}/assessments`)
  }
>
  View Assessments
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
    minHeight: "100vh",
    padding: "35px",
    backgroundColor: "#f4f7fb",
    fontFamily: "Arial, sans-serif",
  },

  backButton: {
    padding: "10px 18px",
    border: "none",
    borderRadius: "6px",
    backgroundColor: "#e2e8f0",
    color: "#1e293b",
    cursor: "pointer",
    fontSize: "14px",
    marginBottom: "25px",
  },

  header: {
    marginBottom: "30px",
  },

  heading: {
    fontSize: "30px",
    color: "#172554",
    marginBottom: "8px",
  },

  subtitle: {
    fontSize: "18px",
    color: "#475569",
  },

  description: {
    color: "#64748b",
    lineHeight: "1.6",
  },

  filters: {
    display: "flex",
    gap: "15px",
    flexWrap: "wrap",
    marginBottom: "25px",
  },

  searchInput: {
    flex: "1",
    minWidth: "220px",
    padding: "12px",
    border: "1px solid #cbd5e1",
    borderRadius: "7px",
    fontSize: "14px",
  },

  select: {
    minWidth: "160px",
    padding: "12px",
    border: "1px solid #cbd5e1",
    borderRadius: "7px",
    backgroundColor: "white",
    fontSize: "14px",
  },

  materialGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fill, minmax(250px, 1fr))",
    gap: "20px",
  },

  materialCard: {
    backgroundColor: "white",
    padding: "22px",
    borderRadius: "10px",
    boxShadow: "0 2px 8px rgba(0,0,0,0.06)",
  },

  fileIcon: {
    fontSize: "35px",
    marginBottom: "12px",
  },

  materialTitle: {
    color: "#1e293b",
    fontSize: "18px",
    marginBottom: "12px",
    overflowWrap: "anywhere",
  },

  fileType: {
    color: "#475569",
    fontSize: "14px",
  },

  uploadDate: {
    color: "#64748b",
    fontSize: "13px",
    marginBottom: "18px",
  },

  downloadButton: {
    width: "100%",
    padding: "11px",
    backgroundColor: "#0f766e",
    color: "white",
    border: "none",
    borderRadius: "6px",
    fontSize: "14px",
    fontWeight: "bold",
  },

  message: {
    color: "#475569",
    textAlign: "center",
    padding: "30px",
  },

  error: {
    color: "#dc2626",
    backgroundColor: "#fee2e2",
    padding: "12px",
    borderRadius: "6px",
  },

  empty: {
    textAlign: "center",
    padding: "40px",
    backgroundColor: "white",
    borderRadius: "10px",
    color: "#64748b",
  },
  assessmentButton: {
  padding: "12px 20px",
  background: "#7c3aed",
  color: "white",
  border: "none",
  borderRadius: "6px",
  cursor: "pointer",
  marginTop: "15px",
},
};

export default CourseDetails;