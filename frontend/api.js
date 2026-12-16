// Backend base URLs
const BACKEND_ORIGIN = "http://127.0.0.1:5000";
const API_BASE_URL = `${BACKEND_ORIGIN}/api`;
const HEALTH_URL = `${BACKEND_ORIGIN}/health`;

async function apiRequest(endpoint, options = {}) {
  const url = `${API_BASE_URL}${endpoint}`;
  const config = {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  };

  const response = await fetch(url, config);
  let data = null;
  try {
    data = await response.json();
  } catch (e) {
    data = null;
  }

  if (!response.ok) {
    const msg =
      (data &&
        (data.error ||
          (Array.isArray(data.errors)
            ? data.errors.join(", ")
            : data.message))) ||
      `Request failed (${response.status})`;
    throw new Error(msg);
  }

  return data;
}

const SmartClassAPI = {
  // Health Check
  checkHealth: async () => {
    const res = await fetch(HEALTH_URL);
    if (!res.ok) throw new Error("Backend server unreachable");
    return res.json();
  },

  createSubject: ({
    subject_name,
    department = "CSE",
    semester_id = null,
    periods_per_week = 4,
  }) =>
    apiRequest("/subjects", {
      method: "POST",
      body: JSON.stringify({
        subject_name,
        department,
        semester_id,
        periods_per_week,
      }),
    }),

  // Semesters & Subjects
  getSemesters: () => apiRequest("/semesters"),
  getSubjects: (department = "") =>
    apiRequest(
      `/subjects${department ? `?department=${encodeURIComponent(department)}` : ""}`,
    ),

  // Admin: Add new Semester + Sections from UI
  createSemester: (semesterNumber, sections = ["A", "B"]) =>
    apiRequest("/semesters", {
      method: "POST",
      body: JSON.stringify({
        semester_number: Number(semesterNumber),
        sections: sections,
      }),
    }),

  // Fetch substitution history so both substitute & absent teachers see alerts
  getSubstitutions: () => apiRequest("/substitutions"),

  // Teachers
  getTeachers: (department = "", status = "") => {
    const params = new URLSearchParams();
    if (department) params.append("department", department);
    if (status) params.append("status", status);
    const qs = params.toString();
    return apiRequest(`/teachers${qs ? `?${qs}` : ""}`);
  },
  getTeacherById: (teacherId) => apiRequest(`/teachers/${teacherId}`),

  // Deepthi's RAG Policy Assistant (via Flask bridge -> FastAPI :8001)
  checkPolicyHealth: () => apiRequest("/policy/health"),
  askPolicy: (question, topK = 3) =>
    apiRequest("/policy/ask", {
      method: "POST",
      body: JSON.stringify({ question, top_k: topK }),
    }),
  getPolicyDocuments: () => apiRequest("/policy/documents"),
  indexPolicyRules: () => apiRequest("/rules/index", { method: "POST" }),

  // Timetable Generation, Retrieval & Approval
  generateTimetable: (semesterId) =>
    apiRequest("/timetable/generate", {
      method: "POST",
      body: JSON.stringify({ semester_id: Number(semesterId) }),
    }),
  getTimetable: (semesterId) => apiRequest(`/timetable/${semesterId}`),
  approveTimetableSlot: (timetableId) =>
    apiRequest(`/timetable/${timetableId}/approve`, { method: "PUT" }),
  disapproveTimetableSlot: (timetableId) =>
    apiRequest(`/timetable/${timetableId}/disapprove`, { method: "PUT" }),

  // Leave Requests & Admin Approval
  getLeaves: (status = "") =>
    apiRequest(
      `/leaves${status ? `?status=${encodeURIComponent(status)}` : ""}`,
    ),
  submitLeave: (payload) =>
    apiRequest("/leaves", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  approveLeave: (leaveId, approvedBy = "admin") =>
    apiRequest(`/leaves/${leaveId}/approve`, {
      method: "PUT",
      body: JSON.stringify({ approved_by: approvedBy }),
    }),
  rejectLeave: (leaveId, approvedBy = "admin") =>
    apiRequest(`/leaves/${leaveId}/reject`, {
      method: "PUT",
      body: JSON.stringify({ approved_by: approvedBy }),
    }),

  // Substitute Recommendation & Approval
  recommendSubstitutes: ({
    absent_teacher_id,
    subject_id,
    section_id,
    date,
    period_number,
  }) => {
    const params = new URLSearchParams({
      absent_teacher_id,
      subject_id,
      section_id,
      date,
      period_number,
    });
    return apiRequest(`/substitutions/recommend?${params.toString()}`);
  },
  approveSubstitution: (payload) =>
    apiRequest("/substitutions/approve", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
