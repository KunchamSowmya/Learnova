
import { useEffect, useState, useCallback } from "react";
import { Link } from "react-router-dom";

import {
  BookOpen,
  ClipboardCheck,
  ChartNoAxesCombined,
  GraduationCap,
  Search,
  ArrowUpRight,
  RefreshCw
} from "lucide-react";

import api from "../services/api";

import {
  getEnrolledCourses,
  getAvailableCourses,
  enrollInCourse
} from "../services/courseService";

import AppShell from "../components/AppShell";


export default function StudentDashboard() {

  // Dashboard states
  const [summary, setSummary] = useState(null);
  const [performance, setPerformance] = useState(null);

  const [courses, setCourses] = useState([]);
  const [available, setAvailable] = useState([]);

  const [recommendations, setRecommendations] = useState([]);

  const [search, setSearch] = useState("");

  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [busy, setBusy] = useState(null);
  const [loading, setLoading] = useState(true);


  // Load dashboard data
  const load = useCallback(async () => {

    try {

      setError("");
      setLoading(true);

      const [
        summaryResponse,
        performanceResponse,
        enrolledCourses,
        availableCourses
      ] = await Promise.all([

        api.get("/student/dashboard"),

        api.get("/student/performance"),

        getEnrolledCourses(),

        getAvailableCourses()

      ]);


      // Debugging information
      console.log("Student summary:", summaryResponse.data);

      console.log("Student performance:", performanceResponse.data);

      console.log("Enrolled courses:", enrolledCourses);

      console.log("Available courses:", availableCourses);


      // Update dashboard states
      setSummary(summaryResponse.data);

      setPerformance(performanceResponse.data);


      // IMPORTANT:
      // courseService already returns response.data.
      // Therefore, these values are arrays directly.

      setCourses(
        Array.isArray(enrolledCourses)
          ? enrolledCourses
          : []
      );

      setAvailable(
        Array.isArray(availableCourses)
          ? availableCourses
          : []
      );


      // Generate personalized recommendations
      await api.post(
        "/student/recommendations/generate"
      ).catch(() => null);


      // Fetch recommendations
      const recommendationResponse = await api.get(
        "/student/recommendations/"
      );

      setRecommendations(
        recommendationResponse.data?.recommendations || []
      );

    } catch (err) {

      console.error("Dashboard loading error:", err);

      setError(
        err.response?.data?.detail ||
        "Unable to load your learning dashboard."
      );

    } finally {

      setLoading(false);

    }

  }, []);


  // Initial dashboard loading
  useEffect(() => {

    load();

  }, [load]);


  // Refresh recommendations
  const refreshRecommendations = async () => {

    try {

      setError("");

      await api.post(
        "/student/recommendations/generate"
      );

      const response = await api.get(
        "/student/recommendations/"
      );

      setRecommendations(
        response.data?.recommendations || []
      );

      setNotice(
        "Your learning recommendations have been refreshed."
      );

    } catch (err) {

      setError(
        err.response?.data?.detail ||
        "Could not refresh recommendations."
      );

    }

  };


  // Enroll in a course
  const enroll = async (courseId) => {

    try {

      setBusy(courseId);

      setError("");
      setNotice("");

      const response = await enrollInCourse(courseId);

      setNotice(
        response.message || "Successfully enrolled in the course!"
      );

      // Reload enrolled and available courses
      await load();

    } catch (err) {

      console.error("Enrollment error:", err);

      setError(
        err.response?.data?.detail ||
        "Enrollment failed."
      );

    } finally {

      setBusy(null);

    }

  };


  // Search enrolled courses
  const filteredCourses = courses.filter((course) => {

    const text = `${course.title || ""} ${course.description || ""}`;

    return text.toLowerCase().includes(
      search.toLowerCase()
    );

  });


  // Loading screen
  if (loading) {

    return (

      <AppShell
        title="My learning"
        eyebrow="STUDENT WORKSPACE"
      >

        <div className="loading-block">

          <span className="spinner" />

          Loading your learning space…

        </div>

      </AppShell>

    );

  }


  return (

    <AppShell
      title="My learning"
      eyebrow="STUDENT WORKSPACE"
    >


      {/* Error notification */}

      {error && (

        <div className="notice notice-error">

          {error}

        </div>

      )}


      {/* Success notification */}

      {notice && (

        <div className="notice notice-success">

          {notice}

        </div>

      )}



      {summary && (

        <>


          {/* Welcome section */}

          <div className="welcome-banner student-banner">

            <div>

              <span className="eyebrow">
                YOUR LEARNING JOURNEY
              </span>

              <h2>
                Welcome, {summary.student_name || "Learner"}.
              </h2>

              <p>
                Pick up where you left off or explore something new today.
              </p>

            </div>

            <div className="banner-orb">

              <GraduationCap size={36} />

            </div>

          </div>



          {/* Dashboard statistics */}

          <div className="stats-grid">


            <article className="stat-card">

              <div className="stat-icon blue">

                <BookOpen />

              </div>

              <span className="stat-label">
                Enrolled courses
              </span>

              <strong>
                {courses.length}
              </strong>

              <small>
                Your active learning spaces
              </small>

            </article>



            <article className="stat-card">

              <div className="stat-icon violet">

                <ClipboardCheck />

              </div>

              <span className="stat-label">
                Assessments attempted
              </span>

              <strong>
                {performance?.total_assessments_attempted ?? 0}
              </strong>

              <small>
                Released results
              </small>

            </article>



            <article className="stat-card">

              <div className="stat-icon mint">

                <ChartNoAxesCombined />

              </div>

              <span className="stat-label">
                Average score
              </span>

              <strong>
                {performance?.average_percentage ?? 0}%
              </strong>

              <small>
                Based on released results
              </small>

            </article>



            <article className="stat-card">

              <div className="stat-icon amber">

                <GraduationCap />

              </div>

              <span className="stat-label">
                Passed
              </span>

              <strong>
                {performance?.passed ?? 0}
              </strong>

              <small>
                Assessments passed
              </small>

            </article>


          </div>




          {/* Continue Learning */}

          <section className="content-card">


            <div className="card-heading">

              <div>

                <span className="eyebrow">
                  CONTINUE LEARNING
                </span>

                <h3>
                  My enrolled courses
                </h3>

                <p>
                  Open a course to view its materials and assessments.
                </p>

              </div>


              <span className="count-chip">

                {courses.length} courses

              </span>

            </div>



            {/* Course search */}

            <div className="table-toolbar">

              <div className="search-box">

                <Search size={16} />

                <input

                  value={search}

                  onChange={(e) => setSearch(e.target.value)}

                  placeholder="Search your courses"

                />

              </div>

            </div>




            {/* Enrolled course cards */}

            {filteredCourses.length > 0 ? (

              <div className="student-course-grid">

                {filteredCourses.map((course) => (

                  <article
                    className="student-course-card"
                    key={course.id}
                  >


                    <div className="course-card-top">

                      <span className="course-tile">

                        <BookOpen />

                      </span>

                      <span className="role-badge">
                        Enrolled
                      </span>

                    </div>



                    <h3>
                      {course.title}
                    </h3>


                    <p>

                      {course.description ||
                        "Explore learning materials and assessments for this course."}

                    </p>



                    <Link to={`/student/courses/${course.id}`}>

                      Open course

                      <ArrowUpRight size={15} />

                    </Link>


                  </article>

                ))}

              </div>

            ) : (

              <div className="empty-state">

                {courses.length === 0

                  ? "You have not enrolled in any courses yet. Explore available courses below."

                  : "No enrolled courses match your search."

                }

              </div>

            )}


          </section>




          {/* Personalized Recommendations */}

          <section className="content-card">


            <div className="card-heading">

              <div>

                <span className="eyebrow">
                  PERSONALIZED GUIDANCE
                </span>

                <h3>
                  Recommended next steps
                </h3>

                <p>
                  Suggestions based on your learning performance.
                </p>

              </div>



              <button

                className="btn btn-small btn-outline"

                onClick={refreshRecommendations}

              >

                <RefreshCw size={14} />

                Refresh suggestions

              </button>


            </div>




            {recommendations.length > 0 ? (

              <div className="course-list">

                {recommendations.map((recommendation) => (

                  <div
                    className="course-row"
                    key={recommendation.id}
                  >


                    <span className="course-tile">

                      <ChartNoAxesCombined />

                    </span>



                    <div>

                      <b>
                        {recommendation.topic}
                      </b>

                      <small>
                        {recommendation.message}
                      </small>

                    </div>



                    <Link

                      className="recommendation-link"

                      to={`/student/courses/${recommendation.course_id}`}

                    >

                      Review topic

                    </Link>


                  </div>

                ))}

              </div>

            ) : (

              <div className="empty-state">

                No recommendations yet. Complete assessments to receive topic-specific guidance.

              </div>

            )}


          </section>




          {/* Available Courses */}

          <section className="content-card explore-card">


            <div>

              <span className="eyebrow">
                KEEP EXPLORING
              </span>

              <h3>
                Discover available courses
              </h3>

              <p>
                Explore more learning opportunities and enroll when you're ready.
              </p>

            </div>




            <div className="available-list">


              {available.slice(0, 4).map((course) => (

                <div
                  className="available-row"
                  key={course.id}
                >


                  <div>

                    <b>
                      {course.title}
                    </b>

                    <small>
                      {course.description ||
                        "Course available for enrollment"}
                    </small>

                  </div>



                  <button

                    className="btn btn-small btn-primary"

                    disabled={busy !== null}

                    onClick={() => enroll(course.id)}

                  >

                    {busy === course.id

                      ? "Enrolling…"

                      : "Enroll"

                    }

                  </button>


                </div>

              ))}



              {!available.length && (

                <p className="muted">

                  There are no additional courses available right now.

                </p>

              )}


            </div>


          </section>


        </>

      )}


    </AppShell>

  );

}
