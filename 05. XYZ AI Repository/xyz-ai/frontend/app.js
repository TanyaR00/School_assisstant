const API = "";

let state = {
  token: null,
  user: null,
  persona: null,
  sessionId: crypto.randomUUID(),
  language: "en",
  currentPage: "assistant",
  translations: {},
};

const LOCAL_TRANSLATIONS = {
  mr: {
    "Assistant": "सहाय्यक",
    "Attendance": "उपस्थिती",
    "Academics": "शैक्षणिक",
    "Timetable": "वेळापत्रक",
    "Assignments": "असाइनमेंट्स",
    "Exams": "परीक्षा",
    "School Information": "शाळेची माहिती",
    "Help & Support": "मदत आणि समर्थन",
    "Teacher Contact": "शिक्षक संपर्क",
    "Class Roster": "क्लास रोस्टर",
    "Management Overview": "व्यवस्थापन विहंगावलोकन",
    "Home": "मुखपृष्ठ",
    "At a Glance": "एका दृष्टीक्षेपात",
    "Overall Grade": "एकूणच ग्रेड",
    "Roll Number": "रोल नंबर",
    "Class": "वर्ग",
    "Class Size": "वर्ग आकार",
    "Total Students": "एकूण विद्यार्थी",
    "Quick Actions": "झटपट कृती",
    "School Attendance": "शालेय उपस्थिती",
    "Present": "उपस्थित",
    "Absent": "अनुपस्थित",
    "Overdue": "थकीत",
    "Upcoming": "येणारे",
    "Today": "आज",
    "Time": "वेळ",
    "Subject": "विषय",
    "Score": "गुणसंख्या",
    "Grade": "ग्रेड",
    "Title": "शीर्षक",
    "Due": "देय",
    "Status": "स्थिती",
    "Date": "दिनांक",
    "Day": "दिन",
    "Student": "विद्यार्थी",
    "Teacher": "शिक्षक",
    "Principal": "मुख्याध्यापक",
    "Sign in": "साइन इन करा",
    "Choose your account to continue": "सुरू ठेवण्यासाठी तुमचे खाते निवडा",
    "Unassigned": "नियुक्त न केलेले",
    "Subjects Covered": "कव्हर केलेले विषय",
    "Academic Assistant": "शैक्षणिक सहाय्यक",
    "Parent Support Assistant": "पालक सहाय्यक",
    "Teaching Assistant": "शिक्षण सहाय्यक",
    "Management Assistant": "मॅनेजमेंट असिस्टंट",
    "You're all caught up — no new notifications.": "कोणतीही नवीन सूचना नाही.",
    "Yes, please go ahead.": "होय, कृपया पुढे जा.",
    "My attendance": "माझी उपस्थिती",
    "My grades": "माझे ग्रेड",
    "My subjects": "माझे विषय",
    "My timetable": "माझे वेळापत्रक",
    "Homework": "गृहपाठ",
    "Child's attendance": "मुलाची उपस्थिती",
    "Child's grades": "मुलाचे ग्रेड",
    "Child's timetable": "मुलाचे वेळापत्रक",
    "Teacher's contact": "शिक्षक संपर्क",
    "Talk to teacher": "शिक्षकांशी चर्चा",
    "Mark attendance": "उपस्थिती चिन्हांकित करा",
    "Class attendance": "वर्ग उपस्थिती",
    "Class timetable": "वर्ग वेळापत्रक",
    "Assignments due": "देय असाइनमेंट्स",
    "Class roster": "वर्ग रोस्टर",
    "Overall attendance": "एकूण उपस्थिती",
    "Management overview": "व्यवस्थापन विहंगावलोकन",
    "Look up a student": "एक विद्यार्थी शोधा",
    "School info": "शाळेची माहिती",
    "Ask about attendance, grades, timetable…": "उपस्थिती, ग्रेड, वेळापत्रकाबद्दल विचारा...",
    "Idle": "निष्क्रिय",
    "Listening...": "ऐकत आहे...",
    "Thinking...": "विचार करत आहे...",
    "Speaking...": "बोलत आहे..."
  },
  hi: {
    "Assistant": "सहायक",
    "Attendance": "उपस्थिति",
    "Academics": "अकादमिक",
    "Timetable": "समय सारणी",
    "Assignments": "असाइनमेंट",
    "Exams": "परीक्षा",
    "School Information": "स्कूल की जानकारी",
    "Help & Support": "मदद और सहायता",
    "Teacher Contact": "शिक्षक संपर्क",
    "Class Roster": "कक्षा सूची",
    "Management Overview": "प्रबंधन अवलोकन",
    "Home": "होम",
    "At a Glance": "एक नज़र में",
    "Overall Grade": "कुल मिलाकर ग्रेड",
    "Roll Number": "अनुक्रमांक",
    "Class": "कक्षा",
    "Class Size": "कक्षा का आकार",
    "Total Students": "कुल छात्र",
    "Quick Actions": "त्वरित कार्रवाई",
    "School Attendance": "स्कूल में उपस्थिति",
    "Present": "उपस्थित",
    "Absent": "अनुपस्थित",
    "Overdue": "देय तिथि पार",
    "Upcoming": "आने वाले",
    "Today": "आज",
    "Time": "समय",
    "Subject": "विषय",
    "Score": "अंक",
    "Grade": "ग्रेड",
    "Title": "शीर्षक",
    "Due": "देय",
    "Status": "स्थिति",
    "Date": "दिनांक",
    "Day": "दिन",
    "Student": "छात्र",
    "Teacher": "शिक्षक",
    "Principal": "प्रधानाचार्य",
    "Sign in": "साइन इन करें",
    "Choose your account to continue": "जारी रखने के लिए अपना खाता चुनें",
    "Unassigned": "अनिर्धारित",
    "Subjects Covered": "कवर किए गए विषय",
    "Academic Assistant": "अकादमिक सहायक",
    "Parent Support Assistant": "अभिभावक सहायता सहायक",
    "Teaching Assistant": "शिक्षण सहायक",
    "Management Assistant": "प्रबंधन सहायक",
    "You're all caught up — no new notifications.": "कोई नया नोटिफिकेशन नहीं है।",
    "Yes, please go ahead.": "हाँ, कृपया आगे बढ़ें।",
    "My attendance": "मेरी उपस्थिति",
    "My grades": "मेरे ग्रेड",
    "My subjects": "मेरे विषय",
    "My timetable": "मेरी समय सारणी",
    "Homework": "गृहकार्य",
    "Child's attendance": "बच्चे की उपस्थिति",
    "Child's grades": "बच्चे के ग्रेड",
    "Child's timetable": "बच्चे की समय सारणी",
    "Teacher's contact": "शिक्षक संपर्क",
    "Talk to teacher": "शिक्षक से बात करें",
    "Mark attendance": "उपस्थिति दर्ज करें",
    "Class attendance": "कक्षा की उपस्थिति",
    "Class timetable": "कक्षा की समय सारणी",
    "Assignments due": "नियत असाइनमेंट",
    "Class roster": "कक्षा सूची",
    "Overall attendance": "कुल उपस्थिति",
    "Management overview": "प्रबंधन अवलोकन",
    "Look up a student": "छात्र की खोज करें",
    "School info": "स्कूल की जानकारी",
    "Ask about attendance, grades, timetable…": "उपस्थिति, ग्रेड, समय सारणी के बारे में पूछें...",
    "Idle": "निष्क्रिय",
    "Listening...": "सुन रहा हूँ...",
    "Thinking...": "सोच रहा हूँ...",
    "Speaking...": "बोल रहा हूँ..."
  }
};

const GREETING_TRANSLATIONS = {
  hi: "नमस्ते {name}! मैं आपकी सहायक हूँ।",
  ta: "வணக்கம் {name}! நான் உங்கள் உதவியாளர்.",
  te: "నమస్కారం {name}! నేను मी सहायक.",
  mr: "नमस्कार {name}! मी तुमचा सहाय्यक आहे.",
  bn: "নমস্কার {name}! আমি আপনার সহায়ক।",
  gu: "નમસ્તે {name}! હું તમારો સહાયક છું.",
  pa: "ਸਤ स्री अकाल {name}! मैं तुम्हारा सहायक हूँ।",
  kn: "ನಮಸ್ಕಾರ {name}! ನಾನು ನಿಮ್ಮ ಸಹಾಯಕ.",
  ml: "ನಮಸ್ಕಾರ {name}! ഞാൻ നിങ്ങളുടെ സഹായി.",
  ur: "السلام علیکم {name}! میں آپ का معاون ہوں۔",
};

const ICON_BY_ROLE = { student: "backpack", parent: "users", teacher: "presentation", principal: "landmark" };
const ROLE_LABEL = { student: "Student", parent: "Parent", teacher: "Teacher", principal: "Principal" };

const SIDEBAR_BY_ROLE = {
  student: [
    ["assistant", "Assistant", "message-square"], ["attendance", "Attendance", "calendar-check"], ["academics", "Academics", "book-open"],
    ["timetable", "Timetable", "calendar-days"], ["assignments", "Assignments", "clipboard-list"], ["exams", "Exams", "file-text"],
    ["school-info", "School Information", "school"], ["help", "Help & Support", "help-circle"],
  ],
  parent: [
    ["assistant", "Assistant", "message-square"], ["attendance", "Attendance", "calendar-check"], ["academics", "Academics", "book-open"],
    ["timetable", "Timetable", "calendar-days"], ["assignments", "Assignments", "clipboard-list"], ["exams", "Exams", "file-text"],
    ["teacher-contact", "Teacher Contact", "contact"], ["school-info", "School Information", "school"], ["help", "Help & Support", "help-circle"],
  ],
  teacher: [
    ["assistant", "Assistant", "message-square"], ["attendance", "Attendance", "calendar-check"], ["academics", "Academics", "book-open"],
    ["timetable", "Timetable", "calendar-days"], ["assignments", "Assignments", "clipboard-list"], ["exams", "Exams", "file-text"],
    ["roster", "Class Roster", "users"], ["school-info", "School Information", "school"], ["help", "Help & Support", "help-circle"],
  ],
  principal: [
    ["assistant", "Assistant", "message-square"], ["attendance", "Attendance", "calendar-check"], ["roster", "Management Overview", "landmark"],
    ["school-info", "School Information", "school"], ["help", "Help & Support", "help-circle"],
  ],
};

const TOPNAV_LINKS = [["assistant", "Home"], ["school-info", "School Information"]];

const QUICK_ACTIONS_BY_ROLE = {
  student: [
    { label: "My attendance", query: "What is my attendance?", icon: "calendar-check" },
    { label: "My grades", query: "What are my grades?", icon: "file-text" },
    { label: "My subjects", query: "What subjects do I have?", icon: "book-open" },
    { label: "My timetable", query: "What's my timetable?", icon: "calendar-days" },
    { label: "Homework", query: "What assignments do I have?", icon: "clipboard-list" },
  ],
  parent: [
    { label: "Child's attendance", query: "How much attendance does my child have?", icon: "calendar-check" },
    { label: "Child's grades", query: "What are my child's grades?", icon: "file-text" },
    { label: "Child's timetable", query: "What is my child's timetable?", icon: "calendar-days" },
    { label: "Teacher's contact", query: "Who is my child's teacher?", icon: "contact" },
    { label: "Talk to teacher", query: "I want to talk to the teacher", icon: "phone" },
  ],
  teacher: [
    { label: "Mark attendance", query: "Mark a student absent today", icon: "calendar-check" },
    { label: "Class attendance", query: "What is the class attendance?", icon: "users" },
    { label: "Class timetable", query: "What's the class timetable?", icon: "calendar-days" },
    { label: "Assignments due", query: "What assignments are due?", icon: "clipboard-list" },
    { label: "Class roster", query: "Who is in my class?", icon: "users" },
  ],
  principal: [
    { label: "Overall attendance", query: "What is the overall attendance?", icon: "calendar-check" },
    { label: "Management overview", query: "Give me a management overview", icon: "landmark" },
    { label: "Look up a student", query: "What is Rahul's attendance?", icon: "search" },
    { label: "School info", query: "Tell me about the school", icon: "school" },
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
  add_calendar_item: "Calendar updated", get_own_absences: "Absences",
};

const UI_LABELS = [
  "Assistant", "Attendance", "Academics", "Timetable", "Assignments", "Exams", 
  "School Information", "Help & Support", "Teacher Contact", "Class Roster", 
  "Management Overview", "Home", "At a Glance", "Overall Grade", "Roll Number", 
  "Class", "Class Size", "Total Students", "Quick Actions", "School Attendance",
  "Present", "Absent", "Overdue", "Upcoming", "Today", "Time", "Subject", "Score", 
  "Grade", "Title", "Due", "Status", "Date", "Day", "Student", "Teacher", "Principal",
  "Sign in", "Choose your account to continue", "Demo Environment", "Demo sign-in — no password needed. A real deployment would connect to the school's identity provider.",
  "School Assistant", "Your intelligent assistant for all school-related information and support — attendance, grades, timetable, assignments, and more, in your own language.",
  "Get information", "Attendance, grades, timetable, assignments and more.",
  "Talk naturally", "Chat in your language and get instant help.",
  "Role-based access", "Personalized information based on your role.",
  "Secure & safe", "Your data is protected — access is always authorized.",
  "Time", "Subject", "Score", "Grade", "Title", "Due", "Status", "Date", "Day", "Student", "Teacher",
  "Attendance Overview", "Attendance Trend", "This Week", "My Timetable", "Note: Timetable is subject to change. Please check regularly.",
  "Talk to your teacher", "Ask a question, share a concern, or request a call. We'll only confirm once the request is actually submitted.",
  "Request a call with teacher", "Contact school management", "For anything beyond your teacher's scope — admissions, fees, policy, escalations.",
  "Contact school management", "Ask the assistant", "Attendance, grades, timetable, assignments, exams — just ask, in your own words, in your own language.",
  "Open Assistant", "About your data", "Your role determines what you can see. Permissions are enforced by the server, never just by what the assistant says.",
  "Overall School Attendance", "Days Present", "Days Absent", "Weekly Attendance",
  "Average Score", "Term", "Subjects", "Unit Test", "Mid-Term", "Email", "Phone",
  "School Hours", "Academic Year", "Principal", "Classes", "Talk to Teacher", "Contact School Management",
  "Send", "Voice input", "Switch user", "Notifications", "Academic Assistant", "Parent Support Assistant",
  "Teaching Assistant", "Management Assistant", "Good", "Good standing", "students", "Today",
  "It's the weekend, so here's Monday's schedule", "Upcoming", "Overdue", "Present", "Absent",
  "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Mon", "Tue", "Wed", "Thu", "Fri",
  "My attendance", "My grades", "My subjects", "My timetable", "Homework", "Child's attendance",
  "Child's grades", "Child's timetable", "Teacher's contact", "Talk to teacher",
  "Mark attendance", "Class attendance", "Class timetable", "Assignments due",
  "Class roster", "Overall attendance", "Management overview", "Look up a student", "School info",
  "Ask about attendance, grades, timetable…", "Unassigned", "Subjects Covered",
  "Idle", "Listening...", "Thinking...", "Speaking..."
];

// ---------- Translation Helper ----------

function t(text) {
  if (state.language === "en" || !text) return text;
  return state.translations[text] || text;
}

async function fetchTranslations() {
  if (state.language === "en") {
    state.translations = {};
    return;
  }
  if (LOCAL_TRANSLATIONS[state.language]) {
    state.translations = LOCAL_TRANSLATIONS[state.language];
    return;
  }
  try {
    const res = await fetch(`${API}/api/translate/batch`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ texts: UI_LABELS, target_lang: state.language })
    });
    if (res.ok) {
      const data = await res.json();
      state.translations = {};
      UI_LABELS.forEach((label, idx) => {
        state.translations[label] = data.translated[idx];
      });
    }
  } catch (e) {
    console.error("Failed to load translations", e);
  }
}

function translateStaticHTML() {
  document.querySelectorAll("[data-translate]").forEach((el) => {
    const key = el.dataset.translate;
    el.textContent = t(key);
  });
  
  const chatInput = document.getElementById("chat-input");
  if (chatInput) {
    chatInput.placeholder = t("Ask about attendance, grades, timetable…");
  }
  
  const themeToggle = document.getElementById("theme-toggle");
  if (themeToggle) themeToggle.title = t("Toggle dark / light mode");
  const notifBtn = document.getElementById("notif-btn");
  if (notifBtn) notifBtn.title = t("Notifications");
  const logoutBtn = document.getElementById("logout-btn");
  if (logoutBtn) logoutBtn.title = t("Switch user");
  const micBtn = document.getElementById("mic-btn");
  if (micBtn) micBtn.title = t("Voice input");
}

// ---------- Theme ----------

function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  const btn = document.getElementById("theme-toggle");
  if (btn) {
    btn.innerHTML = "";
    btn.appendChild(el("i", { "data-lucide": theme === "dark" ? "sun" : "moon" }));
    if (window.lucide) lucide.createIcons();
  }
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

defEl = el; // alias backup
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
  const thead = el("thead", {}, el("tr", {}, columns.map((c) => el("th", { text: t(c.label) }))));
  const tbody = el("tbody", {}, rows.map((row) =>
    el("tr", {}, columns.map((c) => el("td", {}, c.render ? c.render(row) : document.createTextNode(row[c.key] ?? ""))))
  ));
  table.appendChild(thead);
  table.appendChild(tbody);
  return table;
}

function statusPill(text, kind) {
  return el("span", { class: `status-pill ${kind}`, text: t(text) });
}

function emptyState(icon, text) {
  const iconEl = el("i", { "data-lucide": icon });
  const wrapper = el("div", { class: "empty-state" }, [
    el("div", { class: "icon" }, [iconEl]),
    el("p", { text: t(text) })
  ]);
  setTimeout(() => { if (window.lucide) lucide.createIcons(); }, 0);
  return wrapper;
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

// ---------- AI Avatar Controller ----------

let mouthAnimId = null;

function setAvatarState(status) {
  const face = document.getElementById("avatar-face");
  const label = document.getElementById("avatar-status");
  if (!face || !label) return;

  face.className = "avatar-face";
  label.textContent = t(status);

  if (status === "Idle") {
    stopLipSync();
  } else if (status === "Thinking...") {
    face.classList.add("thinking");
    stopLipSync();
  } else if (status === "Listening...") {
    face.classList.add("listening");
    stopLipSync();
  } else if (status === "Speaking...") {
    face.classList.remove("thinking", "listening");
    startLipSync();
  }
}

function startLipSync() {
  const mouth = document.getElementById("avatar-mouth");
  if (!mouth) return;
  stopLipSync();

  function step() {
    const height = Math.floor(Math.random() * 12) + 4; // 4px to 16px
    const width = Math.floor(Math.random() * 6) + 18;  // 18px to 24px
    mouth.style.height = `${height}px`;
    mouth.style.width = `${width}px`;
    mouth.style.borderRadius = height > 8 ? "50%" : "0 0 14px 14px";
    mouth.style.bottom = `${24 - height/2}px`;
    mouthAnimId = requestAnimationFrame(step);
  }
  step();
}

function stopLipSync() {
  if (mouthAnimId) {
    cancelAnimationFrame(mouthAnimId);
    mouthAnimId = null;
  }
  const mouth = document.getElementById("avatar-mouth");
  if (mouth) {
    mouth.style.height = "";
    mouth.style.width = "";
    mouth.style.borderRadius = "";
    mouth.style.bottom = "";
  }
}

// ---------- Login screen ----------

async function loadUsers() {
  const res = await fetch(`${API}/api/users`);
  const users = await res.json();
  const list = document.getElementById("user-list");
  list.innerHTML = "";
  users.forEach((u) => {
    const avatarIcon = el("i", { "data-lucide": ICON_BY_ROLE[u.role] || "user" });
    const btn = el("button", { class: "user-btn", "data-role": u.role, onclick: () => login(u.id) }, [
      el("span", { class: "user-avatar" }, [avatarIcon]),
      el("span", { class: "user-info" }, [
        el("div", { class: "user-name", text: u.name }),
        el("div", { class: "role-tag", text: t(ROLE_LABEL[u.role]) || t(u.role) }),
      ]),
      el("span", { class: "chevron" }, [el("i", { "data-lucide": "chevron-right" })]),
    ]);
    list.appendChild(btn);
  });
  if (window.lucide) lucide.createIcons();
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

  await fetchTranslations();
  translateStaticHTML();

  document.getElementById("landing-screen").classList.add("hidden");
  document.getElementById("app-screen").classList.remove("hidden");
  document.getElementById("persona-title").textContent = t(data.persona.title);
  document.getElementById("user-name-label").textContent = data.user.name;
  document.getElementById("role-chip").textContent = t(ROLE_LABEL[data.user.role]) || t(data.user.role);

  const avatarIcon = ICON_BY_ROLE[data.user.role] || "user";
  const avatarBadge = document.getElementById("avatar-badge");
  avatarBadge.innerHTML = "";
  avatarBadge.appendChild(el("i", { "data-lucide": avatarIcon }));

  const chatAvatar = document.getElementById("chat-avatar");
  chatAvatar.innerHTML = "";
  chatAvatar.appendChild(el("i", { "data-lucide": avatarIcon }));

  document.getElementById("user-chip").dataset.role = data.user.role;
  document.getElementById("chat-header").dataset.role = data.user.role;
  
  // Set avatar theme role and idle state
  document.getElementById("avatar-box").dataset.role = data.user.role;
  setAvatarState("Idle");

  document.getElementById("messages").innerHTML = "";
  document.getElementById("escalation-actions").classList.add("hidden");

  await loadLanguages();
  renderQuickActions(data.user.role);
  renderSidebar(data.user.role);
  renderTopnav();

  let greeting = data.persona.greeting;
  if (state.language !== "en" && GREETING_TRANSLATIONS[state.language]) {
    greeting = GREETING_TRANSLATIONS[state.language];
  }
  addMessage("assistant", greeting.replace("{name}", data.user.name));

  goToPage("assistant");
  if (window.lucide) lucide.createIcons();
}

document.getElementById("logout-btn").onclick = () => {
  state.token = null;
  document.getElementById("app-screen").classList.add("hidden");
  document.getElementById("landing-screen").classList.remove("hidden");
  loadUsers();
};

document.getElementById("notif-btn").onclick = () => {
  showToast(t("You're all caught up — no new notifications."));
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
    const iconEl = el("i", { "data-lucide": icon });
    const btn = el("button", { class: "sidebar-item", "data-page": id, onclick: () => goToPage(id) }, [
      el("span", { class: "icon" }, [iconEl]), el("span", { text: t(label) }),
    ]);
    sidebar.appendChild(btn);
  });
  if (items.some(([id]) => id === "roster")) {
    document.getElementById("roster-title").textContent = role === "principal" ? t("Management Overview") : t("Class Roster");
  }
  if (window.lucide) lucide.createIcons();
}

function renderTopnav() {
  const nav = document.getElementById("topnav-links");
  nav.innerHTML = "";
  TOPNAV_LINKS.forEach(([id, label]) => {
    const btn = el("button", { class: "topnav-link", "data-page": id, text: t(label), onclick: () => goToPage(id) });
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
  setTimeout(() => { if (window.lucide) lucide.createIcons(); }, 50);
}

// ---------- At-a-Glance panel ----------

// ---------- Calendar Widget ----------

function renderCalendar(role, assignments, exams = [], events = []) {
  const container = document.getElementById("glance-calendar");
  if (!container) return;

  if (role !== "student" && role !== "parent") {
    container.classList.add("hidden");
    return;
  }
  container.classList.remove("hidden");

  const monthYearEl = document.getElementById("cal-month-year");
  const gridEl = document.getElementById("cal-grid");
  const eventsEl = document.getElementById("cal-events");

  gridEl.innerHTML = "";
  eventsEl.innerHTML = "";

  const today = new Date();
  const year = today.getFullYear();
  const month = today.getMonth();

  const monthNames = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  monthYearEl.textContent = `${t(monthNames[month])} ${year}`;

  const weekdays = ["M", "T", "W", "T", "F", "S", "S"];
  weekdays.forEach((w) => gridEl.appendChild(el("div", { class: "cal-day-head", text: w })));

  const firstDay = new Date(year, month, 1).getDay(); // Sunday=0
  const startOffset = firstDay === 0 ? 6 : firstDay - 1;
  const daysInMonth = new Date(year, month + 1, 0).getDate();

  for (let i = 0; i < startOffset; i++) {
    gridEl.appendChild(el("div", { class: "cal-cell empty" }));
  }

  const HOLIDAYS = {};
  const EVENTS = {};

  // Parse db events (holidays & events)
  if (events && events.length) {
    events.forEach((ev) => {
      const parts = ev.event_date.split("-");
      if (parseInt(parts[0]) === year && parseInt(parts[1]) === (month + 1)) {
        const day = parseInt(parts[2]);
        if (ev.event_type === "holiday") {
          HOLIDAYS[day] = { title: ev.title, isHoliday: true };
        } else {
          EVENTS[day] = { title: ev.title, isHoliday: false };
        }
      }
    });
  }

  // Parse db exams
  if (exams && exams.length) {
    exams.forEach((ex) => {
      const parts = ex.exam_date.split("-");
      if (parseInt(parts[0]) === year && parseInt(parts[1]) === (month + 1)) {
        const day = parseInt(parts[2]);
        EVENTS[day] = { title: `${ex.subject} ${ex.exam_type}`, isHoliday: false };
      }
    });
  }

  const assignmentDeadlines = {};
  if (assignments && assignments.length) {
    assignments.forEach((a) => {
      const parts = a.due_date.split("-");
      if (parseInt(parts[0]) === year && parseInt(parts[1]) === (month + 1)) {
        const day = parseInt(parts[2]);
        if (!assignmentDeadlines[day]) assignmentDeadlines[day] = [];
        assignmentDeadlines[day].push(a.title);
      }
    });
  }

  for (let d = 1; d <= daysInMonth; d++) {
    const cell = el("div", { class: "cal-cell" });
    cell.appendChild(el("span", { class: "day-num", text: String(d) }));

    const isToday = d === today.getDate() && month === today.getMonth() && year === today.getFullYear();
    if (isToday) cell.classList.add("today");

    if (HOLIDAYS[d]) {
      cell.classList.add("holiday");
      cell.title = t(HOLIDAYS[d].title);
    }
    if (EVENTS[d]) {
      cell.classList.add("event");
      cell.title = t(EVENTS[d].title);
    }
    if (assignmentDeadlines[d]) {
      cell.classList.add("assignment-due");
      cell.title = assignmentDeadlines[d].map(t).join(", ");
    }

    gridEl.appendChild(cell);
  }

  const eventsList = [];
  Object.entries(HOLIDAYS).forEach(([day, h]) => eventsList.push({ day, ...h }));
  Object.entries(EVENTS).forEach(([day, e]) => eventsList.push({ day, ...e }));
  Object.entries(assignmentDeadlines).forEach(([day, list]) => {
    list.forEach((title) => eventsList.push({ day, title: `${t("Homework Due")}: ${title}`, isAssignment: true }));
  });

  eventsList.sort((a, b) => parseInt(a.day) - parseInt(b.day));

  if (eventsList.length === 0) {
    eventsEl.appendChild(el("p", { class: "no-events", text: t("No events this month.") }));
  } else {
    eventsList.forEach((e) => {
      const dotClass = e.isHoliday ? "dot-holiday" : (e.isAssignment ? "dot-assignment" : "dot-event");
      const item = el("div", { class: "cal-event-item" }, [
        el("span", { class: `cal-event-dot ${dotClass}` }),
        el("span", { class: "cal-event-date", text: `${e.day} ${t(monthNames[month].slice(0, 3))}:` }),
        el("span", { class: "cal-event-title", text: e.title })
      ]);
      eventsEl.appendChild(item);
    });
  }
}

async function loadEscalations() {
  const container = document.getElementById("glance-escalations");
  if (!container) return;

  if (state.user.role !== "teacher" && state.user.role !== "principal") {
    container.classList.add("hidden");
    return;
  }
  container.classList.remove("hidden");

  const listEl = document.getElementById("esc-list");
  listEl.innerHTML = "";

  try {
    const res = await apiGet("/api/dashboard/escalations");
    if (res.__error || !res.escalations) {
      listEl.appendChild(el("p", { class: "no-escalations", text: t("Failed to load requests.") }));
      return;
    }

    if (res.escalations.length === 0) {
      listEl.appendChild(el("p", { class: "no-escalations", text: t("No pending requests.") }));
      return;
    }

    res.escalations.forEach((esc) => {
      const timeStr = esc.created_at ? new Date(esc.created_at).toLocaleDateString() + " " + new Date(esc.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : "";
      
      const statusSpan = el("span", { class: `esc-status ${esc.status}`, text: t(esc.status) });
      const resolveBtn = esc.status === "submitted" ? el("button", {
        class: "esc-resolve-btn",
        text: t("Resolve"),
        onclick: async () => {
          const r = await fetch(`${API}/api/dashboard/escalations/${esc.id}/resolve`, {
            method: "POST",
            headers: { Authorization: `Bearer ${state.token}` }
          });
          if (r.ok) {
            showToast(t("Request marked as resolved."));
            loadEscalations();
          }
        }
      }) : null;

      const item = el("div", { class: `esc-item ${esc.status}` }, [
        el("div", { class: "esc-header" }, [
          el("span", { class: "esc-student", text: esc.student_name }),
          el("span", { class: "esc-time", text: timeStr })
        ]),
        el("div", { class: "esc-context", text: esc.context }),
        el("div", { class: "esc-footer" }, [
          statusSpan,
          resolveBtn
        ])
      ]);
      listEl.appendChild(item);
    });
  } catch {
    listEl.appendChild(el("p", { class: "no-escalations", text: t("Failed to load requests.") }));
  }
}

// ---------- At-a-Glance panel ----------

async function loadGlance() {
  const s = await apiGet("/api/dashboard/summary");
  const box = document.getElementById("glance-stats");
  const actionsBox = document.getElementById("glance-actions");
  box.innerHTML = "";
  if (s.__error) { box.appendChild(emptyState("bar-chart-2", t("Summary isn't available right now."))); return; }

  const stats = [];
  if (s.attendance_pct !== undefined) stats.push(["Attendance", `${s.attendance_pct}%`, s.attendance_pct >= 90 ? "Good" : null]);
  if (s.grade_average !== undefined) stats.push(["Overall Grade", s.grade_letter || `${s.grade_average}%`, s.grade_average >= 75 ? "Good standing" : null]);
  if (s.class_name) stats.push(["Class", s.class_name, null]);
  if (s.roll_number !== undefined && s.roll_number !== null) stats.push(["Roll Number", String(s.roll_number), null]);
  if (s.class_size !== undefined) stats.push(["Class Size", `${s.class_size} ${t("students")}`, null]);
  if (s.overall_attendance_pct !== undefined) stats.push(["School Attendance", `${s.overall_attendance_pct}%`, null]);
  if (s.student_count !== undefined) stats.push(["Total Students", String(s.student_count), null]);

  stats.forEach(([label, value, sub]) => {
    box.appendChild(el("div", { class: "glance-stat" }, [
      el("div", { class: "g-label", text: t(label) }),
      el("div", { class: "g-value", text: value }),
      sub ? el("div", { class: "g-sub", text: t(sub) }) : null,
    ]));
  });

  // Render Calendar Widget / Escalations Widget
  if (state.user.role === "student" || state.user.role === "parent") {
    Promise.all([
      apiGet("/api/dashboard/assignments").catch(() => ({ assignments: [] })),
      apiGet("/api/dashboard/exams").catch(() => ({ exams: [] })),
      apiGet("/api/dashboard/calendar-events").catch(() => ({ events: [] }))
    ]).then(([resAssignments, resExams, resEvents]) => {
      const assignments = resAssignments.assignments || [];
      const exams = resExams.exams || [];
      const events = resEvents.events || [];
      renderCalendar(state.user.role, assignments, exams, events);
    }).catch(() => {
      renderCalendar(state.user.role, [], [], []);
    });
    const escBox = document.getElementById("glance-escalations");
    if (escBox) escBox.classList.add("hidden");
  } else {
    const calBox = document.getElementById("glance-calendar");
    if (calBox) calBox.classList.add("hidden");
    loadEscalations();
  }

  actionsBox.innerHTML = "";
  actionsBox.appendChild(el("h4", { text: t("Quick Actions") }));
  
  const actions = {
    student: [
      { label: "View Timetable", fn: () => goToPage("timetable"), icon: "calendar-days" },
      { label: "View Assignments", fn: () => goToPage("assignments"), icon: "clipboard-list" },
      { label: "View Exam Schedule", fn: () => goToPage("exams"), icon: "file-text" },
      { label: "Talk to Teacher", fn: () => escalateFromButton("teacher"), icon: "contact" }
    ],
    parent: [
      { label: "View Timetable", fn: () => goToPage("timetable"), icon: "calendar-days" },
      { label: "View Assignments", fn: () => goToPage("assignments"), icon: "clipboard-list" },
      { label: "Teacher Contact", fn: () => goToPage("teacher-contact"), icon: "contact" },
      { label: "Contact School", fn: () => escalateFromButton("management"), icon: "school" }
    ],
    teacher: [
      { label: "Class Roster", fn: () => goToPage("roster"), icon: "users" },
      { label: "Class Timetable", fn: () => goToPage("timetable"), icon: "calendar-days" },
      { label: "Assignments", fn: () => goToPage("assignments"), icon: "clipboard-list" }
    ],
    principal: [
      { label: "Management Overview", fn: () => goToPage("roster"), icon: "landmark" },
      { label: "School Information", fn: () => goToPage("school-info"), icon: "school" }
    ],
  }[state.user.role] || [];
  
  actions.forEach(({ label, fn, icon }) => {
    const iconEl = el("i", { "data-lucide": icon });
    actionsBox.appendChild(el("button", { class: "glance-btn", onclick: fn }, [
      iconEl, el("span", { text: t(label) })
    ]));
  });
  if (window.lucide) lucide.createIcons();
}

function escalateFromButton(target) {
  goToPage("assistant");
  sendMessage(target === "teacher" ? "I want to talk to the teacher" : "I want to contact school management");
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

  if (data.__error) { statsBox.appendChild(emptyState("calendar-check", t("Attendance data isn't available for this view."))); return; }

  if (data.days) {
    statsBox.appendChild(statCard(`${data.attendance_pct}%`, t("Overall Attendance"), data.attendance_pct >= 90 ? t("Good") : t("Keep it up")));
    statsBox.appendChild(statCard(String(data.present_days), t("Days Present"), null));
    statsBox.appendChild(statCard(String(data.total_days - data.present_days), t("Days Absent"), null, "accent-danger"));
    chartBox.appendChild(buildTrendChart(data.days));
    document.getElementById("attendance-table-title").textContent = t("Weekly Attendance");
    tableBox.appendChild(buildTable(
      [{ label: "Date", render: (r) => document.createTextNode(fmtDate(r.record_date)) },
       { label: "Day", render: (r) => document.createTextNode(t(r.weekday)) },
       { label: "Status", render: (r) => statusPill(t(r.status.charAt(0).toUpperCase() + r.status.slice(1)), r.status) }],
      data.days.slice(-7),
    ));
  } else if (data.students) {
    note.textContent = t("Showing class breakdown — no single personal trend for a teacher account.");
    document.getElementById("attendance-chart-panel").classList.add("hidden");
    const avg = data.students.length ? Math.round((data.students.reduce((s, r) => s + r.attendance_pct, 0) / data.students.length) * 10) / 10 : 0;
    statsBox.appendChild(statCard(`${avg}%`, t("Class Average"), null));
    statsBox.appendChild(statCard(String(data.students.length), t("Students"), null));
    document.getElementById("attendance-table-title").textContent = t("Class Attendance");
    tableBox.appendChild(buildTable([{ label: "Student", key: "student" }, { label: "Attendance", render: (r) => document.createTextNode(`${r.attendance_pct}%`) }], data.students));
  } else if (data.breakdown) {
    note.textContent = t("Showing school-wide breakdown.");
    document.getElementById("attendance-chart-panel").classList.add("hidden");
    statsBox.appendChild(statCard(`${data.overall_attendance_pct}%`, t("Overall School Attendance"), null));
    statsBox.appendChild(statCard(String(data.student_count), t("Total Students"), null));
    document.getElementById("attendance-table-title").textContent = t("Attendance by Student");
    tableBox.appendChild(buildTable([{ label: "Student", key: "student" }, { label: "Attendance", render: (r) => document.createTextNode(`${r.attendance_pct}%`) }], data.breakdown));
  }
  if (window.lucide) lucide.createIcons();
}

function statCard(value, label, sub, extraClass = "") {
  return el("div", { class: `stat-card ${extraClass}` }, [
    el("div", { class: "stat-value", text: value }),
    el("div", { class: "stat-label", text: t(label) }),
    sub ? el("div", { class: "stat-sub", text: t(sub) }) : null,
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
    ${points.map((p, i) => i % 2 === 0 ? `<text class="chart-axis-label" x="${p[0].toFixed(1)}" y="${h - 4}" text-anchor="middle">${t(days[i].weekday)}</text>` : "").join("")}
  `;
  return svg;
}

// ---------- Academics page ----------

async function loadAcademicsPage() {
  const data = await apiGet("/api/dashboard/academics");
  const box = document.getElementById("academics-content");
  box.innerHTML = "";
  if (data.__error) { box.appendChild(emptyState("book-open", t("Academic info isn't available for this view."))); return; }

  if (data.class_roster) {
    box.appendChild(el("div", { class: "panel" }, [
      el("h3", { text: `${t(data.class_roster.class_name)} — ${t("Subjects Covered")}` }),
      el("p", { text: data.subject_names.map(t).join(", "), style: "color:var(--text-muted);font-size:13px;" }),
    ]));
    box.appendChild(el("div", { class: "panel" }, [
      el("h3", { text: t("Students") }),
      buildTable([{ label: "Name", render: (r) => document.createTextNode(r) }], data.class_roster.students),
    ]));
    return;
  }

  box.appendChild(el("div", { class: "stat-grid" }, [
    statCard(`${data.average}%`, t("Average Score"), null),
    statCard(t(data.term), t("Term"), null),
    statCard(String(data.subjects.length), t("Subjects"), null),
  ]));
  box.appendChild(el("div", { class: "panel" }, [
    el("h3", { text: `${data.student}'s ${t("Grades")}` }),
    buildTable(
      [{ label: "Subject", render: (r) => document.createTextNode(t(r.subject)) },
       { label: "Score", render: (r) => document.createTextNode(`${r.score}%`) },
       { label: "Grade", render: (r) => statusPill(r.grade_letter, r.score >= 80 ? "present" : "upcoming") }],
      data.subjects,
    ),
  ]));
  if (window.lucide) lucide.createIcons();
}

// ---------- Timetable page ----------

async function loadTimetablePage() {
  const data = await apiGet("/api/dashboard/timetable");
  const box = document.getElementById("timetable-content");
  box.innerHTML = "";
  if (data.__error || !data.timetable) { box.appendChild(emptyState("calendar-days", t("Timetable isn't available for this view."))); return; }
  box.appendChild(buildTimetableGrid(data.timetable));
  if (window.lucide) lucide.createIcons();
}

function buildTimetableGrid(rows) {
  const days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"];
  const periods = [...new Set(rows.map((r) => r.period))].sort((a, b) => a - b);
  const byKey = {};
  rows.forEach((r) => { byKey[`${r.period}|${r.day_of_week}`] = r; });

  const grid = el("div", { class: "timetable-grid" });
  grid.appendChild(el("div", { class: "tt-cell head", text: t("Time") }));
  days.forEach((d) => grid.appendChild(el("div", { class: "tt-cell head", text: t(d) })));

  periods.forEach((p) => {
    const sample = rows.find((r) => r.period === p);
    grid.appendChild(el("div", { class: "tt-cell time", text: sample ? `${sample.start_time}` : `P${p}` }));
    days.forEach((d) => {
      const r = byKey[`${p}|${d}`];
      grid.appendChild(el("div", { class: "tt-cell" }, r ? [
        el("div", { class: "tt-subject", text: t(r.subject) }), el("div", { class: "tt-room", text: r.teacher_name }),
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
  if (data.__error || !data.assignments) { box.appendChild(emptyState("clipboard-list", t("No assignments to show for this view."))); return; }
  if (!data.assignments.length) { box.appendChild(emptyState("check-circle", t("Nothing posted right now — you're all caught up."))); return; }
  const today = new Date().toISOString().slice(0, 10);
  box.appendChild(buildTable(
    [{ label: "Subject", render: (r) => document.createTextNode(t(r.subject)) },
     { label: "Title", render: (r) => document.createTextNode(t(r.title)) },
     { label: "Due", render: (r) => document.createTextNode(fmtDate(r.due_date)) },
     { label: "Status", render: (r) => statusPill(t(r.due_date < today ? "Overdue" : "Upcoming"), r.due_date < today ? "overdue" : "upcoming") }],
    data.assignments,
  ));
  if (window.lucide) lucide.createIcons();
}

// ---------- Exams page ----------

async function loadExamsPage() {
  const data = await apiGet("/api/dashboard/exams");
  const box = document.getElementById("exams-content");
  box.innerHTML = "";
  if (data.__error || !data.exams) { box.appendChild(emptyState("file-text", t("No exam schedule to show for this view."))); return; }
  if (!data.exams.length) { box.appendChild(emptyState("file-text", t("No exams scheduled right now."))); return; }
  box.appendChild(buildTable(
    [{ label: "Subject", render: (r) => document.createTextNode(t(r.subject)) },
     { label: "Type", render: (r) => document.createTextNode(t(r.exam_type)) },
     { label: "Date", render: (r) => document.createTextNode(fmtDate(r.exam_date)) }],
    data.exams,
  ));
  if (window.lucide) lucide.createIcons();
}

// ---------- Teacher contact page ----------

async function loadTeacherContactPage() {
  const data = await apiGet("/api/dashboard/teacher-contact");
  const box = document.getElementById("teacher-contact-content");
  box.innerHTML = "";
  if (data.__error) { box.appendChild(emptyState("contact", t("Teacher contact info isn't available yet."))); return; }
  
  const btnPhoneIcon = el("i", { "data-lucide": "phone" });
  const requestCallBtn = el("button", { class: "glance-btn", onclick: () => escalateFromButton("teacher") }, [
    btnPhoneIcon, el("span", { text: t("Request a call with the teacher") })
  ]);
  
  box.appendChild(el("div", { class: "panel" }, [
    el("h3", { text: data.teacher_name }),
    el("p", { style: "margin:8px 0;color:var(--text-muted);font-size:13px;display:flex;align-items:center;gap:8px;" }, [
      el("i", { "data-lucide": "mail", style: "width:16px;height:16px;" }), document.createTextNode(`${t("Email")}: ${data.email}`)
    ]),
    el("p", { style: "margin:8px 0;color:var(--text-muted);font-size:13px;display:flex;align-items:center;gap:8px;" }, [
      el("i", { "data-lucide": "phone", style: "width:16px;height:16px;" }), document.createTextNode(`${t("Phone")}: ${data.phone}`)
    ]),
    requestCallBtn,
  ]));
  if (window.lucide) lucide.createIcons();
}

// ---------- Roster / management overview page ----------

async function loadRosterPage() {
  const data = await apiGet("/api/dashboard/roster");
  const box = document.getElementById("roster-content");
  box.innerHTML = "";
  if (data.__error) { box.appendChild(emptyState("users", t("Not available for this view."))); return; }

  if (data.students) {
    box.appendChild(el("div", { class: "panel" }, [
      el("h3", { text: `${t(data.class_name)} — ${data.students.length} ${t("students")}` }),
      buildTable([{ label: "Name", render: (r) => document.createTextNode(r) }], data.students),
    ]));
  } else if (data.classes) {
    box.appendChild(el("div", { class: "stat-grid" }, [statCard(String(data.student_count), t("Total Students"), null), statCard(String(data.classes.length), t("Classes"), null)]));
    box.appendChild(el("div", { class: "panel" }, [
      el("h3", { text: t("Classes") }),
      buildTable([{ label: "Class", render: (r) => document.createTextNode(t(r.class_name)) }, { label: "Teacher", render: (r) => document.createTextNode(r.teacher_name || t("Unassigned")) }], data.classes),
    ]));
  }
  if (window.lucide) lucide.createIcons();
}

// ---------- School info page ----------

async function loadSchoolInfoPage() {
  const data = await apiGet("/api/dashboard/school-info");
  const box = document.getElementById("school-info-content");
  box.innerHTML = "";
  if (data.__error) { box.appendChild(emptyState("school", t("School info isn't available."))); return; }
  box.appendChild(el("div", { class: "stat-grid" }, [
    statCard(t(data.timings), t("School Hours"), null), statCard(data.academic_year, t("Academic Year"), null),
  ]));
  box.appendChild(el("div", { class: "panel" }, [
    el("h3", { text: data.name }),
    el("p", { style: "margin:8px 0;color:var(--text-muted);font-size:13px;display:flex;align-items:center;gap:8px;" }, [
      el("i", { "data-lucide": "map-pin", style: "width:16px;height:16px;" }), document.createTextNode(data.address)
    ]),
    el("p", { style: "margin:8px 0;color:var(--text-muted);font-size:13px;display:flex;align-items:center;gap:8px;" }, [
      el("i", { "data-lucide": "phone", style: "width:16px;height:16px;" }), document.createTextNode(data.phone)
    ]),
    el("p", { style: "margin:8px 0;color:var(--text-muted);font-size:13px;display:flex;align-items:center;gap:8px;" }, [
      el("i", { "data-lucide": "mail", style: "width:16px;height:16px;" }), document.createTextNode(data.email)
    ]),
    el("p", { style: "margin:8px 0;color:var(--text-muted);font-size:13px;display:flex;align-items:center;gap:8px;" }, [
      el("i", { "data-lucide": "user", style: "width:16px;height:16px;" }), document.createTextNode(`${t("Principal")}: ${data.principal_name}`)
    ]),
  ]));
  if (window.lucide) lucide.createIcons();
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
  actions.forEach(({ label, query, icon }) => {
    const iconEl = el("i", { "data-lucide": icon, style: "width:14px;height:14px;" });
    bar.appendChild(el("button", { type: "button", class: "quick-chip", onclick: () => sendMessage(query) }, [
      iconEl, el("span", { text: t(label) })
    ]));
  });
  bar.classList.toggle("hidden", actions.length === 0);
  if (window.lucide) lucide.createIcons();
}

async function loadLanguages() {
  const res = await fetch(`${API}/api/languages`);
  const langs = await res.json();
  const sel = document.getElementById("language-select");
  sel.innerHTML = "";
  Object.entries(langs).forEach(([code, name]) => sel.appendChild(el("option", { value: code, text: name })));
  sel.value = state.language;
  sel.onchange = async () => {
    state.language = sel.value;
    await fetchTranslations();
    translateStaticHTML();
    if (state.user) {
      document.getElementById("role-chip").textContent = t(ROLE_LABEL[state.user.role]) || t(state.user.role);
      document.getElementById("persona-title").textContent = t(state.persona.title);
      renderSidebar(state.user.role);
      renderTopnav();
      goToPage(state.currentPage);
    } else {
      loadUsers();
    }
  };
}

// ---------- Chat ----------

function structuredTableFor(intent, toolResult) {
  if (!toolResult) return null;
  if (["get_own_grades", "get_child_grades", "get_student_academic_info"].includes(intent) && toolResult.subjects) {
    return buildTable([{ label: "Subject", render: (r) => document.createTextNode(t(r.subject)) },
                        { label: "Score", render: (r) => document.createTextNode(`${r.score}%`) },
                        { label: "Grade", key: "grade_letter" }], toolResult.subjects);
  }
  if (["get_own_assignments", "get_child_assignments", "get_class_assignments"].includes(intent) && toolResult.assignments) {
    return buildTable([{ label: "Subject", render: (r) => document.createTextNode(t(r.subject)) },
                        { label: "Title", render: (r) => document.createTextNode(t(r.title)) },
                        { label: "Due", render: (r) => document.createTextNode(fmtDate(r.due_date)) }], toolResult.assignments);
  }
  if (["get_own_exams", "get_child_exams", "get_class_exams"].includes(intent) && toolResult.exams) {
    return buildTable([{ label: "Subject", render: (r) => document.createTextNode(t(r.subject)) },
                        { label: "Type", render: (r) => document.createTextNode(t(r.exam_type)) },
                        { label: "Date", render: (r) => document.createTextNode(fmtDate(r.exam_date)) }], toolResult.exams);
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
    const tagIconName = meta.denied ? "shield-alert" : "check-circle";
    const tagIcon = el("i", { "data-lucide": tagIconName, style: "width:12px;height:12px;display:inline-block;vertical-align:middle;margin-right:4px;" });
    
    const tagSpan = el("span", { class: `tag ${meta.denied ? "denied-tag" : "ok-tag"}` }, [
      tagIcon, document.createTextNode(t(meta.denied ? "Denied" : meta.tag))
    ]);
    
    row.appendChild(el("div", { class: "msg-meta" }, [
      tagSpan,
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
  if (window.lucide) lucide.createIcons();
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
  const iconEl = el("i", { "data-lucide": "alert-triangle", style: "width:16px;height:16px;margin-right:8px;vertical-align:middle;" });
  const banner = el("div", { class: "error-banner" }, [
    el("span", {}, [iconEl, document.createTextNode(t(message))])
  ]);
  if (retryText) {
    banner.appendChild(el("button", { text: t("Try again"), onclick: () => { slot.innerHTML = ""; sendMessage(retryText); } }));
  }
  slot.appendChild(banner);
  if (window.lucide) lucide.createIcons();
}

async function sendMessage(text) {
  if (!text.trim()) return;
  document.getElementById("error-banner-slot").innerHTML = "";
  addMessage("user", text);
  setTyping(true);
  
  // Set avatar status to thinking
  setAvatarState("Thinking...");

  let res;
  try {
    res = await fetch(`${API}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${state.token}` },
      body: JSON.stringify({ message: text, session_id: state.sessionId, language: state.language }),
    });
  } catch { 
    setTyping(false); 
    setAvatarState("Idle");
    showError("Couldn't reach the server — check your connection.", text); 
    return; 
  }

  setTyping(false);
  if (!res.ok) { 
    setAvatarState("Idle");
    showError("Something went wrong talking to the server.", text); 
    return; 
  }

  const data = await res.json();
  let tag = TOOL_LABELS[data.intent] || null;
  if (data.missing_info && data.missing_info.length > 0) {
      tag = null; // Don't show success badges if we are clarifying
  }
  
  addMessage("assistant", data.reply, { denied: data.denied, tag, intent: data.intent, toolResult: data.tool_result });
  speak(data.reply);

  if (data.intent === "add_calendar_item" && !data.denied && (!data.missing_info || data.missing_info.length === 0)) {
    loadGlance();
  }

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
  btn.onclick = () => { document.getElementById("escalation-actions").classList.add("hidden"); sendMessage(t("Yes, please go ahead.")); };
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
  recognition.onstart = () => { 
    recognizing = true; 
    micBtn.classList.add("recording"); 
    setAvatarState("Listening...");
  };
  recognition.onend = () => { 
    recognizing = false; 
    micBtn.classList.remove("recording"); 
  };
  recognition.onerror = () => {
    recognizing = false;
    micBtn.classList.remove("recording");
    setAvatarState("Idle");
  };
  recognition.onresult = (event) => {
    setAvatarState("Idle");
    sendMessage(event.results[0][0].transcript);
  };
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
  if (!("speechSynthesis" in window)) {
    setAvatarState("Idle");
    return;
  }
  const utter = new SpeechSynthesisUtterance(text);
  utter.lang = langToSpeechCode(state.language);
  
  utter.onstart = () => {
    setAvatarState("Speaking...");
  };
  utter.onend = () => {
    setAvatarState("Idle");
  };
  utter.onerror = () => {
    setAvatarState("Idle");
  };

  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(utter);
}

// ---------- Init ----------

loadUsers();
setupVoice();
if (window.lucide) lucide.createIcons();
