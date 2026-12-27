
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import {
  Users,
  GraduationCap,
  BookOpen,
  ClipboardCheck,
  ArrowUpRight,
  Search,
  Activity,
  Sparkles,
  ChevronRight
} from "lucide-react";

import api from "../services/api";
import AppShell from "../components/AppShell";


/* =====================================================
   COMMON COMPONENTS
===================================================== */

function Stat({ label, value, icon: Icon, tone, note }) {
  return (
    <article className="stat-card">
      <div className={`stat-icon ${tone}`}>
        <Icon size={19} />
      </div>

      <span className="stat-label">{label}</span>

      <strong>{value ?? "—"}</strong>

      <small>{note}</small>
    </article>
  );
}

function Loading() {
  return (
    <div className="loading-block">
      <span className="spinner" />
      Loading your workspace…
    </div>
  );
}

function ErrorBox({ children }) {
  return (
    <div className="notice notice-error">
      {children}
    </div>
  );
}


/* =====================================================
   1. ADMIN DASHBOARD
===================================================== */

export function AdminDashboard() {

  const [data, setData] = useState(null);
  const [users, setUsers] = useState([]);
  const [courses, setCourses] = useState([]);
  const [assessments, setAssessments] = useState([]);

  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");

  const [newUser, setNewUser] = useState({
    full_name: "",
    email: "",
    password: "",
    role: "student"
  });

  const [savingUser, setSavingUser] = useState(false);


  // Load admin data

  const refresh = async () => {

    const [d, u, c, a] = await Promise.all([
      api.get("/admin/analytics"),
      api.get("/admin/users"),
      api.get("/courses/"),
      api.get("/admin/assessments?limit=100&offset=0")
    ]);

    setData(d.data);
    setUsers(u.data || []);
    setCourses(c.data || []);
    setAssessments(a.data?.assessments || []);
  };


  useEffect(() => {

    refresh().catch(e => {
      setError(
        e.response?.data?.detail ||
        "Could not load admin data."
      );
    });

  }, []);


  // Create user

  const createUser = async (e) => {

    e.preventDefault();

    setSavingUser(true);
    setError("");
    setMessage("");

    try {

      await api.post("/admin/users", newUser);

      setNewUser({
        full_name: "",
        email: "",
        password: "",
        role: "student"
      });

      await refresh();

      setMessage("User created successfully.");

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Could not create user."
      );

    } finally {

      setSavingUser(false);

    }
  };


  // Activate / deactivate user

  const toggleUser = async (u) => {

    try {

      await api.patch(
        `/admin/users/${u.id}/status`,
        null,
        {
          params: {
            is_active: !u.is_active
          }
        }
      );

      await refresh();

      setMessage(
        `Account ${u.is_active ? "deactivated" : "activated"}.`
      );

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Could not update user status."
      );

    }
  };


  // Edit user

  const editUser = async (u) => {

    const full_name = window.prompt(
      "Update full name",
      u.full_name
    );

    if (full_name === null) return;

    const email = window.prompt(
      "Update email",
      u.email
    );

    if (email === null) return;

    try {

      await api.put(`/admin/users/${u.id}`, {
        full_name,
        email
      });

      await refresh();

      setMessage("User details updated.");

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Could not update user."
      );

    }
  };


  // Assign instructor to course

  const assignInstructor = async (courseId, instructorId) => {

    if (!instructorId) return;

    try {

      await api.patch(
        `/courses/${courseId}/assign-instructor`,
        {
          instructor_id: Number(instructorId)
        }
      );

      await refresh();

      setMessage("Course instructor assigned successfully.");

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Could not assign instructor."
      );

    }
  };


  // Edit course

  const editCourse = async (c) => {

    const title = window.prompt(
      "Course title",
      c.title
    );

    if (title === null) return;

    const description = window.prompt(
      "Course description",
      c.description || ""
    );

    if (description === null) return;

    try {

      await api.put(`/courses/${c.id}`, {
        title,
        description
      });

      await refresh();

      setMessage("Course updated.");

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Could not update course."
      );

    }
  };


  // Delete course

  const deleteCourse = async (c) => {

    if (
      !window.confirm(
        `Delete ${c.title}? Courses with enrollments, materials or assessments cannot be deleted.`
      )
    ) {
      return;
    }

    try {

      await api.delete(`/courses/${c.id}`);

      await refresh();

      setMessage("Course deleted.");

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Could not delete course. Remove linked records first."
      );

    }
  };


  // User search and filtering

  const filtered = users.filter(u => {

    const matchesQuery =
      `${u.full_name} ${u.email} ${u.role}`
        .toLowerCase()
        .includes(query.toLowerCase());

    const matchesStatus =
      statusFilter === "all" ||
      (statusFilter === "active" && u.is_active) ||
      (statusFilter === "inactive" && !u.is_active);

    return matchesQuery && matchesStatus;

  });


  return (

    <AppShell
      title="Admin overview"
      eyebrow="PLATFORM ADMINISTRATION"
    >

      {error && <ErrorBox>{error}</ErrorBox>}

      {message && (
        <div className="notice notice-success">
          {message}
        </div>
      )}

      {!data ? (

        <Loading />

      ) : (

        <>

          {/* Welcome */}

          <div className="welcome-banner">

            <div>

              <span className="eyebrow">
                YOUR PLATFORM AT A GLANCE
              </span>

              <h2>Welcome back, Admin.</h2>

              <p>
                Manage users, courses and assessment activity across Learnova.
              </p>

            </div>

            <div className="banner-orb">
              <Activity size={34} />
            </div>

          </div>


          {/* Main statistics */}

          <div className="stats-grid">

            <Stat
              label="Total students"
              value={data.total_students}
              icon={GraduationCap}
              tone="blue"
              note="Registered learners"
            />

            <Stat
              label="Instructors"
              value={data.total_instructors}
              icon={Users}
              tone="violet"
              note="Teaching team"
            />

            <Stat
              label="Courses"
              value={data.total_courses}
              icon={BookOpen}
              tone="mint"
              note="Course records"
            />

            <Stat
              label="Assessments"
              value={data.total_assessments}
              icon={ClipboardCheck}
              tone="amber"
              note="Assessment records"
            />

          </div>


          {/* Performance statistics */}

          <div className="stats-grid">

            <Stat
              label="Submissions"
              value={data.total_submissions}
              icon={Activity}
              tone="blue"
              note="Completed attempts"
            />

            <Stat
              label="Results released"
              value={data.total_released_results}
              icon={ClipboardCheck}
              tone="mint"
              note="Visible to students"
            />

            <Stat
              label="Passed"
              value={data.passed}
              icon={GraduationCap}
              tone="violet"
              note="Released results"
            />

            <Stat
              label="Average score"
              value={`${data.average_percentage}%`}
              icon={Activity}
              tone="amber"
              note="Released results"
            />

          </div>


          {/* User management */}

          <section className="content-card">

            <div className="card-heading">

              <div>

                <span className="eyebrow">COMMUNITY</span>

                <h3>User management</h3>

                <p>
                  Create, search, edit and activate/deactivate
                  student and instructor accounts.
                </p>

              </div>

              <span className="count-chip">
                {users.length} users
              </span>

            </div>


            <form
              className="admin-create-form"
              onSubmit={createUser}
            >

              <input
                required
                minLength="2"
                placeholder="Full name"
                value={newUser.full_name}
                onChange={e =>
                  setNewUser({
                    ...newUser,
                    full_name: e.target.value
                  })
                }
              />

              <input
                required
                type="email"
                placeholder="Email"
                value={newUser.email}
                onChange={e =>
                  setNewUser({
                    ...newUser,
                    email: e.target.value
                  })
                }
              />

              <input
                required
                type="password"
                minLength="8"
                placeholder="Temporary password"
                value={newUser.password}
                onChange={e =>
                  setNewUser({
                    ...newUser,
                    password: e.target.value
                  })
                }
              />

              <select
                value={newUser.role}
                onChange={e =>
                  setNewUser({
                    ...newUser,
                    role: e.target.value
                  })
                }
              >

                <option value="student">Student</option>
                <option value="instructor">Instructor</option>

              </select>

              <button
                className="btn btn-primary btn-small"
                disabled={savingUser}
              >
                {savingUser ? "Adding…" : "Add user"}
              </button>

            </form>


            <div className="table-toolbar">

              <div className="search-box">

                <Search size={16} />

                <input
                  value={query}
                  onChange={e => setQuery(e.target.value)}
                  placeholder="Search name, email or role"
                />

              </div>


              <select
                value={statusFilter}
                onChange={e => setStatusFilter(e.target.value)}
              >

                <option value="all">All statuses</option>
                <option value="active">Active</option>
                <option value="inactive">Inactive</option>

              </select>

            </div>


            <div className="table-wrap">

              <table>

                <thead>

                  <tr>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Role</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>

                </thead>

                <tbody>

                  {filtered.map(u => (

                    <tr key={u.id}>

                      <td>
                        <b>{u.full_name}</b>
                      </td>

                      <td>{u.email}</td>

                      <td>
                        <span className="role-badge">
                          {u.role}
                        </span>
                      </td>

                      <td>

                        <span
                          className={`status-dot ${u.is_active ? "online" : "offline"}`}
                        >
                          {u.is_active ? "Active" : "Inactive"}
                        </span>

                      </td>

                      <td>

                        <button
                          className="table-action"
                          onClick={() => editUser(u)}
                        >
                          Edit
                        </button>

                        {" "}

                        <button
                          className="table-action"
                          onClick={() => toggleUser(u)}
                        >
                          {u.is_active ? "Deactivate" : "Activate"}
                        </button>

                      </td>

                    </tr>

                  ))}

                </tbody>

              </table>


              {!filtered.length && (
                <div className="empty-state">
                  No matching users found.
                </div>
              )}

            </div>

          </section>


          {/* Course management */}

          <section className="content-card">

            <div className="card-heading">

              <div>

                <span className="eyebrow">
                  COURSE OVERSIGHT
                </span>

                <h3>Course management</h3>

                <p>
                  Review all courses and assign an active instructor.
                </p>

              </div>

              <span className="count-chip">
                {courses.length} courses
              </span>

            </div>


            <div className="table-wrap">

              <table>

                <thead>

                  <tr>
                    <th>Course</th>
                    <th>Description</th>
                    <th>Assigned instructor</th>
                    <th>Actions</th>
                  </tr>

                </thead>

                <tbody>

                  {courses.map(c => (

                    <tr key={c.id}>

                      <td>
                        <b>{c.title}</b>
                      </td>

                      <td>
                        {c.description || "—"}
                      </td>

                      <td>

                        <select
                          value={String(c.instructor_id || "")}
                          onChange={e =>
                            assignInstructor(c.id, e.target.value)
                          }
                        >

                          <option value="">
                            Select instructor
                          </option>

                          {users
                            .filter(
                              u =>
                                u.role === "instructor" &&
                                u.is_active
                            )
                            .map(u => (

                              <option
                                key={u.id}
                                value={u.id}
                              >
                                {u.full_name}
                              </option>

                            ))}

                        </select>

                      </td>

                      <td>

                        <button
                          className="table-action"
                          onClick={() => editCourse(c)}
                        >
                          Edit
                        </button>

                        {" "}

                        <button
                          className="table-action"
                          onClick={() => deleteCourse(c)}
                        >
                          Delete
                        </button>

                      </td>

                    </tr>

                  ))}

                </tbody>

              </table>


              {!courses.length && (
                <div className="empty-state">
                  No courses have been created.
                </div>
              )}

            </div>

          </section>


          {/* Assessment monitoring */}

          <section className="content-card">

            <div className="card-heading">

              <div>

                <span className="eyebrow">
                  ASSESSMENT OVERSIGHT
                </span>

                <h3>All platform assessments</h3>

                <p>
                  Monitor publication, result release and student attempts.
                </p>

              </div>

              <span className="count-chip">
                {assessments.length} shown
              </span>

            </div>


            <div className="table-wrap">

              <table>

                <thead>

                  <tr>
                    <th>Assessment</th>
                    <th>Course / Instructor</th>
                    <th>Marks / Time</th>
                    <th>Publication</th>
                    <th>Results</th>
                    <th>Attempts</th>
                  </tr>

                </thead>

                <tbody>

                  {assessments.map(a => (

                    <tr key={a.assessment_id}>

                      <td>
                        <b>{a.assessment_title}</b>
                      </td>

                      <td>

                        {a.course_title}

                        <small className="muted">
                          {a.instructor_name}
                        </small>

                      </td>

                      <td>
                        {a.total_marks} marks · {a.duration_minutes} min
                      </td>

                      <td>

                        <span className="role-badge">
                          {a.is_published ? "Published" : "Draft"}
                        </span>

                      </td>

                      <td>

                        <span className="role-badge">
                          {a.results_released ? "Released" : "Pending"}
                        </span>

                      </td>

                      <td>

                        {a.total_submissions} total

                        <small className="muted">
                          {a.submitted_count} submitted ·
                          {a.in_progress_count} in progress ·
                          {a.expired_count} expired
                        </small>

                      </td>

                    </tr>

                  ))}

                </tbody>

              </table>


              {!assessments.length && (
                <div className="empty-state">
                  No assessments found.
                </div>
              )}

            </div>

          </section>

        </>

      )}

    </AppShell>

  );

}


/* =====================================================
   2. INSTRUCTOR DASHBOARD
===================================================== */

export function InstructorDashboard() {

  const [dash, setDash] = useState(null);
  const [analytics, setAnalytics] = useState([]);
  const [courses, setCourses] = useState([]);
  const [error, setError] = useState("");


  useEffect(() => {

    Promise.all([
      api.get("/instructor/dashboard"),
      api.get("/instructor/analytics"),
      api.get("/courses/my-courses")
    ])

      .then(([d, a, c]) => {

        setDash(d.data);

        setAnalytics(
          Array.isArray(a.data)
            ? a.data
            : (a.data?.courses || [])
        );

        setCourses(c.data || []);

      })

      .catch(e => {

        setError(
          e.response?.data?.detail ||
          "Could not load instructor data."
        );

      });

  }, []);


  const students = analytics.reduce(
    (s, x) => s + (x.total_students || 0),
    0
  );

  const assessments = analytics.reduce(
    (s, x) => s + (x.total_assessments || 0),
    0
  );


  return (

    <AppShell
      title="Instructor overview"
      eyebrow="TEACHING WORKSPACE"
    >

      {error ? (

        <ErrorBox>{error}</ErrorBox>

      ) : !dash ? (

        <Loading />

      ) : (

        <>

          <div className="welcome-banner instructor-banner">

            <div>

              <span className="eyebrow">
                YOUR TEACHING SPACE
              </span>

              <h2>
                Hello, {dash.instructor_name || "Instructor"}.
              </h2>

              <p>
                Organize your courses, support your students
                and turn progress into action.
              </p>

            </div>

            <div className="banner-orb">
              <Sparkles size={34} />
            </div>

          </div>


          <div className="stats-grid">

            <Stat
              label="My courses"
              value={courses.length}
              icon={BookOpen}
              tone="blue"
              note="Assigned courses"
            />

            <Stat
              label="Enrolled learners"
              value={students}
              icon={GraduationCap}
              tone="violet"
              note="Across your courses"
            />

            <Stat
              label="Assessments"
              value={assessments}
              icon={ClipboardCheck}
              tone="mint"
              note="Created assessments"
            />

            <Stat
              label="Course analytics"
              value={analytics.length}
              icon={Activity}
              tone="amber"
              note="Performance views"
            />

          </div>


          <div className="two-column">

            <section className="content-card">

              <div className="card-heading">

                <div>

                  <span className="eyebrow">
                    TEACHING
                  </span>

                  <h3>Your courses</h3>

                  <p>
                    Courses assigned to your account.
                  </p>

                </div>

              </div>


              {courses.length ? (

                <div className="course-list">

                  {courses.map(c => (

                    <div
                      className="course-row"
                      key={c.id}
                    >

                      <span className="course-tile">
                        <BookOpen />
                      </span>

                      <div>

                        <b>{c.title}</b>

                        <small>
                          {c.description || "Course workspace"}
                        </small>

                      </div>

                      <ChevronRight className="course-arrow" />

                    </div>

                  ))}

                </div>

              ) : (

                <div className="empty-state">
                  No courses have been assigned yet.
                </div>

              )}

            </section>


            <section className="content-card insight-card">

              <span className="insight-icon">
                <Sparkles />
              </span>

              <span className="eyebrow">
                NEXT STEPS
              </span>

              <h3>Make learning measurable.</h3>

              <p>
                Upload course resources, create an assessment
                and review student performance from your course workspace.
              </p>

              <Link to="/instructor/courses">
                View my courses <ArrowUpRight size={15} />
              </Link>

            </section>

          </div>

        </>

      )}

    </AppShell>

  );

}


/* =====================================================
   3. INSTRUCTOR WORKSPACE
===================================================== */

export function InstructorWorkspace() {

  const [courses, setCourses] = useState([]);
  const [selected, setSelected] = useState("");

  const [assessments, setAssessments] = useState([]);
  const [questions, setQuestions] = useState([]);

  // FIX: Declare topic performance state
  const [topicPerformance, setTopicPerformance] = useState([]);

  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  const [courseForm, setCourseForm] = useState({
    title: "",
    description: ""
  });

  const [assessmentForm, setAssessmentForm] = useState({
    title: "",
    duration_minutes: 30,
    total_marks: 5,
    passing_marks: 3
  });

  const [aiForm, setAiForm] = useState({
    topic: "",
    difficulty: "medium",
    number_of_questions: 5
  });

  const [materialTitle, setMaterialTitle] = useState("");
  const [materialFile, setMaterialFile] = useState(null);

  const [materials, setMaterials] = useState([]);

  const [manualQuestion, setManualQuestion] = useState({
    topic: "",
    question_text: "",
    options: ["", "", "", ""],
    correct_answer: "",
    difficulty: "medium",
    marks: 1,
    explanation: ""
  });

  const [activeAssessment, setActiveAssessment] = useState("");


  /* ---------------------------------------------
     LOAD COURSES
  --------------------------------------------- */

  const loadCourses = () => {

    return api.get("/courses/my-courses")

      .then(r => {

        const courseData = r.data || [];

        setCourses(courseData);

        if (!selected && courseData.length) {

          setSelected(String(courseData[0].id));

        }

      })

      .catch(e => {

        setError(
          e.response?.data?.detail ||
          "Unable to load courses."
        );

      });

  };


  useEffect(() => {

    loadCourses();

  }, []);


  /* ---------------------------------------------
     LOAD SELECTED COURSE DATA
  --------------------------------------------- */

  useEffect(() => {

    if (!selected) {

      setAssessments([]);
      setMaterials([]);
      setTopicPerformance([]);

      return;

    }


    setError("");

    Promise.all([
      api.get(`/assessments/course/${selected}`),
      api.get(`/materials/course/${selected}`),
      api.get(`/instructor/courses/${selected}/performance`)
    ])

      .then(([a, m, p]) => {

        setAssessments(
          Array.isArray(a.data)
            ? a.data
            : (a.data?.assessments || [])
        );

        setMaterials(
          Array.isArray(m.data)
            ? m.data
            : (m.data?.materials || [])
        );

        setTopicPerformance(
          p.data?.topic_performance || []
        );

      })

      .catch(e => {

        setError(
          e.response?.data?.detail ||
          "Unable to load course resources."
        );

      });

  }, [selected]);


  /* ---------------------------------------------
     CREATE COURSE
  --------------------------------------------- */

  const createCourse = async (e) => {

    e.preventDefault();

    setBusy(true);
    setError("");
    setMessage("");

    try {

      const r = await api.post(
        "/courses/",
        courseForm
      );

      setMessage("Course created successfully.");

      setCourseForm({
        title: "",
        description: ""
      });

      await loadCourses();

      setSelected(String(r.data.id));

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Course creation failed."
      );

    } finally {

      setBusy(false);

    }

  };


  /* ---------------------------------------------
     UPLOAD LEARNING MATERIAL
  --------------------------------------------- */

  const uploadMaterial = async (e) => {

    e.preventDefault();

    if (!selected || !materialFile) return;

    setBusy(true);
    setError("");

    try {

      const body = new FormData();

      body.append("title", materialTitle);
      body.append("file", materialFile);

      await api.post(
        `/materials/course/${selected}`,
        body
      );

      setMessage("Learning material uploaded successfully.");

      setMaterialTitle("");
      setMaterialFile(null);

      e.target.reset();

      const r = await api.get(
        `/materials/course/${selected}`
      );

      setMaterials(
        Array.isArray(r.data)
          ? r.data
          : (r.data?.materials || [])
      );

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Material upload failed. Check the file type and 10 MB size limit."
      );

    } finally {

      setBusy(false);

    }

  };


  /* ---------------------------------------------
     CREATE ASSESSMENT
  --------------------------------------------- */

  const createAssessment = async (e) => {

    e.preventDefault();

    if (!selected) return;

    setBusy(true);
    setError("");

    try {

      const r = await api.post(
        `/assessments/course/${selected}`,
        {
          ...assessmentForm,
          duration_minutes: Number(assessmentForm.duration_minutes),
          total_marks: Number(assessmentForm.total_marks),
          passing_marks: Number(assessmentForm.passing_marks)
        }
      );

      setMessage(
        "Draft assessment created. Generate questions below."
      );

      setAssessmentForm({
        title: "",
        duration_minutes: 30,
        total_marks: 5,
        passing_marks: 3
      });

      const list = await api.get(
        `/assessments/course/${selected}`
      );

      setAssessments(
        Array.isArray(list.data)
          ? list.data
          : (list.data?.assessments || [])
      );

      setActiveAssessment(String(r.data.id));

      setQuestions([]);

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Assessment creation failed."
      );

    } finally {

      setBusy(false);

    }

  };


  /* ---------------------------------------------
     GENERATE AI QUESTIONS
  --------------------------------------------- */

  const generate = async (e) => {

    e.preventDefault();

    if (!activeAssessment) return;

    setBusy(true);
    setError("");

    try {

      const r = await api.post(
        `/assessments/${activeAssessment}/generate-ai-questions`,
        {
          ...aiForm,
          number_of_questions: Number(
            aiForm.number_of_questions
          )
        }
      );

      setMessage(
        r.data?.message ||
        "AI questions generated. Review each question before publishing."
      );

      const q = await api.get(
        `/assessments/${activeAssessment}/questions`
      );

      setQuestions(
        q.data?.questions || q.data || []
      );

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Question generation failed. Check your AI configuration."
      );

    } finally {

      setBusy(false);

    }

  };


  /* ---------------------------------------------
     LOAD QUESTIONS
  --------------------------------------------- */

  const loadQuestions = async (id) => {

    setActiveAssessment(String(id));
    setQuestions([]);
    setError("");

    try {

      const r = await api.get(
        `/assessments/${id}/questions`
      );

      setQuestions(
        r.data?.questions || r.data || []
      );

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Unable to load questions."
      );

    }

  };


  /* ---------------------------------------------
     APPROVE / REJECT QUESTION
  --------------------------------------------- */

  const review = async (id, status) => {

    try {

      await api.patch(
        `/assessments/questions/${id}/review`,
        {
          approval_status: status
        }
      );

      setMessage(`Question ${status}.`);

      await loadQuestions(activeAssessment);

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Question review failed."
      );

    }

  };


  /* ---------------------------------------------
     PUBLISH ASSESSMENT
  --------------------------------------------- */

  const publish = async () => {

    if (!activeAssessment) return;

    try {

      await api.post(
        `/assessments/${activeAssessment}/publish`
      );

      setMessage("Assessment published.");

      const r = await api.get(
        `/assessments/course/${selected}`
      );

      setAssessments(
        Array.isArray(r.data)
          ? r.data
          : (r.data?.assessments || [])
      );

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Publishing failed. Approve all required questions first."
      );

    }

  };


  /* ---------------------------------------------
     ADD MANUAL QUESTION
  --------------------------------------------- */

  const addManualQuestion = async (e) => {

    e.preventDefault();

    if (!activeAssessment) return;

    setBusy(true);
    setError("");

    try {

      await api.post(
        `/assessments/${activeAssessment}/questions`,
        {
          ...manualQuestion,
          marks: Number(manualQuestion.marks)
        }
      );

      setManualQuestion({
        topic: "",
        question_text: "",
        options: ["", "", "", ""],
        correct_answer: "",
        difficulty: "medium",
        marks: 1,
        explanation: ""
      });

      await loadQuestions(activeAssessment);

      setMessage(
        "Question added. Review the question list and publish when marks match the assessment total."
      );

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Could not add question."
      );

    } finally {

      setBusy(false);

    }

  };


  /* ---------------------------------------------
     EDIT QUESTION
  --------------------------------------------- */

  const editQuestion = async (q) => {

    const question_text = window.prompt(
      "Edit question text",
      q.question_text
    );

    if (question_text === null) return;

    const topic = window.prompt(
      "Topic",
      q.topic || ""
    );

    if (topic === null) return;

    const optionsText = window.prompt(
      "Enter exactly 4 options separated by |",
      (q.options || []).join(" | ")
    );

    if (optionsText === null) return;

    const options = optionsText
      .split("|")
      .map(x => x.trim());

    const correct_answer = window.prompt(
      "Correct answer (must exactly match an option)",
      q.correct_answer
    );

    if (correct_answer === null) return;

    const marks = Number(
      window.prompt(
        "Question marks",
        String(q.marks)
      )
    );

    if (!Number.isFinite(marks) || marks <= 0) return;

    try {

      await api.put(
        `/assessments/questions/${q.id}/edit`,
        {
          topic,
          question_text,
          options,
          correct_answer,
          explanation: q.explanation || "",
          difficulty: q.difficulty || "medium",
          marks
        }
      );

      await loadQuestions(activeAssessment);

      setMessage(
        "Question updated. It must be approved again before publishing."
      );

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Could not edit question."
      );

    }

  };


  /* ---------------------------------------------
     DELETE QUESTION
  --------------------------------------------- */

  const deleteQuestion = async (id) => {

    if (!window.confirm("Delete this question?")) return;

    try {

      await api.delete(
        `/assessments/questions/${id}`
      );

      await loadQuestions(activeAssessment);

      setMessage("Question deleted.");

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Could not delete question."
      );

    }

  };


  /* ---------------------------------------------
     RELEASE RESULTS
  --------------------------------------------- */

  const releaseResults = async (id) => {

    if (
      !window.confirm(
        "Release results to students for this assessment?"
      )
    ) {
      return;
    }

    try {

      await api.post(
        `/assessments/${id}/release-results`
      );

      const r = await api.get(
        `/assessments/course/${selected}`
      );

      setAssessments(
        Array.isArray(r.data)
          ? r.data
          : (r.data?.assessments || [])
      );

      setMessage("Results released to students.");

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Could not release results."
      );

    }

  };


  /* ---------------------------------------------
     DELETE MATERIAL
  --------------------------------------------- */

  const deleteMaterial = async (id) => {

    if (!window.confirm("Delete this learning material?")) return;

    try {

      await api.delete(`/materials/${id}`);

      setMaterials(items =>
        items.filter(x => x.id !== id)
      );

      setMessage("Learning material deleted.");

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Could not delete material."
      );

    }

  };


  /* ---------------------------------------------
     EDIT SELECTED COURSE
  --------------------------------------------- */

  const editSelectedCourse = async () => {

    const course = courses.find(
      c => String(c.id) === selected
    );

    if (!course) return;

    const title = window.prompt(
      "Course title",
      course.title
    );

    if (title === null) return;

    const description = window.prompt(
      "Course description",
      course.description || ""
    );

    if (description === null) return;

    try {

      await api.put(
        `/courses/${selected}`,
        {
          title,
          description
        }
      );

      await loadCourses();

      setMessage("Course updated.");

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Could not update course."
      );

    }

  };


  /* ---------------------------------------------
     DELETE SELECTED COURSE
  --------------------------------------------- */

  const deleteSelectedCourse = async () => {

    const course = courses.find(
      c => String(c.id) === selected
    );

    if (
      !course ||
      !window.confirm(
        `Delete ${course.title}? This is allowed only when it has no enrollments, materials or assessments.`
      )
    ) {
      return;
    }

    try {

      await api.delete(
        `/courses/${selected}`
      );

      setSelected("");
      setAssessments([]);
      setMaterials([]);
      setTopicPerformance([]);
      setQuestions([]);
      setActiveAssessment("");

      await loadCourses();

      setMessage("Course deleted.");

    } catch (e) {

      setError(
        e.response?.data?.detail ||
        "Could not delete course. It may still have linked records."
      );

    }

  };


  /* =================================================
     INSTRUCTOR WORKSPACE UI
  ================================================= */

  return (

    <AppShell
      title="Course workspace"
      eyebrow="INSTRUCTOR TOOLS"
    >

      {error && <ErrorBox>{error}</ErrorBox>}

      {message && (
        <div className="notice notice-success">
          {message}
        </div>
      )}


      {/* COURSE CREATION AND COURSE LIST */}

      <div className="workspace-grid">

        <section className="content-card">

          <div className="card-heading">

            <div>

              <span className="eyebrow">
                COURSE SETUP
              </span>

              <h3>Create a course</h3>

              <p>
                New courses are assigned to your instructor account.
              </p>

            </div>

          </div>


          <form
            className="stack-form"
            onSubmit={createCourse}
          >

            <label>

              Course title

              <input
                required
                minLength="3"
                value={courseForm.title}
                onChange={e =>
                  setCourseForm({
                    ...courseForm,
                    title: e.target.value
                  })
                }
                placeholder="e.g. Introduction to Python"
              />

            </label>


            <label>

              Description

              <textarea
                value={courseForm.description}
                onChange={e =>
                  setCourseForm({
                    ...courseForm,
                    description: e.target.value
                  })
                }
                placeholder="What will students learn?"
                rows="3"
              />

            </label>


            <button
              className="btn btn-primary"
              disabled={busy}
            >
              Create course
            </button>

          </form>

        </section>


        <section className="content-card">

          <div className="card-heading">

            <div>

              <span className="eyebrow">
                YOUR COURSES
              </span>

              <h3>Course list</h3>

              <p>
                Select a course to manage assessments.
              </p>

            </div>

          </div>


          {courses.length ? (

            <div className="course-list">

              {courses.map(c => (

                <button
                  className={`course-row course-select ${
                    String(c.id) === selected ? "selected" : ""
                  }`}
                  key={c.id}
                  onClick={() => setSelected(String(c.id))}
                >

                  <span className="course-tile">
                    <BookOpen />
                  </span>

                  <div>

                    <b>{c.title}</b>

                    <small>
                      {c.description || "Course workspace"}
                    </small>

                  </div>

                  <ChevronRight className="course-arrow" />

                </button>

              ))}

            </div>

          ) : (

            <div className="empty-state">
              Create your first course to get started.
            </div>

          )}

        </section>

      </div>


      {/* COURSE SETTINGS */}

      {selected && (

        <section className="content-card">

          <div className="card-heading">

            <div>

              <span className="eyebrow">
                SELECTED COURSE
              </span>

              <h3>Course settings</h3>

              <p>
                Update course information or delete an unused course.
              </p>

            </div>


            <div className="question-actions">

              <button
                className="btn btn-small btn-outline"
                onClick={editSelectedCourse}
              >
                Edit course
              </button>

              <button
                className="btn btn-small btn-outline"
                onClick={deleteSelectedCourse}
              >
                Delete course
              </button>

            </div>

          </div>

        </section>

      )}


      {selected && (

        <>

          {/* MATERIAL UPLOAD */}

          <section className="content-card">

            <div className="card-heading">

              <div>

                <span className="eyebrow">
                  COURSE RESOURCES
                </span>

                <h3>Upload learning material</h3>

                <p>
                  PDF, PPT, PPTX, DOC, DOCX or TXT · maximum 10 MB.
                </p>

              </div>

            </div>


            <form
              className="form-grid material-form"
              onSubmit={uploadMaterial}
            >

              <label>

                Material title

                <input
                  required
                  minLength="2"
                  value={materialTitle}
                  onChange={e =>
                    setMaterialTitle(e.target.value)
                  }
                  placeholder="Week 1 notes"
                />

              </label>


              <label>

                Choose file

                <input
                  required
                  type="file"
                  accept=".pdf,.ppt,.pptx,.doc,.docx,.txt"
                  onChange={e =>
                    setMaterialFile(
                      e.target.files?.[0] || null
                    )
                  }
                />

              </label>


              <button
                className="btn btn-primary"
                disabled={busy || !materialFile}
              >
                Upload material
              </button>

            </form>

          </section>


          {/* UPLOADED MATERIALS */}

          <section className="content-card">

            <div className="card-heading">

              <div>

                <span className="eyebrow">
                  RESOURCE LIBRARY
                </span>

                <h3>Uploaded materials</h3>

                <p>
                  Review and remove resources from this course.
                </p>

              </div>

            </div>


            {materials.length ? (

              <div className="assessment-list">

                {materials.map(m => (

                  <div
                    className="assessment-row"
                    key={m.id}
                  >

                    <div>

                      <b>{m.title}</b>

                      <small>
                        {m.material_type || "Learning material"}
                      </small>

                    </div>


                    <button
                      className="btn btn-small btn-outline"
                      onClick={() => deleteMaterial(m.id)}
                    >
                      Delete
                    </button>

                  </div>

                ))}

              </div>

            ) : (

              <div className="empty-state">
                No materials uploaded yet.
              </div>

            )}

          </section>


          {/* TOPIC PERFORMANCE */}

          <section className="content-card">

            <div className="card-heading">

              <div>

                <span className="eyebrow">
                  LEARNING ANALYTICS
                </span>

                <h3>Topic-wise performance</h3>

                <p>
                  Based on released assessment responses.
                </p>

              </div>

            </div>


            {topicPerformance.length ? (

              <div className="assessment-list">

                {topicPerformance.map(t => (

                  <div
                    className="assessment-row"
                    key={t.topic}
                  >

                    <div>

                      <b>{t.topic}</b>

                      <small>
                        {t.earned_marks}/{t.total_marks} marks
                      </small>

                    </div>


                    <span
                      className={`role-badge ${
                        t.needs_attention ? "warning" : ""
                      }`}
                    >

                      {t.percentage}%

                      {t.needs_attention
                        ? " · Needs attention"
                        : ""}

                    </span>

                  </div>

                ))}

              </div>

            ) : (

              <div className="empty-state">

                Topic analytics will appear after students
                submit assessments and results are released.

              </div>

            )}

          </section>


          {/* CREATE ASSESSMENT */}

          <section className="content-card">

            <div className="card-heading">

              <div>

                <span className="eyebrow">
                  ASSESSMENT BUILDER
                </span>

                <h3>Create an assessment</h3>

                <p>
                  Build a draft, generate questions and review them
                  before publishing. The question marks must add
                  up to the assessment total.
                </p>

              </div>

            </div>


            <form
              className="form-grid"
              onSubmit={createAssessment}
            >

              <label>

                Assessment title

                <input
                  required
                  minLength="3"
                  value={assessmentForm.title}
                  onChange={e =>
                    setAssessmentForm({
                      ...assessmentForm,
                      title: e.target.value
                    })
                  }
                  placeholder="Weekly knowledge check"
                />

              </label>


              <label>

                Duration (minutes)

                <input
                  type="number"
                  min="1"
                  max="180"
                  required
                  value={assessmentForm.duration_minutes}
                  onChange={e =>
                    setAssessmentForm({
                      ...assessmentForm,
                      duration_minutes: e.target.value
                    })
                  }
                />

              </label>


              <label>

                Total marks

                <input
                  type="number"
                  min="1"
                  required
                  value={assessmentForm.total_marks}
                  onChange={e =>
                    setAssessmentForm({
                      ...assessmentForm,
                      total_marks: e.target.value
                    })
                  }
                />

              </label>


              <label>

                Passing marks

                <input
                  type="number"
                  min="1"
                  required
                  value={assessmentForm.passing_marks}
                  onChange={e =>
                    setAssessmentForm({
                      ...assessmentForm,
                      passing_marks: e.target.value
                    })
                  }
                />

              </label>


              <button
                className="btn btn-primary"
                disabled={busy}
              >
                Create draft assessment
              </button>

            </form>

          </section>


          {/* ASSESSMENT LIST */}

          <section className="content-card">

            <div className="card-heading">

              <div>

                <span className="eyebrow">
                  DRAFTS & PUBLISHED
                </span>

                <h3>Assessments for selected course</h3>

              </div>

            </div>


            {assessments.length ? (

              <div className="assessment-list">

                {assessments.map(a => (

                  <button
                    key={a.id}
                    onClick={() => loadQuestions(a.id)}
                    className={`assessment-row ${
                      String(a.id) === activeAssessment
                        ? "selected"
                        : ""
                    }`}
                  >

                    <div>

                      <b>{a.title}</b>

                      <small>
                        {a.duration_minutes} min ·
                        {a.total_marks} marks ·
                        {a.is_published ? "Published" : "Draft"}
                      </small>

                    </div>


                    <span className="role-badge">

                      {a.results_released
                        ? "Results released"
                        : a.is_published
                          ? "Published"
                          : "Review draft"}

                    </span>

                  </button>

                ))}

              </div>

            ) : (

              <div className="empty-state">
                No assessments have been created for this course.
              </div>

            )}

          </section>


          {/* RELEASE RESULTS */}

          {assessments
            .filter(a => a.is_published && !a.results_released)
            .map(a => (

              <div
                className="notice"
                key={`release-${a.id}`}
              >

                “{a.title}” is published.

                {" "}

                <button
                  className="table-action"
                  onClick={() => releaseResults(a.id)}
                >
                  Release results
                </button>

              </div>

            ))}

        </>

      )}


      {/* QUESTION MANAGEMENT */}

      {activeAssessment && (

        <section className="content-card">

          <div className="card-heading">

            <div>

              <span className="eyebrow">
                AI QUESTION ASSISTANT
              </span>

              <h3>Generate and review questions</h3>

              <p>
                AI-generated questions remain drafts until you approve them.
              </p>

            </div>

          </div>


          {/* AI GENERATION FORM */}

          <form
            className="form-grid ai-form"
            onSubmit={generate}
          >

            <label>

              Topic

              <input
                required
                minLength="2"
                value={aiForm.topic}
                onChange={e =>
                  setAiForm({
                    ...aiForm,
                    topic: e.target.value
                  })
                }
                placeholder="e.g. Python functions"
              />

            </label>


            <label>

              Difficulty

              <select
                value={aiForm.difficulty}
                onChange={e =>
                  setAiForm({
                    ...aiForm,
                    difficulty: e.target.value
                  })
                }
              >

                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>

              </select>

            </label>


            <label>

              Number of questions

              <input
                type="number"
                min="1"
                max="20"
                value={aiForm.number_of_questions}
                onChange={e =>
                  setAiForm({
                    ...aiForm,
                    number_of_questions: e.target.value
                  })
                }
              />

            </label>


            <button
              className="btn btn-primary"
              disabled={busy}
            >
              Generate questions
            </button>

          </form>


          {/* MANUAL QUESTION FORM */}

          <details className="manual-question">

            <summary>
              Add a question manually
            </summary>


            <form
              className="form-grid"
              onSubmit={addManualQuestion}
            >

              <label>

                Topic

                <input
                  required
                  value={manualQuestion.topic}
                  onChange={e =>
                    setManualQuestion({
                      ...manualQuestion,
                      topic: e.target.value
                    })
                  }
                />

              </label>


              <label>

                Question

                <input
                  required
                  value={manualQuestion.question_text}
                  onChange={e =>
                    setManualQuestion({
                      ...manualQuestion,
                      question_text: e.target.value
                    })
                  }
                />

              </label>


              {manualQuestion.options.map((o, i) => (

                <label key={i}>

                  Option {i + 1}

                  <input
                    required
                    value={o}
                    onChange={e =>
                      setManualQuestion({
                        ...manualQuestion,
                        options: manualQuestion.options.map(
                          (v, j) =>
                            j === i
                              ? e.target.value
                              : v
                        )
                      })
                    }
                  />

                </label>

              ))}


              <label>

                Correct answer

                <select
                  required
                  value={manualQuestion.correct_answer}
                  onChange={e =>
                    setManualQuestion({
                      ...manualQuestion,
                      correct_answer: e.target.value
                    })
                  }
                >

                  <option value="">
                    Select correct option
                  </option>

                  {manualQuestion.options
                    .filter(Boolean)
                    .map(o => (

                      <option
                        key={o}
                        value={o}
                      >
                        {o}
                      </option>

                    ))}

                </select>

              </label>


              <label>

                Difficulty

                <select
                  value={manualQuestion.difficulty}
                  onChange={e =>
                    setManualQuestion({
                      ...manualQuestion,
                      difficulty: e.target.value
                    })
                  }
                >

                  <option value="easy">Easy</option>
                  <option value="medium">Medium</option>
                  <option value="hard">Hard</option>

                </select>

              </label>


              <label>

                Marks

                <input
                  type="number"
                  min="1"
                  required
                  value={manualQuestion.marks}
                  onChange={e =>
                    setManualQuestion({
                      ...manualQuestion,
                      marks: e.target.value
                    })
                  }
                />

              </label>


              <button
                className="btn btn-primary"
                disabled={busy}
              >
                Add question
              </button>

            </form>

          </details>


          {/* GENERATED AND MANUAL QUESTIONS */}

          {questions.map(q => (

            <article
              className="question-review"
              key={q.id}
            >

              <div className="question-meta">

                <span className="role-badge">
                  {q.topic}
                </span>

                <span className="role-badge">
                  {q.difficulty}
                </span>

                <span className="role-badge">
                  {q.approval_status || "pending"}
                </span>

              </div>


              <b>{q.question_text}</b>


              <ol>

                {(q.options || []).map((o, i) => (

                  <li key={i}>
                    {o}
                  </li>

                ))}

              </ol>


              <p className="muted">
                Correct answer: {q.correct_answer}
              </p>


              {!assessments.find(
                a => String(a.id) === activeAssessment
              )?.is_published && (

                <div className="question-actions">

                  <button
                    className="btn btn-small btn-primary"
                    onClick={() => review(q.id, "approved")}
                  >
                    Approve
                  </button>


                  <button
                    className="btn btn-small btn-outline"
                    onClick={() => review(q.id, "rejected")}
                  >
                    Reject
                  </button>


                  <button
                    className="btn btn-small btn-outline"
                    onClick={() => editQuestion(q)}
                  >
                    Edit
                  </button>


                  <button
                    className="btn btn-small btn-outline"
                    onClick={() => deleteQuestion(q.id)}
                  >
                    Delete
                  </button>

                </div>

              )}

            </article>

          ))}


          <button
            className="btn btn-primary publish-button"
            onClick={publish}
            disabled={
              !questions.length ||
              assessments.find(
                a => String(a.id) === activeAssessment
              )?.is_published
            }
          >
            Publish assessment
          </button>

        </section>

      )}

    </AppShell>

  );

}
