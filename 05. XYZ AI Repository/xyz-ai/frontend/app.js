const API = "";

let state = {
  token: null,
  user: null,
  persona: null,
  sessionId: crypto.randomUUID(),
  language: "en",
  currentPage: "assistant",
};

const AVATAR_BY_ROLE = { student: "🎒", parent: "🧑‍🧒", teacher: "🧑‍🏫", principal: "🏛️" };
const ROLE_LABEL = { student: "Student", parent: "Parent", teacher: "Teacher", principal: "Principal" };

const SIDEBAR_BY_ROLE = {
  student: [
    ["assistant", "Assistant", "💬"], ["attendance", "Attendance", "📅"], ["academics", "Academics", "📚"],
    ["timetable", "Timetable", "🗓️"], ["assignments", "Assignments", "📓"], ["exams", "Exams", "📝"],
    ["school-info", "School Information", "🏫"], ["help", "Help & Support", "❓"],
  ],
  parent: [
    ["assistant", "Assistant", "💬"], ["attendance", "Attendance", "📅"], ["academics", "Academics", "📚"],
    ["timetable", "Timetable", "🗓️"], ["assignments", "Assignments", "📓"], ["exams", "Exams", "📝"],
    ["teacher-contact", "Teacher Contact", "👩‍🏫"], ["school-info", "School Information", "🏫"], ["help", "Help & Support", "❓"],
  ],
  teacher: [
    ["assistant", "Assistant", "💬"], ["attendance", "Attendance", "📅"], ["academics", "Academics", "📚"],
    ["timetable", "Timetable", "🗓️"], ["assignments", "Assignments", "📓"], ["exams", "Exams", "📝"],
    ["roster", "Class Roster", "👥"], ["school-info", "School Information", "🏫"], ["help", "Help & Support", "❓"],
  ],
  principal: [
    ["assistant", "Assistant", "💬"], ["attendance", "Attendance", "📅"], ["roster", "Management Overview", "🏛️"],
    ["school-info", "School Information", "🏫"], ["help", "Help & Support", "❓"],
  ],
};

const TOPNAV_LINKS = [["assistant", "Home"], ["school-info", "School Information"]];

const QUICK_ACTIONS_BY_ROLE = {
  student: [
    ["📅 My attendance", "What is my attendance?"], ["📝 My grades", "What are my grades?"],
    ["📚 My subjects", "What subjects do I have?"], ["🗓️ My timetable", "What's my timetable?"],
    ["📓 Homework", "What assignments do I have?"],
  ],
  parent: [
    ["📅 Child's attendance", "How much attendance does my child have?"], ["📝 Child's grades", "What are my child's grades?"],
    ["🗓️ Child's timetable", "What is my child's timetable?"], ["👩‍🏫 Teacher's contact", "Who is my child's teacher?"],
    ["☎️ Talk to teacher", "I am not satisfied, I want to talk to the teacher"],
  ],
  teacher: [
    ["✅ Mark attendance", "Mark a student absent today"], ["📊 Class attendance", "What is the class attendance?"],
    ["🗓️ Class timetable", "What's the class timetable?"], ["📓 Assignments due", "What assignments are due?"],
    ["👥 Class roster", "Who is in my class?"],
  ],
  principal: [
    ["📊 Overall attendance", "What is the overall attendance?"], ["🏛️ Management overview", "Give me a management overview"],
    ["🔍 Look up a student", "What is Rahul's attendance?"], ["💬 School info", "Tell me about the school"],
  ],
};

const TOOL_LABELS = {
  get_own_attendance: "Attendance", get_child_attendance: "Attendance", get_any_attendance: "Attendance",
  get_class_attendance: "Class attendance", get_school_analytics: "School analytics",
  mark_attendance: "Attendance updated",
  get_own_grades: "Grades", get_child_grades: "Grades", get_student_academic_info: "Academic info",
  get_own_subjects: "Subjects", get_child_subjects: "Subjects", get_class_subjects: "Subjects",
  get_own_timetable: "Timetable", get_child_timetable: "Timetable", get_class_timetable: "Timetable",
  get_own_assignments: "Assignments", get_child_assignments: "Assignments", get_class_assignments: "Assignments",
  get_own_exams: "Exams", get_child_exams: "Exams", get_class_exams: "Exams",
  get_class_students: "Class roster", get_management_overview: "Management overview",
  get_teacher_contact: "Teacher contact", get_own_profile: "Profile",
  get_school_info: "School info", get_today_date: "Date",
  escalate_to_teacher: "Escalation started", escalate_to_management: "Escalation started",
  confirm_escalation: "Escalation confirmed", cancel_escalation: "Escalation cancelled",
};

// ---------- Theme ----------

function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  const btn = document.getElementById("theme-toggle");
  if (btn) btn.textContent = theme === "dark" ? "☀️" : "🌙";
  localStorage.setItem("xyz-ai-theme", theme);
}

function toggleTheme() {
  const current = document.documentElement.getAttribute("data-theme") || "light";
  applyTheme(current === "dark" ? "light" : "dark");
}

document.getElementById("theme-toggle").onclick = toggleTheme;
applyTheme(document.documentElement.getAttribute("data-theme") || "light");

// ---------- Small helpers ----------

function fmtTime(d = new Date()) {
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function fmtDate(iso) {
  try { return new Date(iso + "T00:00:00").toLocaleDateString([], { month: "short", day: "numeric" }); }
  catch { return iso; }
}

function el(tag, attrs = {}, children = []) {
  const node = document.createElement(tag);
  Object.entries(attrs).forEach(([k, v]) => {
    if (k === "class") node.className = v;
    else if (k === "text") node.textContent = v;
    else if (k.startsWith("on")) node[k] = v;
    else node.setAttribute(k, v);
  });
  (Array.isArray(children) ? children : [children]).forEach((c) => c && node.appendChild(c));
  return node;
}

function buildTable(columns, rows) {
  const table = el("table", { class: "data-table" });
  const thead = el("thead", {}, el("tr", {}, columns.map((c) => el("th", { text: c.label }))));
  const tbody = el("tbody", {}, rows.map((row) =>
    el("tr", {}, columns.map((c) => el("td", {}, c.render ? c.render(row) : document.createTextNode(row[c.key] ?? ""))))
  ));
  table.appendChild(thead);
  table.appendChild(tbody);
  return table;
}

function statusPill(text, kind) {
  return el("span", { class: `status-pill ${kind}`, text });
}

function emptyState(icon, text) {
  return el("div", { class: "empty-state" }, [el("div", { class: "icon", text: icon }), el("p", { text })]);
}

async function apiGet(path) {
  try {
    const res = await fetch(`${API}${path}`, { headers: { Authorization: `Bearer ${state.token}` } });
    if (!res.ok) return { __error: res.status, detail: (await res.json().catch(() => ({}))).detail };
    return await res.json();
  } catch {
    return { __error: 0 };
  }
}

// ---------- Login screen ----------

async function loadUsers() {
  const res = await fetch(`${API}/api/users`);
  const users = await res.json();
  const list = document.getElementById("user-list");
  list.innerHTML = "";
  users.forEach((u) => {
    const btn = el("button", { class: "user-btn", "data-role": u.role, onclick: () => login(u.id) }, [
      el("span", { class: "user-avatar", text: AVATAR_BY_ROLE[u.role] || "🙂" }),
      el("span", { class: "user-info" }, [
        el("div", { class: "user-name", text: u.name }),
        el("div", { class: "role-tag", text: ROLE_LABEL[u.role] || u.role }),
      ]),
      el("span", { class: "chevron", text: "›" }),
    ]);
    list.appendChild(btn);
  });
}

async function login(userId) {
  let res;
  try {
    res = await fetch(`${API}/api/login`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ user_id: userId }),
    });
  } catch { alert("Couldn't reach the server. Is the backend running?"); return; }
  if (!res.ok) { alert("Login failed — that account couldn't be found."); return; }

  const data = await res.json();
  state.token = data.token;
  state.user = data.user;
  state.persona = data.persona;
  state.sessionId = crypto.randomUUID();

  document.getElementById("landing-screen").classList.add("hidden");
  document.getElementById("app-screen").classList.remove("hidden");
  document.getElementById("persona-title").textContent = data.persona.title;
  document.getElementById("user-name-label").textContent = data.user.name;
  document.getElementById("role-chip").textContent = ROLE_LABEL[data.user.role] || data.user.role;

  const avatar = AVATAR_BY_ROLE[data.user.role] || "🤖";
  document.getElementById("avatar-badge").textContent = avatar;
  document.getElementById("chat-avatar").textContent = avatar;
  document.getElementById("user-chip").dataset.role = data.user.role;
  document.getElementById("chat-header").dataset.role = data.user.role;

  document.getElementById("messages").innerHTML = "";
  document.getElementById("escalation-actions").classList.add("hidden");

  await loadLanguages();
  renderQuickActions(data.user.role);
  renderSidebar(data.user.role);
  renderTopnav();
  addMessage("assistant", data.persona.greeting.replace("{name}", data.user.name));

  goToPage("assistant");
}

document.getElementById("logout-btn").onclick = () => {
  state.token = null;
  document.getElementById("app-screen").classList.add("hidden");
  document.getElementById("landing-screen").classList.remove("hidden");
};

document.getElementById("notif-btn").onclick = () => {
  showToast("You're all caught up — no new notifications.");
};

let toastTimer = null;
function showToast(text) {
  let toast = document.getElementById("toast");
  if (!toast) {
    toast = el("div", { id: "toast" });
    toast.style.position = "fixed";
    toast.style.bottom = "20px";
    toast.style.right = "20px";
    toast.style.background = "var(--surface)";
    toast.style.border = "1px solid var(--border)";
    toast.style.borderRadius = "10px";
    toast.style.padding = "10px 16px";
    toast.style.fontSize = "13px";
    toast.style.boxShadow = "var(--shadow-md)";
    toast.style.zIndex = "999";
    document.body.appendChild(toast);
  }
  toast.textContent = text;
  toast.style.display = "block";
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { toast.style.display = "none"; }, 2500);
}

// ---------- Navigation ----------

function renderSidebar(role) {
  const items = SIDEBAR_BY_ROLE[role] || SIDEBAR_BY_ROLE.student;
  const sidebar = document.getElementById("sidebar");
  sidebar.innerHTML = "";
  items.forEach(([id, label, icon]) => {
    const btn = el("button", { class: "sidebar-item", "data-page": id, onclick: () => goToPage(id) }, [
      el("span", { class: "icon", text: icon }), el("span", { text: label }),
    ]);
    sidebar.appendChild(btn);
  });
  if (items.some(([id]) => id === "roster")) {
    document.getElementById("roster-title").textContent = role === "principal" ? "Management Overview" : "Class Roster";
  }
}

function renderTopnav() {
  const nav = document.getElementById("topnav-links");
  nav.innerHTML = "";
  TOPNAV_LINKS.forEach(([id, label]) => {
    const btn = el("button", { class: "topnav-link", "data-page": id, text: label, onclick: () => goToPage(id) });
    nav.appendChild(btn);
  });
}

const PAGE_LOADERS = {
  assistant: loadGlance,
  attendance: loadAttendancePage,
  academics: loadAcademicsPage,
  timetable: loadTimetablePage,
  assignments: loadAssignmentsPage,
  exams: loadExamsPage,
  "teacher-contact": loadTeacherContactPage,
  roster: loadRosterPage,
  "school-info": loadSchoolInfoPage,
  help: null,
};

function goToPage(pageId) {
  state.currentPage = pageId;
  document.querySelectorAll(".page").forEach((p) => p.classList.toggle("active", p.id === `page-${pageId}`));
  document.querySelectorAll(".sidebar-item, .topnav-link").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.page === pageId);
  });
  const loader = PAGE_LOADERS[pageId];
  if (loader) loader();
}

// ---------- At-a-Glance panel ----------

async function loadGlance() {
  const s = await apiGet("/api/dashboard/summary");
  const box = document.getElementById("glance-stats");
  const actionsBox = document.getElementById("glance-actions");
  box.innerHTML = "";
  if (s.__error) { box.appendChild(emptyState("📊", "Summary isn't available right now.")); return; }

  const stats = [];
  if (s.attendance_pct !== undefined) stats.push(["Attendance", `${s.attendance_pct}%`, s.attendance_pct >= 90 ? "Good" : null]);
  if (s.grade_average !== undefined) stats.push(["Overall Grade", s.grade_letter || `${s.grade_average}%`, s.grade_average >= 75 ? "Good standing" : null]);
  if (s.class_name) stats.push(["Class", s.class_name, null]);
  if (s.roll_number !== undefined && s.roll_number !== null) stats.push(["Roll Number", String(s.roll_number), null]);
  if (s.class_size !== undefined) stats.push(["Class Size", `${s.class_size} students`, null]);
  if (s.overall_attendance_pct !== undefined) stats.push(["School Attendance", `${s.overall_attendance_pct}%`, null]);
  if (s.student_count !== undefined) stats.push(["Total Students", String(s.student_count), null]);

  stats.forEach(([label, value, sub]) => {
    box.appendChild(el("div", { class: "glance-stat" }, [
      el("div", { class: "g-label", text: label }),
      el("div", { class: "g-value", text: value }),
      sub ? el("div", { class: "g-sub", text: sub }) : null,
    ]));
  });

  actionsBox.innerHTML = "<h4>Quick Actions</h4>";
  const actions = {
    student: [["🗓️ View Timetable", () => goToPage("timetable")], ["📓 View Assignments", () => goToPage("assignments")],
              ["📝 View Exam Schedule", () => goToPage("exams")], ["☎️ Talk to Teacher", () => escalateFromButton("teacher")]],
    parent: [["🗓️ View Timetable", () => goToPage("timetable")], ["📓 View Assignments", () => goToPage("assignments")],
             ["👩‍🏫 Teacher Contact", () => goToPage("teacher-contact")], ["🏫 Contact School", () => escalateFromButton("management")]],
    teacher: [["👥 Class Roster", () => goToPage("roster")], ["🗓️ Class Timetable", () => goToPage("timetable")],
              ["📓 Assignments", () => goToPage("assignments")]],
    principal: [["🏛️ Management Overview", () => goToPage("roster")], ["🏫 School Information", () => goToPage("school-info")]],
  }[state.user.role] || [];
  actions.forEach(([label, fn]) => {
    actionsBox.appendChild(el("button", { class: "glance-btn", text: label, onclick: fn }));
  });
}

function escalateFromButton(target) {
  goToPage("assistant");
  sendMessage(target === "teacher" ? "I am not satisfied, I want to talk to the teacher" : "I am not satisfied, I want to contact school management");
}

// ---------- Attendance page ----------

async function loadAttendancePage() {
  const data = await apiGet("/api/dashboard/attendance");
  const statsBox = document.getElementById("attendance-stats");
  const chartBox = document.getElementById("attendance-chart");
  const tableBox = document.getElementById("attendance-table");
  const note = document.getElementById("attendance-note");
  statsBox.innerHTML = ""; chartBox.innerHTML = ""; tableBox.innerHTML = ""; note.textContent = "";
  document.getElementById("attendance-chart-panel").classList.remove("hidden");

  if (data.__error) { statsBox.appendChild(emptyState("📅", "Attendance data isn't available for this view.")); return; }

  if (data.days) {
    // Student / parent: personal trend view
    statsBox.appendChild(statCard(`${data.attendance_pct}%`, "Overall Attendance", data.attendance_pct >= 90 ? "Good" : "Keep it up"));
    statsBox.appendChild(statCard(String(data.present_days), "Days Present", null));
    statsBox.appendChild(statCard(String(data.total_days - data.present_days), "Days Absent", null, "accent-danger"));
    chartBox.appendChild(buildTrendChart(data.days));
    document.getElementById("attendance-table-title").textContent = "Last 7 School Days";
    tableBox.appendChild(buildTable(
      [{ label: "Date", render: (r) => document.createTextNode(fmtDate(r.record_date)) },
       { label: "Day", key: "weekday" },
       { label: "Status", render: (r) => statusPill(r.status, r.status) }],
      data.days.slice(-7),
    ));
  } else if (data.students) {
    // Teacher: class breakdown
    note.textContent = "Showing class breakdown — no single personal trend for a teacher account.";
    document.getElementById("attendance-chart-panel").classList.add("hidden");
    const avg = data.students.length ? Math.round((data.students.reduce((s, r) => s + r.attendance_pct, 0) / data.students.length) * 10) / 10 : 0;
    statsBox.appendChild(statCard(`${avg}%`, "Class Average", null));
    statsBox.appendChild(statCard(String(data.students.length), "Students", null));
    document.getElementById("attendance-table-title").textContent = "Class Attendance";
    tableBox.appendChild(buildTable([{ label: "Student", key: "student" }, { label: "Attendance", render: (r) => document.createTextNode(`${r.attendance_pct}%`) }], data.students));
  } else if (data.breakdown) {
    // Principal: school-wide breakdown
    note.textContent = "Showing school-wide breakdown.";
    document.getElementById("attendance-chart-panel").classList.add("hidden");
    statsBox.appendChild(statCard(`${data.overall_attendance_pct}%`, "Overall School Attendance", null));
    statsBox.appendChild(statCard(String(data.student_count), "Total Students", null));
    document.getElementById("attendance-table-title").textContent = "Attendance by Student";
    tableBox.appendChild(buildTable([{ label: "Student", key: "student" }, { label: "Attendance", render: (r) => document.createTextNode(`${r.attendance_pct}%`) }], data.breakdown));
  }
}

function statCard(value, label, sub, extraClass = "") {
  return el("div", { class: `stat-card ${extraClass}` }, [
    el("div", { class: "stat-value", text: value }),
    el("div", { class: "stat-label", text: label }),
    sub ? el("div", { class: "stat-sub", text: sub }) : null,
  ]);
}

function buildTrendChart(days) {
  const w = 640, h = 180, pad = 24;
  const stepX = days.length > 1 ? (w - pad * 2) / (days.length - 1) : 0;
  const yFor = (status) => (status === "present" ? pad : h - pad);
  const points = days.map((d, i) => [pad + i * stepX, yFor(d.status)]);
  const linePath = points.map((p, i) => `${i === 0 ? "M" : "L"}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ");
  const areaPath = `${linePath} L${points[points.length - 1][0].toFixed(1)},${h - pad} L${points[0][0].toFixed(1)},${h - pad} Z`;

  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  svg.innerHTML = `
    <path class="chart-area" d="${areaPath}"></path>
    <path class="chart-line" d="${linePath}"></path>
    ${points.map((p, i) => `<circle class="chart-dot ${days[i].status}" cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="4"></circle>`).join("")}
    ${points.map((p, i) => i % 2 === 0 ? `<text class="chart-axis-label" x="${p[0].toFixed(1)}" y="${h - 4}" text-anchor="middle">${days[i].weekday}</text>` : "").join("")}
  `;
  return svg;
}

// ---------- Academics page ----------

async function loadAcademicsPage() {
  const data = await apiGet("/api/dashboard/academics");
  const box = document.getElementById("academics-content");
  box.innerHTML = "";
  if (data.__error) { box.appendChild(emptyState("📚", "Academic info isn't available for this view.")); return; }

  if (data.class_roster) {
    // Teacher variant: roster + subjects covered
    box.appendChild(el("div", { class: "panel" }, [
      el("h3", { text: `${data.class_roster.class_name} — Subjects Covered` }),
      el("p", { text: data.subject_names.join(", "), style: "color:var(--text-muted);font-size:13px;" }),
    ]));
    box.appendChild(el("div", { class: "panel" }, [
      el("h3", { text: "Students" }),
      buildTable([{ label: "Name", render: (r) => document.createTextNode(r) }], data.class_roster.students),
    ]));
    return;
  }

  box.appendChild(el("div", { class: "stat-grid" }, [
    statCard(`${data.average}%`, "Average Score", null),
    statCard(data.term, "Term", null),
    statCard(String(data.subjects.length), "Subjects", null),
  ]));
  box.appendChild(el("div", { class: "panel" }, [
    el("h3", { text: `${data.student}'s Grades` }),
    buildTable(
      [{ label: "Subject", key: "subject" }, { label: "Score", render: (r) => document.createTextNode(`${r.score}%`) },
       { label: "Grade", render: (r) => statusPill(r.grade_letter, r.score >= 80 ? "present" : "upcoming") }],
      data.subjects,
    ),
  ]));
}

// ---------- Timetable page ----------

async function loadTimetablePage() {
  const data = await apiGet("/api/dashboard/timetable");
  const box = document.getElementById("timetable-content");
  box.innerHTML = "";
  if (data.__error || !data.timetable) { box.appendChild(emptyState("🗓️", "Timetable isn't available for this view.")); return; }
  box.appendChild(buildTimetableGrid(data.timetable));
}

function buildTimetableGrid(rows) {
  const days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"];
  const periods = [...new Set(rows.map((r) => r.period))].sort((a, b) => a - b);
  const byKey = {};
  rows.forEach((r) => { byKey[`${r.period}|${r.day_of_week}`] = r; });

  const grid = el("div", { class: "timetable-grid" });
  grid.appendChild(el("div", { class: "tt-cell head", text: "Time" }));
  days.forEach((d) => grid.appendChild(el("div", { class: "tt-cell head", text: d.slice(0, 3) })));

  periods.forEach((p) => {
    const sample = rows.find((r) => r.period === p);
    grid.appendChild(el("div", { class: "tt-cell time", text: sample ? `${sample.start_time}` : `P${p}` }));
    days.forEach((d) => {
      const r = byKey[`${p}|${d}`];
      grid.appendChild(el("div", { class: "tt-cell" }, r ? [
        el("div", { class: "tt-subject", text: r.subject }), el("div", { class: "tt-room", text: r.teacher_name }),
      ] : []));
    });
  });
  return grid;
}

// ---------- Assignments page ----------

async function loadAssignmentsPage() {
  const data = await apiGet("/api/dashboard/assignments");
  const box = document.getElementById("assignments-content");
  box.innerHTML = "";
  if (data.__error || !data.assignments) { box.appendChild(emptyState("📓", "No assignments to show for this view.")); return; }
  if (!data.assignments.length) { box.appendChild(emptyState("✅", "Nothing posted right now — you're all caught up.")); return; }
  const today = new Date().toISOString().slice(0, 10);
  box.appendChild(buildTable(
    [{ label: "Subject", key: "subject" }, { label: "Title", key: "title" },
     { label: "Due", render: (r) => document.createTextNode(fmtDate(r.due_date)) },
     { label: "Status", render: (r) => statusPill(r.due_date < today ? "Overdue" : "Upcoming", r.due_date < today ? "overdue" : "upcoming") }],
    data.assignments,
  ));
}

// ---------- Exams page ----------

async function loadExamsPage() {
  const data = await apiGet("/api/dashboard/exams");
  const box = document.getElementById("exams-content");
  box.innerHTML = "";
  if (data.__error || !data.exams) { box.appendChild(emptyState("📝", "No exam schedule to show for this view.")); return; }
  if (!data.exams.length) { box.appendChild(emptyState("📝", "No exams scheduled right now.")); return; }
  box.appendChild(buildTable(
    [{ label: "Subject", key: "subject" }, { label: "Type", key: "exam_type" },
     { label: "Date", render: (r) => document.createTextNode(fmtDate(r.exam_date)) }],
    data.exams,
  ));
}

// ---------- Teacher contact page ----------

async function loadTeacherContactPage() {
  const data = await apiGet("/api/dashboard/teacher-contact");
  const box = document.getElementById("teacher-contact-content");
  box.innerHTML = "";
  if (data.__error) { box.appendChild(emptyState("👩‍🏫", "Teacher contact info isn't available yet.")); return; }
  box.appendChild(el("div", { class: "panel" }, [
    el("h3", { text: data.teacher_name }),
    el("p", { text: `Email: ${data.email}`, style: "margin:4px 0;color:var(--text-muted);font-size:13px;" }),
    el("p", { text: `Phone: ${data.phone}`, style: "margin:4px 0 16px;color:var(--text-muted);font-size:13px;" }),
    el("button", { class: "glance-btn", text: "☎️ Request a call with the teacher", onclick: () => escalateFromButton("teacher") }),
  ]));
}

// ---------- Roster / management overview page ----------

async function loadRosterPage() {
  const data = await apiGet("/api/dashboard/roster");
  const box = document.getElementById("roster-content");
  box.innerHTML = "";
  if (data.__error) { box.appendChild(emptyState("👥", "Not available for this view.")); return; }

  if (data.students) {
    box.appendChild(el("div", { class: "panel" }, [
      el("h3", { text: `${data.class_name} — ${data.students.length} students` }),
      buildTable([{ label: "Name", render: (r) => document.createTextNode(r) }], data.students),
    ]));
  } else if (data.classes) {
    box.appendChild(el("div", { class: "stat-grid" }, [statCard(String(data.student_count), "Total Students", null), statCard(String(data.classes.length), "Classes", null)]));
    box.appendChild(el("div", { class: "panel" }, [
      el("h3", { text: "Classes" }),
      buildTable([{ label: "Class", key: "class_name" }, { label: "Teacher", render: (r) => document.createTextNode(r.teacher_name || "Unassigned") }], data.classes),
    ]));
  }
}

// ---------- School info page ----------

async function loadSchoolInfoPage() {
  const data = await apiGet("/api/dashboard/school-info");
  const box = document.getElementById("school-info-content");
  box.innerHTML = "";
  if (data.__error) { box.appendChild(emptyState("🏫", "School info isn't available.")); return; }
  box.appendChild(el("div", { class: "stat-grid" }, [
    statCard(data.timings, "School Hours", null), statCard(data.academic_year, "Academic Year", null),
  ]));
  box.appendChild(el("div", { class: "panel" }, [
    el("h3", { text: data.name }),
    el("p", { text: `📍 ${data.address}`, style: "margin:4px 0;color:var(--text-muted);font-size:13px;" }),
    el("p", { text: `📞 ${data.phone}`, style: "margin:4px 0;color:var(--text-muted);font-size:13px;" }),
    el("p", { text: `✉️ ${data.email}`, style: "margin:4px 0;color:var(--text-muted);font-size:13px;" }),
    el("p", { text: `Principal: ${data.principal_name}`, style: "margin:4px 0;color:var(--text-muted);font-size:13px;" }),
  ]));
}

// ---------- Help page escalation buttons ----------

document.querySelectorAll("[data-help-escalate]").forEach((btn) => {
  btn.onclick = () => escalateFromButton(btn.dataset.helpEscalate);
});
document.querySelectorAll("[data-goto]").forEach((btn) => {
  btn.onclick = () => goToPage(btn.dataset.goto);
});

// ---------- Quick actions (chat) ----------

function renderQuickActions(role) {
  const bar = document.getElementById("quick-actions");
  const actions = QUICK_ACTIONS_BY_ROLE[role] || [];
  bar.innerHTML = "";
  actions.forEach(([label, text]) => {
    bar.appendChild(el("button", { type: "button", class: "quick-chip", text: label, onclick: () => sendMessage(text) }));
  });
  bar.classList.toggle("hidden", actions.length === 0);
}

async function loadLanguages() {
  const res = await fetch(`${API}/api/languages`);
  const langs = await res.json();
  const sel = document.getElementById("language-select");
  sel.innerHTML = "";
  Object.entries(langs).forEach(([code, name]) => sel.appendChild(el("option", { value: code, text: name })));
  sel.value = "en";
  sel.onchange = () => (state.language = sel.value);
}

// ---------- Chat ----------

// Maps a chat intent to how its tool_result should render as a small table
// underneath the reply text — the same structured data the dashboard pages
// use, just surfaced inline when it comes back through the chat.
function structuredTableFor(intent, toolResult) {
  if (!toolResult) return null;
  if (["get_own_grades", "get_child_grades", "get_student_academic_info"].includes(intent) && toolResult.subjects) {
    return buildTable([{ label: "Subject", key: "subject" }, { label: "Score", render: (r) => document.createTextNode(`${r.score}%`) },
                        { label: "Grade", key: "grade_letter" }], toolResult.subjects);
  }
  if (["get_own_assignments", "get_child_assignments", "get_class_assignments"].includes(intent) && toolResult.assignments) {
    return buildTable([{ label: "Subject", key: "subject" }, { label: "Title", key: "title" }, { label: "Due", render: (r) => document.createTextNode(fmtDate(r.due_date)) }], toolResult.assignments);
  }
  if (["get_own_exams", "get_child_exams", "get_class_exams"].includes(intent) && toolResult.exams) {
    return buildTable([{ label: "Subject", key: "subject" }, { label: "Type", key: "exam_type" }, { label: "Date", render: (r) => document.createTextNode(fmtDate(r.exam_date)) }], toolResult.exams);
  }
  if (intent === "get_class_attendance" && toolResult.students) {
    return buildTable([{ label: "Student", key: "student" }, { label: "Attendance", render: (r) => document.createTextNode(`${r.attendance_pct}%`) }], toolResult.students);
  }
  if (intent === "get_class_students" && toolResult.students) {
    return buildTable([{ label: "Student", render: (r) => document.createTextNode(r) }], toolResult.students);
  }
  return null;
}

function addMessage(role, text, meta = {}) {
  const container = document.getElementById("messages");
  const row = el("div", { class: `msg-row ${role}` });
  row.appendChild(el("div", { class: `msg${meta.denied ? " denied" : ""}`, text }));

  if (role === "assistant" && (meta.tag || meta.denied)) {
    row.appendChild(el("div", { class: "msg-meta" }, [
      el("span", { class: `tag ${meta.denied ? "denied-tag" : "ok-tag"}`, text: meta.denied ? "Denied" : meta.tag }),
      el("span", { text: fmtTime() }),
    ]));
  } else {
    row.appendChild(el("div", { class: "msg-time", text: fmtTime() }));
  }

  container.appendChild(row);

  const table = role === "assistant" && !meta.denied ? structuredTableFor(meta.intent, meta.toolResult) : null;
  if (table) {
    const wrap = el("div", { class: "msg-table-wrap" }, table);
    container.appendChild(wrap);
  }

  container.scrollTop = container.scrollHeight;
  return row;
}

function setTyping(on) {
  document.getElementById("typing-indicator").classList.toggle("hidden", !on);
  document.querySelector(".send-btn").disabled = on;
  if (on) {
    const container = document.getElementById("messages");
    container.scrollTop = container.scrollHeight + 60;
  }
}

function showError(message, retryText) {
  const slot = document.getElementById("error-banner-slot");
  slot.innerHTML = "";
  const banner = el("div", { class: "error-banner" }, [el("span", { text: `⚠️ ${message}` })]);
  if (retryText) {
    banner.appendChild(el("button", { text: "Try again", onclick: () => { slot.innerHTML = ""; sendMessage(retryText); } }));
  }
  slot.appendChild(banner);
}

async function sendMessage(text) {
  if (!text.trim()) return;
  document.getElementById("error-banner-slot").innerHTML = "";
  addMessage("user", text);
  setTyping(true);

  let res;
  try {
    res = await fetch(`${API}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${state.token}` },
      body: JSON.stringify({ message: text, session_id: state.sessionId, language: state.language }),
    });
  } catch { setTyping(false); showError("Couldn't reach the server — check your connection.", text); return; }

  setTyping(false);
  if (!res.ok) { showError("Something went wrong talking to the server.", text); return; }

  const data = await res.json();
  const tag = TOOL_LABELS[data.intent] || null;
  addMessage("assistant", data.reply, { denied: data.denied, tag, intent: data.intent, toolResult: data.tool_result });
  speak(data.reply);

  const escalationBar = document.getElementById("escalation-actions");
  if (data.intent === "escalate_to_teacher" || data.intent === "escalate_to_management") escalationBar.classList.remove("hidden");
  else if (data.intent === "confirm_escalation" || data.intent === "cancel_escalation") escalationBar.classList.add("hidden");
}

document.getElementById("chat-form").onsubmit = (e) => {
  e.preventDefault();
  const input = document.getElementById("chat-input");
  const text = input.value;
  input.value = "";
  sendMessage(text);
};

document.querySelectorAll(".escalate-btn").forEach((btn) => {
  btn.onclick = () => { document.getElementById("escalation-actions").classList.add("hidden"); sendMessage("Yes, please go ahead."); };
});

// ---------- Voice input (Web Speech API) ----------

let recognition = null;
let recognizing = false;

function setupVoice() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const micBtn = document.getElementById("mic-btn");
  if (!SR) { micBtn.disabled = true; micBtn.title = "Voice input not supported in this browser"; return; }
  recognition = new SR();
  recognition.continuous = false;
  recognition.interimResults = false;
  recognition.onstart = () => { recognizing = true; micBtn.classList.add("recording"); };
  recognition.onend = () => { recognizing = false; micBtn.classList.remove("recording"); };
  recognition.onresult = (event) => sendMessage(event.results[0][0].transcript);
  micBtn.onclick = () => {
    if (recognizing) { recognition.stop(); return; }
    recognition.lang = langToSpeechCode(state.language);
    recognition.start();
  };
}

function langToSpeechCode(code) {
  const map = { en: "en-IN", hi: "hi-IN", ta: "ta-IN", te: "te-IN", mr: "mr-IN", bn: "bn-IN", gu: "gu-IN", pa: "pa-IN", kn: "kn-IN", ml: "ml-IN", ur: "ur-IN" };
  return map[code] || "en-IN";
}

function speak(text) {
  if (!("speechSynthesis" in window)) return;
  const utter = new SpeechSynthesisUtterance(text);
  utter.lang = langToSpeechCode(state.language);
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(utter);
}

// ---------- Init ----------

loadUsers();
setupVoice();
