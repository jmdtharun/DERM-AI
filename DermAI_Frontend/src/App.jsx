import { useState, useEffect, useRef } from "react";
import "./App.css";
import LandingPageView from "./LandingPage";
import {
  API_BASE_URL,
  login,
  register,
  getMe,
  uploadImage,
  predictCase,
  getCases,
  getCase,
  getConditions,
  getCaseGradcam,
  getSystemAnalytics,
  saveCaseIntake,
  saveCaseConsult,
  downloadCasePdf,
  downloadCaseCsv,
  downloadCaseJson,
  downloadAllCasesCsv,
} from "./api";

function renderNavIcon(type) {
  switch (type) {
    case "dashboard":
      return <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="3" y="3" width="7" height="7"></rect><rect x="14" y="3" width="7" height="7"></rect><rect x="14" y="14" width="7" height="7"></rect><rect x="3" y="14" width="7" height="7"></rect></svg>;
    case "analysis":
      return <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"></path><circle cx="12" cy="13" r="4"></circle></svg>;
    case "consult":
      return <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M4.5 3v5a7.5 7.5 0 0 0 15 0V3"></path><path d="M12 15.5v3a2.5 2.5 0 0 0 5 0v-1.5"></path><circle cx="17" cy="17" r="1"></circle></svg>;
    case "history":
      return <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg>;
    case "clinician":
      return <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="8.5" cy="7" r="4"></circle><polyline points="17 11 19 13 23 9"></polyline></svg>;
    case "metrics":
      return <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><line x1="12" y1="20" x2="12" y2="10"></line><line x1="18" y1="20" x2="18" y2="4"></line><line x1="6" y1="20" x2="6" y2="16"></line></svg>;
    case "library":
      return <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"></path><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"></path></svg>;
    case "architecture":
      return <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="2" y="2" width="20" height="8" rx="2" ry="2"></rect><rect x="2" y="14" width="20" height="8" rx="2" ry="2"></rect><line x1="6" y1="6" x2="6.01" y2="6"></line><line x1="6" y1="18" x2="6.01" y2="18"></line></svg>;
    default:
      return null;
  }
}

const FALLBACK_CONDITIONS = {
  ACK: {
    code: "ACK",
    name: "Actinic Keratosis",
    common_name: "Solar Keratosis / Precancerous Patch",
    category: "Precancerous",
    risk_level: "Moderate",
    risk_color: "#eab308",
    description: "A rough, scaly patch on the skin caused by chronic UV radiation.",
    symptoms: "Rough, sandpaper-like scaly patch, pink/red base, burning sensation.",
    recommendation: "Consult a dermatologist for dermoscopy, cryotherapy or topical treatments.",
  },
  BCC: {
    code: "BCC",
    name: "Basal Cell Carcinoma",
    common_name: "Basal Cell Skin Cancer",
    category: "Malignant (Non-Melanoma)",
    risk_level: "High",
    risk_color: "#f97316",
    description: "The most common skin cancer worldwide. Rarely metastasizes but can be locally destructive.",
    symptoms: "Pearly bump, rolled border, central ulceration, telangiectasia.",
    recommendation: "Prompt dermatologist review for biopsy and surgical excision.",
  },
  MEL: {
    code: "MEL",
    name: "Melanoma",
    common_name: "Malignant Melanoma",
    category: "Malignant (Melanoma)",
    risk_level: "Critical",
    risk_color: "#ef4444",
    description: "The deadliest form of skin cancer arising from melanocytes.",
    symptoms: "Follows ABCDE criteria: Asymmetry, irregular Borders, varied Colors, Diameter >6mm, Evolving.",
    recommendation: "URGENT consultation with a dermatologist or surgical oncologist.",
  },
  NEV: {
    code: "NEV",
    name: "Melanocytic Nevus",
    common_name: "Common Mole / Birthmark",
    category: "Benign",
    risk_level: "Low",
    risk_color: "#10b981",
    description: "A benign non-cancerous proliferation of melanocytic cells.",
    symptoms: "Evenly pigmented brown or tan macule/papule with well-defined borders.",
    recommendation: "Routine clinical self-monitoring. Seek review if changes occur.",
  },
  SCC: {
    code: "SCC",
    name: "Squamous Cell Carcinoma",
    common_name: "Squamous Cell Skin Cancer",
    category: "Malignant (Non-Melanoma)",
    risk_level: "High",
    risk_color: "#ea580c",
    description: "Second most prevalent skin cancer with potential to spread to regional lymph nodes.",
    symptoms: "Firm red nodule, keratotic crusted papule, non-healing ulcer.",
    recommendation: "Prompt specialist biopsy and surgical resection.",
  },
  SEK: {
    code: "SEK",
    name: "Seborrheic Keratosis",
    common_name: "Benign Warty Skin Growth",
    category: "Benign",
    risk_level: "Low",
    risk_color: "#06b6d4",
    description: "A benign, non-cancerous epithelial growth commonly seen with aging.",
    symptoms: "Waxy, elevated, 'stuck-on' plaque with rough verrucous surface.",
    recommendation: "No treatment necessary unless irritated or inflamed.",
  },
};

export default function App() {
  const [activePage, setActivePage] = useState("Dashboard");
  const [token, setToken] = useState(() => localStorage.getItem("dermai_token") || "");
  const [user, setUser] = useState(null);

  // Auth form
  const [authMode, setAuthMode] = useState("login");
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [authLoading, setAuthLoading] = useState(false);

  // Cases and conditions
  const [cases, setCases] = useState([]);
  const [loadingCases, setLoadingCases] = useState(false);
  const [conditions, setConditions] = useState(FALLBACK_CONDITIONS);
  const [selectedCaseModal, setSelectedCaseModal] = useState(null);

  // New Case upload & prediction
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [isProcessing, setIsProcessing] = useState(false);
  const [currentResult, setCurrentResult] = useState(null);
  const [showCamera, setShowCamera] = useState(false);

  // Feedback notifications
  const [notice, setNotice] = useState(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [filterStatus, setFilterStatus] = useState("all");

  // Case comparison, timeline view, consult workstation & system telemetry
  const [compareIds, setCompareIds] = useState([]);
  const [showComparePanel, setShowComparePanel] = useState(false);
  const [historyViewMode, setHistoryViewMode] = useState("grid");
  const [consultCaseId, setConsultCaseId] = useState(null);
  const [systemAnalytics, setSystemAnalytics] = useState(null);
  const [loadingAnalytics, setLoadingAnalytics] = useState(false);

  // Health status
  const [backendHealthy, setBackendHealthy] = useState(true);

  // Load User profile & Conditions
  useEffect(() => {
    fetch(`${API_BASE_URL}/health`)
      .then((res) => res.json())
      .then(() => setBackendHealthy(true))
      .catch(() => setBackendHealthy(false));

    getConditions()
      .then(setConditions)
      .catch(() => setConditions(FALLBACK_CONDITIONS));
  }, []);

  useEffect(() => {
    if (!token) {
      setUser(null);
      setCases([]);
      return;
    }

    getMe(token)
      .then((userData) => {
        setUser(userData);
        loadUserCases();
        if (userData?.role === "admin") {
          loadSystemAnalytics();
        }
      })
      .catch(() => {
        localStorage.removeItem("dermai_token");
        setToken("");
        setUser(null);
      });
  }, [token]);

  useEffect(() => {
    if (activePage === "Admin & AI Metrics" && user && user.role !== "admin") {
      setActivePage("Dashboard");
    }
  }, [activePage, user]);

  function loadSystemAnalytics() {
    if (!token) return;
    setLoadingAnalytics(true);
    getSystemAnalytics(token)
      .then(setSystemAnalytics)
      .catch(() => {})
      .finally(() => setLoadingAnalytics(false));
  }

  function toggleCompareCase(caseId) {
    setCompareIds((prev) => {
      if (prev.includes(caseId)) {
        return prev.filter((id) => id !== caseId);
      }
      if (prev.length >= 3) {
        showNotice("info", "You can compare up to 3 cases side-by-side.");
        return prev;
      }
      return [...prev, caseId];
    });
  }

  function loadUserCases() {
    if (!token) return;
    setLoadingCases(true);
    getCases(token)
      .then((data) => setCases(data.cases || []))
      .catch((err) => showNotice("error", err.message))
      .finally(() => setLoadingCases(false));
  }

  function showNotice(type, text) {
    setNotice({ type, text });
    setTimeout(() => {
      setNotice((prev) => (prev?.text === text ? null : prev));
    }, 6000);
  }

  async function handleAuthSubmit(e) {
    e.preventDefault();
    setAuthLoading(true);

    try {
      if (authMode === "login") {
        const res = await login(email, password);
        localStorage.setItem("dermai_token", res.access_token);
        setToken(res.access_token);
        showNotice("success", "Logged in successfully.");
      } else {
        await register(email, password);
        showNotice("success", "Account created successfully! Now logging in...");
        const res = await login(email, password);
        localStorage.setItem("dermai_token", res.access_token);
        setToken(res.access_token);
      }
      setEmail("");
      setPassword("");
      setShowAuthModal(false);
      setActivePage("New Case");
    } catch (err) {
      showNotice("error", err.message);
    } finally {
      setAuthLoading(false);
    }
  }

  function handleLogout() {
    localStorage.removeItem("dermai_token");
    setToken("");
    setUser(null);
    setCases([]);
    setCurrentResult(null);
    clearImageSelection();
    showNotice("info", "Logged out successfully.");
  }

  function handleFileSelection(e) {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!["image/jpeg", "image/png"].includes(file.type)) {
      showNotice("error", "Please select a valid JPEG or PNG skin image.");
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      showNotice("error", "Image file exceeds the 10 MB limit.");
      return;
    }

    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    setCurrentResult(null);
  }

  function handleCameraCapturedFile(file) {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    setCurrentResult(null);
    showNotice("success", "Lesion photo captured successfully! Ready for analysis.");
  }

  function clearImageSelection() {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(null);
    setPreviewUrl("");
    setCurrentResult(null);
  }

  async function handleUploadAndPredict(forceInference = false) {
    if (!token) {
      showNotice("error", "Please log in before running analysis.");
      return;
    }
    if (!selectedFile) {
      showNotice("error", "Please choose a skin lesion image first.");
      return;
    }

    setIsProcessing(true);
    try {
      // 1. Upload
      const uploadRes = await uploadImage(selectedFile, token);
      const caseId = uploadRes.case_id;

      // 2. Predict with EfficientNetB0
      const predRes = await predictCase(caseId, token, forceInference);

      setCurrentResult({
        case_id: caseId,
        image_url: uploadRes.image_url,
        file_name: selectedFile.name,
        prediction: predRes,
      });

      showNotice(
        "success",
        `AI Analysis complete for Case #${caseId}: Detected ${predRes.predicted_class} (${predRes.confidence}%)`
      );
      loadUserCases();
    } catch (err) {
      if (err.canForce) {
        showNotice(
          "error",
          "Image quality is flagged as low (blur or exposure). You can still proceed by clicking 'Force Predict' below."
        );
        setCurrentResult({
          qualityWarning: err.quality,
          canForce: true,
        });
      } else {
        showNotice("error", err.message || "Failed to process image.");
      }
    } finally {
      setIsProcessing(false);
    }
  }

  async function handleCaseDetail(caseId) {
    try {
      const data = await getCase(caseId, token);
      setSelectedCaseModal(data);
    } catch (err) {
      showNotice("error", err.message || "Failed to load case details.");
    }
  }

  async function handlePredictExistingCase(caseId, force = false) {
    setIsProcessing(true);
    try {
      const pred = await predictCase(caseId, token, force);
      showNotice("success", `Case #${caseId} analyzed: ${pred.predicted_class} (${pred.confidence}%)`);
      loadUserCases();
      if (selectedCaseModal && selectedCaseModal.case.case_id === caseId) {
        handleCaseDetail(caseId);
      }
    } catch (err) {
      showNotice("error", err.message || "Prediction failed.");
    } finally {
      setIsProcessing(false);
    }
  }

  // Filter cases for the History tab
  const filteredCases = cases.filter((c) => {
    const matchesSearch =
      searchQuery === "" ||
      String(c.case_id).includes(searchQuery) ||
      (c.image?.original_filename || "").toLowerCase().includes(searchQuery.toLowerCase()) ||
      (c.latest_prediction?.predicted_class || "").toLowerCase().includes(searchQuery.toLowerCase());

    if (!matchesSearch) return false;

    if (filterStatus === "predicted") return c.status === "predicted";
    if (filterStatus === "uploaded") return c.status === "uploaded";
    if (filterStatus === "high_risk") {
      const p = c.latest_prediction?.predicted_class;
      return p === "MEL" || p === "BCC" || p === "SCC";
    }
    return true;
  });

  const totalCases = cases.length;
  const analyzedCases = cases.filter((c) => c.status === "predicted").length;
  const pendingCases = totalCases - analyzedCases;

  const navItems = [
    { id: "Dashboard", label: "User Dashboard", icon: "dashboard" },
    { id: "New Case", label: "Image Analysis", icon: "analysis" },
    { id: "Clinical Consult", label: "Clinical Consult", icon: "consult" },
    { id: "Case History", label: "History & Timeline", icon: "history" },
    { id: "Clinician View", label: "Clinician Review", icon: "clinician" },
    ...(user?.role === "admin"
      ? [{ id: "Admin & AI Metrics", label: "Admin & AI Metrics", icon: "metrics" }]
      : []),
    { id: "Condition Library", label: "Lesion Library", icon: "library" },
    { id: "System Architecture", label: "System Architecture", icon: "architecture" },
  ];

  function openConsultWorkstation(caseId) {
    setConsultCaseId(caseId);
    setSelectedCaseModal(null);
    setActivePage("Clinical Consult");
  }

  if (!user) {
    return (
      <>
        <LandingPageView
          onStartAnalysis={() => {
            setAuthMode("login");
            setShowAuthModal(true);
          }}
          onOpenAuth={(mode) => {
            setAuthMode(mode || "login");
            setShowAuthModal(true);
          }}
          backendHealthy={backendHealthy}
          conditions={conditions}
        />

        {notice && (
          <div className={`notice notice-floating ${notice.type}`} role="alert">
            <span className="notice-icon">
              {notice.type === "success" ? "✓" : notice.type === "error" ? "!" : "i"}
            </span>
            <div>
              <strong>{notice.type.toUpperCase()}</strong>
              <p>{notice.text}</p>
            </div>
          </div>
        )}

        {showAuthModal && (
          <div className="modal-overlay" onClick={() => setShowAuthModal(false)}>
            <div className="auth-modal-card" onClick={(e) => e.stopPropagation()}>
              <div className="auth-modal-header">
                <div>
                  <h3>Clinician Access Portal</h3>
                  <p>Sign in to access the image analysis workstation & case history</p>
                </div>
                <button
                  type="button"
                  className="modal-close-btn"
                  onClick={() => setShowAuthModal(false)}
                  aria-label="Close authentication modal"
                >
                  ✕
                </button>
              </div>

              <div className="auth-tabs">
                <button
                  type="button"
                  className={`auth-tab ${authMode === "login" ? "active" : ""}`}
                  onClick={() => setAuthMode("login")}
                >
                  Sign In
                </button>
                <button
                  type="button"
                  className={`auth-tab ${authMode === "register" ? "active" : ""}`}
                  onClick={() => setAuthMode("register")}
                >
                  Create Account
                </button>
              </div>

              <form onSubmit={handleAuthSubmit}>
                <div className="form-group">
                  <label>Email Address</label>
                  <input
                    className="form-input"
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="doctor@dermai.org or clinician@hospital.org"
                  />
                </div>

                <div className="form-group">
                  <label>Password (Minimum 12 characters)</label>
                  <input
                    className="form-input"
                    type="password"
                    required
                    minLength={12}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••••••••••"
                  />
                </div>

                <button
                  className="primary-button"
                  style={{ width: "100%", marginTop: "12px", height: "42px" }}
                  type="submit"
                  disabled={authLoading}
                >
                  {authLoading
                    ? "Authenticating..."
                    : authMode === "login"
                    ? "Sign In to Workspace"
                    : "Create Secure Account"}
                </button>
              </form>
            </div>
          </div>
        )}
      </>
    );
  }

  return (
    <div className="app-shell">
      {/* Sidebar Navigation */}
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">D</div>
          <div>
            <h2>DermAI</h2>
            <span>DERMATOLOGY AI CLINIC</span>
          </div>
        </div>

        <p className="nav-heading">WORKSPACE</p>
        <nav className="navigation">
          {navItems.map((item) => (
            <button
              key={item.id}
              className={`nav-item ${activePage === item.id ? "active" : ""}`}
              onClick={() => setActivePage(item.id)}
            >
              <span className="nav-icon">{renderNavIcon(item.icon)}</span>
              {item.label}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="system-badge">
            <span
              className="status-dot"
              style={{ background: backendHealthy ? "#10b981" : "#ef4444" }}
            />
            {backendHealthy ? "FastAPI Live" : "Offline"}
          </div>
          <span style={{ fontSize: "11px", color: "var(--text-light)" }}>v1.0 ML</span>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="main-content">
        {/* Responsive Mobile Navigation */}
        <nav className="mobile-nav" aria-label="Mobile Navigation">
          {navItems.map((item) => (
            <button
              key={item.id}
              className={`mobile-nav-pill ${activePage === item.id ? "active" : ""}`}
              onClick={() => setActivePage(item.id)}
            >
              <>{renderNavIcon(item.icon)} <span>{item.label}</span></>
            </button>
          ))}
        </nav>

        {/* Topbar */}
        <header className="topbar">
          <div>
            <p className="breadcrumb">DermAI Workspace / {activePage}</p>
            <h1>
              {activePage === "Dashboard" && "User Dashboard"}
              {activePage === "New Case" && "Medical Image Analysis"}
              {activePage === "Clinical Consult" && "Clinical Case & Tele-Derm Consult Workstation"}
              {activePage === "Case History" && "Prediction History, Timeline & Comparison"}
              {activePage === "Clinician View" && "Clinician Differential & Ambiguity Review"}
              {activePage === "Admin & AI Metrics" && "Administrator & AI Benchmark Dashboard"}
              {activePage === "Condition Library" && "Dermatological Lesion Reference"}
              {activePage === "System Architecture" && "Technical Architecture & Pipeline"}
            </h1>
          </div>

          <div className="topbar-right">
            {user ? (
              <div className="profile-card">
                <div className="profile-avatar">{user.email[0].toUpperCase()}</div>
                <div className="profile-info">
                  <strong>{user.email}</strong>
                  <span>User #{user.user_id} · {user.role}</span>
                </div>
                <button
                  className="secondary-button"
                  style={{ padding: "6px 12px", fontSize: "12px", marginLeft: "6px" }}
                  onClick={handleLogout}
                >
                  Sign Out
                </button>
              </div>
            ) : (
              <button
                className="primary-button"
                onClick={() => {
                  window.scrollTo({ top: 0, behavior: "smooth" });
                }}
              >
                Sign In to Platform
              </button>
            )}
          </div>
        </header>

        {/* Global Notifications */}
        {notice && (
          <div className={`notice ${notice.type}`} role="alert">
            <span className="notice-icon">
              {notice.type === "success" ? "✓" : notice.type === "error" ? "!" : "i"}
            </span>
            <div>
              <strong>{notice.type.toUpperCase()}</strong>
              <p>{notice.text}</p>
            </div>
          </div>
        )}

        {/* PAGE 1: DASHBOARD */}
        {activePage === "Dashboard" && user && (
          <>
            <section className="welcome-hero">
              <div>
                <span className="hero-tag">INTELLIGENT DERMATOLOGY ASSISTANT</span>
                <h2>Welcome back, {user.email.split("@")[0]}</h2>
                <p>
                  DermAI combines a fine-tuned EfficientNetB0 neural network with OpenCV image
                  quality diagnostics to assess 6 distinct skin lesion types.
                </p>
                <div style={{ display: "flex", gap: "12px" }}>
                  <button
                    className="primary-button"
                    onClick={() => setActivePage("New Case")}
                  >
                    + New Skin Lesion Assessment
                  </button>
                  <button
                    className="secondary-button"
                    style={{ background: "rgba(255,255,255,0.15)", color: "#fff", borderColor: "rgba(255,255,255,0.3)" }}
                    onClick={() => setActivePage("Condition Library")}
                  >
                    Explore Lesion Library
                  </button>
                </div>
              </div>

              <div className="hero-stats-badge">
                <div className="badge-item">
                  <strong>6</strong>
                  <span>Skin Classes</span>
                </div>
                <div className="badge-item">
                  <strong>224px</strong>
                  <span>Resolution</span>
                </div>
              </div>
            </section>

            {/* Statistics */}
            <section className="stats-grid">
              <div className="stat-card">
                <div className="stat-header">
                  <span>Total Cases</span>
                  <div className="stat-icon teal"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg></div>
                </div>
                <h3>{totalCases}</h3>
                <p>Recorded skin lesion cases</p>
              </div>

              <div className="stat-card">
                <div className="stat-header">
                  <span>AI Diagnosed</span>
                  <div className="stat-icon blue">⚡</div>
                </div>
                <h3>{analyzedCases}</h3>
                <p>Inference completed with model</p>
              </div>

              <div className="stat-card">
                <div className="stat-header">
                  <span>Pending Inference</span>
                  <div className="stat-icon purple">⏳</div>
                </div>
                <h3>{pendingCases}</h3>
                <p>Uploaded awaiting prediction</p>
              </div>

              <div className="stat-card">
                <div className="stat-header">
                  <span>Model Status</span>
                  <div className="stat-icon rose"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="4" y="4" width="16" height="16" rx="2"/><circle cx="9" cy="9" r="1"/><circle cx="15" cy="15" r="1"/></svg></div>
                </div>
                <h3>Online</h3>
                <p>EfficientNetB0 (labels 0-5)</p>
              </div>
            </section>

            {/* Quick Upload CTA or Recent Cases */}
            <section className="content-card">
              <div className="card-header">
                <div>
                  <h3>Recent Clinical Cases</h3>
                  <p>Your latest uploaded and evaluated skin images</p>
                </div>
                <button
                  className="outline-teal-button"
                  onClick={() => setActivePage("Case History")}
                >
                  View All Cases ({cases.length}) →
                </button>
              </div>

              {loadingCases ? (
                <p style={{ color: "var(--text-muted)" }}>Loading case telemetry...</p>
              ) : cases.length === 0 ? (
                <div style={{ textAlign: "center", padding: "40px 0" }}>
                  <p style={{ color: "var(--text-muted)", marginBottom: "16px" }}>
                    No cases recorded yet. Start by uploading your first dermatological photograph.
                  </p>
                  <button
                    className="primary-button"
                    onClick={() => setActivePage("New Case")}
                  >
                    Upload Skin Lesion
                  </button>
                </div>
              ) : (
                <div className="cases-grid">
                  {cases.slice(0, 3).map((item) => (
                    <CaseCard
                      key={item.case_id}
                      item={item}
                      onSelect={() => handleCaseDetail(item.case_id)}
                      onPredict={() => handlePredictExistingCase(item.case_id)}
                    />
                  ))}
                </div>
              )}
            </section>
          </>
        )}

        {/* PAGE 2: NEW CASE / AI ASSESSMENT */}
        {activePage === "New Case" && user && (
          <section className="content-card">
            <div className="card-header">
              <div>
                <h3>Upload &amp; Analyze Skin Lesion</h3>
                <p>
                  Supported formats: JPEG, PNG · Maximum file size: 10 MB. Pre-processing checks
                  resolution, exposure, and Laplacian blur.
                </p>
              </div>
              <span className="severity-pill low">AI PIPELINE READY</span>
            </div>

            {/* Live Camera & Upload Action Toolbar */}
            <div className="camera-options-bar">
              <button
                type="button"
                className="camera-launch-btn primary-cam-btn"
                onClick={() => setShowCamera(true)}
              >
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>
                Open Live Camera / Webcam
              </button>
              <button
                type="button"
                className="camera-launch-btn secondary-cam-btn"
                onClick={() => document.getElementById("mobileCameraInput")?.click()}
              >
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="5" y="2" width="14" height="20" rx="2" ry="2"/><line x1="12" y1="18" x2="12.01" y2="18"/></svg>
                Take Photo with Phone Camera App
              </button>
              <input
                id="mobileCameraInput"
                type="file"
                accept="image/*"
                capture="environment"
                onChange={handleFileSelection}
                style={{ display: "none" }}
              />
              {previewUrl && (
                <button
                  type="button"
                  className="camera-launch-btn clear-cam-btn"
                  onClick={clearImageSelection}
                >
                  Clear Image
                </button>
              )}
            </div>

            <div className="upload-grid">
              {/* Drop / Preview Zone */}
              <label className={`drop-zone ${previewUrl ? "has-image" : ""}`}>
                {previewUrl ? (
                  <img
                    className="preview-image"
                    src={previewUrl}
                    alt="Skin lesion preview"
                  />
                ) : (
                  <>
                    <div className="upload-icon-circle"><svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg></div>
                    <h4>Drag &amp; drop skin image here</h4>
                    <p>Or click to browse from your device</p>
                    <span className="drop-zone-meta">JPEG / PNG · Max 10MB</span>
                  </>
                )}
                <input
                  type="file"
                  accept="image/jpeg,image/png"
                  onChange={handleFileSelection}
                  hidden
                />
              </label>

              {/* Upload & Prediction Controls */}
              <div className="upload-actions-panel">
                <div>
                  <div className="file-specs">
                    <div className="file-specs-row">
                      <span>File Selected</span>
                      <strong>{selectedFile ? selectedFile.name : "None"}</strong>
                    </div>
                    <div className="file-specs-row">
                      <span>Size</span>
                      <strong>
                        {selectedFile
                          ? `${(selectedFile.size / 1024).toFixed(1)} KB`
                          : "0 KB"}
                      </strong>
                    </div>
                    <div className="file-specs-row">
                      <span>Inference Engine</span>
                      <strong>EfficientNetB0 (6 Classes)</strong>
                    </div>
                  </div>

                  <p style={{ fontSize: "13px", color: "var(--text-muted)", marginBottom: "20px" }}>
                    DermAI will assess technical image quality (sharpness, exposure) before running
                    neural inference across Actinic Keratosis, Basal Cell Carcinoma, Melanoma,
                    Nevus, Squamous Cell Carcinoma, and Seborrheic Keratosis.
                  </p>
                </div>

                <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
                  <button
                    className="primary-button"
                    disabled={!selectedFile || isProcessing}
                    onClick={() => handleUploadAndPredict(false)}
                  >
                    {isProcessing ? "Processing Model Inference..." : "⚡ Run AI Skin Diagnosis"}
                  </button>

                  {currentResult?.canForce && (
                    <button
                      className="outline-teal-button"
                      style={{ borderColor: "var(--risk-high)", color: "var(--risk-high)" }}
                      onClick={() => handleUploadAndPredict(true)}
                    >
                      ⚠️ Force Prediction (Override Quality Check)
                    </button>
                  )}

                  {selectedFile && (
                    <button
                      className="secondary-button"
                      disabled={isProcessing}
                      onClick={clearImageSelection}
                    >
                      Clear Selection
                    </button>
                  )}
                </div>
              </div>
            </div>

            {/* Display Prediction Result if Available */}
            {currentResult?.prediction && (
              <PredictionResultDisplay
                data={currentResult.prediction}
                fileName={currentResult.file_name}
                imageUrl={currentResult.image_url ? `${API_BASE_URL}${currentResult.image_url}` : null}
                caseId={currentResult.case_id}
                token={token}
              />
            )}
          </section>
        )}

        {/* PAGE 2B: CLINICAL CONSULT WORKSTATION (3-Column DermEngine-style Workspace) */}
        {activePage === "Clinical Consult" && user && (
          <ClinicalConsultWorkstation
            cases={cases}
            selectedCaseId={consultCaseId || cases[0]?.case_id || null}
            onSelectCaseId={setConsultCaseId}
            token={token}
            onRefreshCases={loadUserCases}
            onNotify={showNotice}
          />
        )}

        {/* PAGE 3: CASE HISTORY & CHRONOLOGICAL TIMELINE */}
        {activePage === "Case History" && user && (
          <section className="content-card">
            <div className="card-header">
              <div>
                <h3>Case History Archive &amp; Timeline</h3>
                <p>Browse, filter, compare side-by-side, or inspect chronological records</p>
              </div>
              <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
                <button
                  className={historyViewMode === "grid" ? "primary-button" : "secondary-button"}
                  style={{ padding: "7px 12px", fontSize: "12px" }}
                  onClick={() => setHistoryViewMode("grid")}
                >
                  ▦ Card Grid
                </button>
                <button
                  className={historyViewMode === "timeline" ? "primary-button" : "secondary-button"}
                  style={{ padding: "7px 12px", fontSize: "12px" }}
                  onClick={() => setHistoryViewMode("timeline")}
                >
                  Chronological Timeline
                </button>
                <button
                  className="outline-teal-button"
                  onClick={loadUserCases}
                  disabled={loadingCases}
                >
                  Refresh
                </button>
              </div>
            </div>

            {/* Filters */}
            <div className="filter-bar">
              <input
                className="search-input"
                type="text"
                placeholder="Search by ID, file name, or condition..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />

              <div className="filter-chips">
                {[
                  { id: "all", label: "All Cases" },
                  { id: "predicted", label: "Diagnosed" },
                  { id: "uploaded", label: "Pending" },
                  { id: "high_risk", label: "High / Critical Risk" },
                ].map((chip) => (
                  <button
                    key={chip.id}
                    className={`filter-chip ${filterStatus === chip.id ? "active" : ""}`}
                    onClick={() => setFilterStatus(chip.id)}
                  >
                    {chip.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Cases Grid + Side-by-Side Comparison */}
            {compareIds.length > 0 && (
              <div className="compare-toolbar">
                <span>
                  <strong>{compareIds.length}</strong> case{compareIds.length > 1 ? "s" : ""} selected for comparison ({compareIds.map((id) => `#${id}`).join(", ")})
                </span>
                <div style={{ display: "flex", gap: "8px" }}>
                  <button
                    className="primary-button"
                    style={{ padding: "6px 14px", fontSize: "12px" }}
                    disabled={compareIds.length < 2}
                    onClick={() => setShowComparePanel((prev) => !prev)}
                  >
                    {showComparePanel ? "Hide Comparison" : "⚖️ Compare Side-by-Side"}
                  </button>
                  <button
                    className="secondary-button"
                    style={{ padding: "6px 12px", fontSize: "12px" }}
                    onClick={() => {
                      setCompareIds([]);
                      setShowComparePanel(false);
                    }}
                  >
                    Clear
                  </button>
                </div>
              </div>
            )}

            {showComparePanel && compareIds.length >= 2 && (
              <div className="compare-panel">
                <h4 style={{ marginBottom: "14px", fontSize: "16px" }}>
                  Side-by-Side Case Comparison
                </h4>
                <div className="compare-grid">
                  {compareIds
                    .map((id) => cases.find((c) => c.case_id === id))
                    .filter(Boolean)
                    .map((c) => {
                      const p = c.latest_prediction;
                      const rel = p?.prediction_reliability;
                      return (
                        <div key={c.case_id} className="compare-col">
                          <div className="compare-img-box">
                            {c.image?.storage_path ? (
                              <img
                                src={`${API_BASE_URL}/${c.image.storage_path}`}
                                alt={`Case ${c.case_id}`}
                              />
                            ) : (
                              <span>No image</span>
                            )}
                          </div>
                          <h5>Case #{c.case_id}</h5>
                          <p className="compare-meta">{c.image?.original_filename || "uploaded image"}</p>
                          <div className="file-specs" style={{ marginBottom: 0 }}>
                            <div className="file-specs-row">
                              <span>Prediction</span>
                              <strong>{p ? `${p.predicted_class} (${p.confidence_percent}%)` : "Pending"}</strong>
                            </div>
                            <div className="file-specs-row">
                              <span>Confidence Tier</span>
                              <strong>{rel?.confidence_tier || "N/A"}</strong>
                            </div>
                            <div className="file-specs-row">
                              <span>Top-1/Top-2 Margin</span>
                              <strong>{rel ? `${rel.top1_top2_margin_pct}%` : "N/A"}</strong>
                            </div>
                            <div className="file-specs-row">
                              <span>Severity Grading</span>
                              <strong>Not Supported by Dataset</strong>
                            </div>
                          </div>
                        </div>
                      );
                    })}
                </div>
              </div>
            )}

            {loadingCases ? (
              <p style={{ color: "var(--text-muted)", padding: "20px 0" }}>
                Loading case records...
              </p>
            ) : filteredCases.length === 0 ? (
              <div style={{ textAlign: "center", padding: "40px 0" }}>
                <p style={{ color: "var(--text-muted)" }}>
                  No cases matched your filter criteria.
                </p>
              </div>
            ) : historyViewMode === "timeline" ? (
              <div className="table-scroll">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Event / Case</th>
                      <th>Source Image</th>
                      <th>Condition</th>
                      <th>Confidence Range (0–100%)</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredCases.map((item) => {
                      const p = item.latest_prediction;
                      const conf = p ? (p.confidence_percent || Number((p.confidence * 100).toFixed(1))) : 0;
                      const dInfo = p?.disease_info;
                      return (
                        <tr key={item.case_id}>
                          <td style={{ whiteSpace: "nowrap", fontFamily: "var(--font-mono)", fontSize: "12px" }}>
                            {item.created_at?.split(" ")[0] || "—"}
                          </td>
                          <td>
                            <strong>{p ? "AI Skin Analysis" : "Image Upload"}</strong>
                            <div style={{ fontSize: "11px", color: "var(--text-muted)" }}>Case #{item.case_id}</div>
                          </td>
                          <td style={{ fontSize: "12px", maxWidth: "180px", overflow: "hidden", textOverflow: "ellipsis" }}>
                            {item.image?.original_filename || item.image?.storage_path?.split("/").pop() || "—"}
                          </td>
                          <td>
                            {p ? (
                              <span>
                                <strong>{dInfo?.name || p.predicted_class}</strong> ({p.predicted_class})
                              </span>
                            ) : (
                              <span style={{ color: "var(--text-muted)" }}>Pending Inference</span>
                            )}
                          </td>
                          <td style={{ minWidth: "190px" }}>
                            {p ? (
                              <div>
                                <div style={{ display: "flex", justifyContent: "space-between", fontSize: "11.5px", marginBottom: "4px" }}>
                                  <span>{p.prediction_reliability?.confidence_tier || "Score"}</span>
                                  <strong>{conf}%</strong>
                                </div>
                                <div className="range-gauge-track">
                                  <div className="range-gauge-marker" style={{ left: `${Math.min(98, Math.max(2, conf))}%` }} />
                                </div>
                              </div>
                            ) : (
                              <span style={{ fontSize: "12px", color: "var(--text-muted)" }}>—</span>
                            )}
                          </td>
                          <td>
                            <div style={{ display: "flex", gap: "6px" }}>
                              <button className="secondary-button" style={{ padding: "5px 10px", fontSize: "12px" }} onClick={() => handleCaseDetail(item.case_id)}>
                                Details
                              </button>
                              <button className="outline-teal-button" style={{ padding: "5px 10px", fontSize: "12px" }} onClick={() => openConsultWorkstation(item.case_id)}>
                                Consult
                              </button>
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="cases-grid">
                {filteredCases.map((item) => (
                  <CaseCard
                    key={item.case_id}
                    item={item}
                    onSelect={() => handleCaseDetail(item.case_id)}
                    onPredict={() => handlePredictExistingCase(item.case_id)}
                    onOpenConsult={() => openConsultWorkstation(item.case_id)}
                    isSelectedForCompare={compareIds.includes(item.case_id)}
                    onToggleCompare={() => toggleCompareCase(item.case_id)}
                  />
                ))}
              </div>
            )}
          </section>
        )}

        {/* PAGE 3B: CLINICIAN DIFFERENTIAL & AMBIGUITY REVIEW */}
        {activePage === "Clinician View" && user && (
          <section className="content-card">
            <div className="card-header">
              <div>
                <h3>Clinician Differential &amp; Confidence Review</h3>
                <p>Review predicted classes, Top-3 differential margins, ambiguity flags, and Grad-CAM visual attributions (severity grading unsupported by dataset)</p>
              </div>
              <span className="severity-pill moderate">CLINICAL REVIEW</span>
            </div>

            {(() => {
              const predicted = cases
                .filter((c) => c.latest_prediction)
                .sort((a, b) => {
                  const ambA = a.latest_prediction?.prediction_reliability?.is_ambiguous ? 1 : 0;
                  const ambB = b.latest_prediction?.prediction_reliability?.is_ambiguous ? 1 : 0;
                  if (ambB !== ambA) return ambB - ambA;
                  return (a.latest_prediction?.confidence_percent || 0) - (b.latest_prediction?.confidence_percent || 0);
                });
              const ambiguousCount = predicted.filter((c) => c.latest_prediction?.prediction_reliability?.is_ambiguous).length;
              return (
                <>
                  <div className="stats-grid" style={{ marginBottom: "22px" }}>
                    <div className="stat-card">
                      <span>Ambiguous / Low-Margin</span>
                      <h3>{ambiguousCount}</h3>
                      <p>Cases needing closer differential review</p>
                    </div>
                    <div className="stat-card">
                      <span>Analyzed Queue</span>
                      <h3>{predicted.length}</h3>
                      <p>Cases with Top-3 probabilities</p>
                    </div>
                    <div className="stat-card">
                      <span>Severity Classification</span>
                      <h3>Unsupported</h3>
                      <p>PAD-UFES-20 lacks severity/stage labels</p>
                    </div>
                  </div>

                  {predicted.length === 0 ? (
                    <p style={{ color: "var(--text-muted)" }}>No analyzed cases available for review yet.</p>
                  ) : (
                    <div className="table-scroll">
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th>Case</th>
                            <th>Primary Prediction</th>
                            <th>Top-3 Differential</th>
                            <th>Confidence Tier &amp; Margin</th>
                            <th>Severity Status</th>
                            <th>Actions</th>
                          </tr>
                        </thead>
                        <tbody>
                          {predicted.map((c) => {
                            const p = c.latest_prediction;
                            const rel = p.prediction_reliability;
                            return (
                              <tr key={c.case_id}>
                                <td><strong>#{c.case_id}</strong></td>
                                <td>{p.predicted_class} ({p.confidence_percent}%)</td>
                                <td style={{ fontSize: "12px" }}>
                                  {(p.top_predictions || []).map((t) => `${t.class_name} ${t.percentage}%`).join(" · ")}
                                </td>
                                <td>
                                  <span className={`quality-badge ${rel?.is_ambiguous ? "poor" : "good"}`}>
                                    {rel?.confidence_tier || "N/A"}
                                  </span>
                                  <div style={{ fontSize: "11px", color: "var(--text-muted)", marginTop: "3px" }}>
                                    Margin: {rel ? `${rel.top1_top2_margin_pct}%` : "N/A"} {rel?.is_ambiguous ? "(Ambiguous)" : ""}
                                  </div>
                                </td>
                                <td style={{ fontSize: "11.5px", color: "var(--text-muted)" }}>
                                  Not supported by dataset
                                </td>
                                <td>
                                  <button
                                    className="outline-teal-button"
                                    style={{ padding: "5px 10px", fontSize: "12px" }}
                                    onClick={() => handleCaseDetail(c.case_id)}
                                  >
                                    Inspect &amp; Grad-CAM
                                  </button>
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  )}
                </>
              );
            })()}
          </section>
        )}

        {/* PAGE 4: LESION REFERENCE LIBRARY */}
        {activePage === "Condition Library" && (
          <section className="content-card">
            <div className="card-header">
              <div>
                <h3>Dermatological Lesion Reference Guide</h3>
                <p>
                  Educational reference on the 6 clinical categories recognized by the DermAI
                  EfficientNet model.
                </p>
              </div>
              <span className="severity-pill low">CLINICAL REFERENCE</span>
            </div>

            <div className="condition-grid">
              {Object.values(conditions).map((cond) => (
                <div key={cond.code} className="condition-card">
                  <div className="condition-header">
                    <div>
                      <span
                        className={`severity-pill ${cond.risk_level.toLowerCase()}`}
                        style={{ marginBottom: "6px", display: "inline-block" }}
                      >
                        {cond.risk_level} Risk · {cond.category}
                      </span>
                      <h4>{cond.name} ({cond.code})</h4>
                      <span style={{ fontSize: "12px", color: "var(--text-muted)" }}>
                        {cond.common_name}
                      </span>
                    </div>
                  </div>

                  <p>{cond.description}</p>

                  <div className="condition-meta">
                    <strong style={{ display: "block", marginBottom: "3px" }}>
                      Typical Clinical Presentation:
                    </strong>
                    <span style={{ color: "var(--text-main)" }}>{cond.symptoms}</span>

                    <strong style={{ display: "block", marginTop: "8px", marginBottom: "3px" }}>
                      Medical Guidance:
                    </strong>
                    <span style={{ color: "var(--teal-dark)" }}>{cond.recommendation}</span>
                  </div>
                </div>
              ))}
            </div>

            {/* ABCDE Rule Card */}
            <div className="clinical-advice" style={{ marginTop: "30px" }}>
              <strong>The ABCDE Guidelines for Melanoma Detection</strong>
              <p style={{ marginTop: "6px" }}>
                • <strong>A - Asymmetry:</strong> One half of the lesion does not match the other.<br />
                • <strong>B - Border:</strong> Edges are irregular, ragged, notched, or blurred.<br />
                • <strong>C - Color:</strong> Color is uneven with shades of black, brown, tan, red, or blue.<br />
                • <strong>D - Diameter:</strong> The spot is larger than 6 millimeters (pencil eraser size).<br />
                • <strong>E - Evolving:</strong> Any change in size, shape, color, elevation, or symptoms (bleeding, itching).
              </p>
            </div>
          </section>
        )}

        {/* PAGE: ADMIN & AI BENCHMARK DASHBOARD (ADMIN-ONLY) */}
        {activePage === "Admin & AI Metrics" && (
          user?.role === "admin" ? (
            <section className="content-card">
              <div className="card-header">
                <div>
                  <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                    <h3>Administrator &amp; AI Benchmark Dashboard</h3>
                    <span style={{ fontSize: "11px", background: "#eef2ff", color: "#4f46e5", padding: "2px 8px", borderRadius: "4px", fontWeight: 600 }}>
                      ADMIN ONLY
                    </span>
                  </div>
                  <p>System telemetry, model comparison benchmarks, and milestone verification audit</p>
                </div>
                <button
                  className="secondary-button"
                  style={{ fontSize: "12px", padding: "6px 12px" }}
                  onClick={loadSystemAnalytics}
                  disabled={loadingAnalytics}
                >
                  {loadingAnalytics ? "Refreshing..." : "Refresh Telemetry"}
                </button>
              </div>

            <div className="stats-grid" style={{ gridTemplateColumns: "repeat(4, 1fr)", marginBottom: "24px" }}>
              <div className="stat-card">
                <span>Registered Users</span>
                <h3>{systemAnalytics?.database_telemetry?.total_users ?? 49}</h3>
                <p>Active accounts in SQLite</p>
              </div>
              <div className="stat-card">
                <span>Total Stored Cases</span>
                <h3>{systemAnalytics?.database_telemetry?.total_cases ?? 28}</h3>
                <p>
                  {systemAnalytics?.database_telemetry?.cases_by_status?.predicted ?? 16} predicted · {systemAnalytics?.database_telemetry?.cases_by_status?.uploaded ?? 12} pending
                </p>
              </div>
              <div className="stat-card">
                <span>Total Inference Runs</span>
                <h3>{systemAnalytics?.database_telemetry?.total_predictions ?? 16}</h3>
                <p>Logged in prediction_history</p>
              </div>
              <div className="stat-card">
                <span>Calibration Temp (T)</span>
                <h3>{systemAnalytics?.calibration_and_test?.calibration?.fitted_temperature ?? "1.021"}</h3>
                <p>
                  Test ECE: {systemAnalytics?.calibration_and_test?.calibration?.test_ece_before ?? "0.0611"} →{" "}
                  {systemAnalytics?.calibration_and_test?.calibration?.test_ece_after ?? "0.0553"}
                </p>
              </div>
            </div>

            <div style={{ marginBottom: "24px" }}>
              <h4 style={{ marginBottom: "12px", fontSize: "15px", color: "var(--text-main)" }}>
                Advanced AI Model Comparison (Held-Out Patient-Separated Test Set, n={systemAnalytics?.advanced_models?.splits?.test ?? 461})
              </h4>
              <div className="table-scroll">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>MODEL ARCHITECTURE</th>
                      <th>ACCURACY</th>
                      <th>BALANCED ACC</th>
                      <th>MACRO F1</th>
                      <th>ECE</th>
                      <th>LATENCY (MS/IMG)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {systemAnalytics?.advanced_models?.models ? (
                      systemAnalytics.advanced_models.models.map((m) => (
                        <tr key={m.model_name}>
                          <td><strong>{m.model_name}</strong></td>
                          <td>{(m.accuracy * 100).toFixed(2)}%</td>
                          <td>{(m.balanced_accuracy * 100).toFixed(2)}%</td>
                          <td>{m.macro_f1.toFixed(4)}</td>
                          <td>{m.ece.toFixed(4)}</td>
                          <td>{m.inference_ms_per_image}</td>
                        </tr>
                      ))
                    ) : (
                      <>
                        <tr>
                          <td><strong>Baseline CNN (EfficientNetB0)</strong></td>
                          <td>52.28%</td>
                          <td>52.76%</td>
                          <td>0.4664</td>
                          <td>0.0246</td>
                          <td>39.97</td>
                        </tr>
                        <tr>
                          <td><strong>Advanced CNN (EfficientNetV2B0 + HPO)</strong></td>
                          <td>57.70%</td>
                          <td>52.80%</td>
                          <td>0.5029</td>
                          <td>0.0843</td>
                          <td>29.4</td>
                        </tr>
                        <tr>
                          <td><strong>Transformer (Pure ViT-Patch32)</strong></td>
                          <td>1.52%</td>
                          <td>16.67%</td>
                          <td>0.0050</td>
                          <td>0.2908</td>
                          <td>1.35</td>
                        </tr>
                        <tr>
                          <td><strong>Hybrid CNN-Transformer (V2+MHSA)</strong></td>
                          <td>58.79%</td>
                          <td>54.70%</td>
                          <td>0.5331</td>
                          <td>0.0857</td>
                          <td>31.1</td>
                        </tr>
                        <tr>
                          <td><strong>Weighted Ensemble (0.4/0.1/0.5/0.0)</strong></td>
                          <td>59.00%</td>
                          <td>55.00%</td>
                          <td>0.5327</td>
                          <td>0.0325</td>
                          <td>68.84</td>
                        </tr>
                      </>
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="file-specs">
              <h4 style={{ marginBottom: "14px", fontSize: "15px" }}>Milestone Review &amp; Known Blockers</h4>
              <div className="file-specs-row">
                <span>Dataset &amp; Patient Splits (PAD-UFES-20)</span>
                <strong>Verified (2,298 images, 0 patient leakage)</strong>
              </div>
              <div className="file-specs-row">
                <span>Explainability (Grad-CAM) &amp; Top-3 Output</span>
                <strong>Live at /cases/&#123;id&#125;/gradcam &amp; inference.py</strong>
              </div>
              <div className="file-specs-row">
                <span>Severity / Risk Classification Feasibility</span>
                <strong>Not feasible (PAD-UFES-20 lacks severity/stage/urgency labels)</strong>
              </div>
              <div className="file-specs-row">
                <span>Lesion Segmentation / Bounding Boxes</span>
                <strong>Blocked (PAD-UFES-20 lacks bbox/mask annotations)</strong>
              </div>
              <div className="file-specs-row">
                <span>Clinical Reliability Status</span>
                <strong>Educational prototype only - not clinically validated</strong>
              </div>
            </div>
          </section>
        ) : (
          <section className="content-card">
            <div className="empty-state" style={{ padding: "40px 20px", textAlign: "center" }}>
              <div style={{ display: "inline-block", background: "#fef3c7", color: "#b45309", padding: "4px 12px", borderRadius: "999px", fontSize: "12px", fontWeight: 600, marginBottom: "12px" }}>
                Restricted Access
              </div>
              <h3>Admin Authorization Required</h3>
              <p style={{ maxWidth: "460px", margin: "8px auto 20px", color: "var(--text-muted)" }}>
                The Administrator &amp; AI Benchmark Dashboard is strictly restricted to administrative personnel. Please log in using your admin user ID and password.
              </p>
              <button className="primary-button" onClick={() => setActivePage("Dashboard")}>
                Return to Dashboard
              </button>
            </div>
          </section>
        ))}

        {/* PAGE: SYSTEM ARCHITECTURE & ML PIPELINE */}
        {activePage === "System Architecture" && (
          <section className="content-card">
            <div className="card-header">
              <div>
                <h3>System Architecture &amp; ML Pipeline</h3>
                <p>Technical implementation specifications for DermAI</p>
              </div>
              <span className="severity-pill low" style={{ background: "rgba(16, 185, 129, 0.15)", color: "#10b981", border: "1px solid rgba(16, 185, 129, 0.3)" }}>
                SYSTEM SPECS
              </span>
            </div>

            <div className="stats-grid" style={{ gridTemplateColumns: "repeat(4, 1fr)", marginBottom: "20px" }}>
              <div className="stat-card">
                <span style={{ fontSize: "12px", color: "var(--text-muted)" }}>Model Architecture</span>
                <h3 style={{ fontSize: "20px", marginTop: "8px" }}>EfficientNetB0</h3>
                <p>Pretrained ImageNet backbone fine tuned on dermoscopy datasets</p>
              </div>
              <div className="stat-card">
                <span style={{ fontSize: "12px", color: "var(--text-muted)" }}>Input Preprocessing</span>
                <h3 style={{ fontSize: "20px", marginTop: "8px" }}>224 × 224 RGB</h3>
                <p>EXIF auto orientation, bilinear scaling, normalized tensor</p>
              </div>
              <div className="stat-card">
                <span style={{ fontSize: "12px", color: "var(--text-muted)" }}>Quality Assessment</span>
                <h3 style={{ fontSize: "20px", marginTop: "8px" }}>OpenCV Laplacian</h3>
                <p>Variance blur detector, luminance checks, extreme pixel ratios</p>
              </div>
              <div className="stat-card">
                <span style={{ fontSize: "12px", color: "var(--text-muted)" }}>Authentication</span>
                <h3 style={{ fontSize: "20px", marginTop: "8px" }}>JWT + Argon2</h3>
                <p>RFC 7519 HMAC-SHA256, Argon2id state-of-the-art password hashing</p>
              </div>
            </div>

            <div className="file-specs" style={{ marginTop: "20px" }}>
              <h4 style={{ marginBottom: "14px", fontSize: "15px" }}>Database Relational Schema (SQLite):</h4>
              <div className="file-specs-row">
                <span>users</span>
                <strong>user_id, email, password_hash, role, created_at</strong>
              </div>
              <div className="file-specs-row">
                <span>cases</span>
                <strong>case_id, user_id (FK), status, created_at</strong>
              </div>
              <div className="file-specs-row">
                <span>uploaded_images</span>
                <strong>image_id, case_id (FK), storage_path, file_type, original_filename, file_size</strong>
              </div>
              <div className="file-specs-row">
                <span>model_versions</span>
                <strong>model_id, version_name, model_path, created_at</strong>
              </div>
              <div className="file-specs-row">
                <span>prediction_history</span>
                <strong>prediction_id, case_id (FK), model_id (FK), predicted_class, confidence, probabilities_json</strong>
              </div>
            </div>
          </section>
        )}

        {/* CASE DETAIL TABBED MODAL (Image 3 + Prediction History Record Viewer) */}
        {selectedCaseModal && (
          <TabbedCaseModal
            caseData={selectedCaseModal}
            token={token}
            isProcessing={isProcessing}
            onClose={() => setSelectedCaseModal(null)}
            onPredict={() => handlePredictExistingCase(selectedCaseModal.case.case_id)}
            onOpenConsult={() => openConsultWorkstation(selectedCaseModal.case.case_id)}
            onReloadCase={() => handleCaseDetail(selectedCaseModal.case.case_id)}
            onNotify={showNotice}
          />
        )}

        <footer>
          <p>
            <strong>DermAI Clinical Prototype</strong> · Final-Year AI &amp; Data Science Capstone Project
          </p>
          <p style={{ marginTop: "4px", color: "var(--text-light)" }}>
            Educational research evaluation prototype only. Not a medical diagnostic device.
          </p>
        </footer>

        {/* Live Camera / Webcam Viewfinder Modal */}
        {showCamera && (
          <CameraModal
            onCapture={handleCameraCapturedFile}
            onClose={() => setShowCamera(false)}
          />
        )}
      </main>
    </div>
  );
}


// Live Web/Mobile Camera Viewfinder & Snapshot Component
function CameraModal({ onCapture, onClose }) {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);
  const [facingMode, setFacingMode] = useState("environment");
  const [capturedBlob, setCapturedBlob] = useState(null);
  const [capturedPreview, setCapturedPreview] = useState("");
  const [cameraError, setCameraError] = useState("");
  const [hasMultipleCameras, setHasMultipleCameras] = useState(false);

  useEffect(() => {
    let active = true;

    async function startCamera() {
      setCameraError("");
      try {
        if (streamRef.current) {
          streamRef.current.getTracks().forEach((t) => t.stop());
        }

        const constraints = {
          video: {
            facingMode: { ideal: facingMode },
            width: { ideal: 1280 },
            height: { ideal: 720 },
          },
          audio: false,
        };

        const stream = await navigator.mediaDevices.getUserMedia(constraints);
        if (!active) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }
        streamRef.current = stream;
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
        }

        const devices = await navigator.mediaDevices.enumerateDevices();
        const videoDevices = devices.filter((d) => d.kind === "videoinput");
        setHasMultipleCameras(videoDevices.length > 1);
      } catch (err) {
        setCameraError(
          err.name === "NotAllowedError" || err.name === "PermissionDeniedError"
            ? "Camera permission was denied. Please allow camera permissions in your browser or use the Phone Camera App button."
            : `Could not access camera: ${err.message || "Device unavailable"}`
        );
      }
    }

    if (!capturedPreview) {
      startCamera();
    }

    return () => {
      active = false;
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
      }
    };
  }, [facingMode, capturedPreview]);

  function handleSnap() {
    if (!videoRef.current || !canvasRef.current) return;
    const video = videoRef.current;
    const canvas = canvasRef.current;
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    canvas.toBlob(
      (blob) => {
        if (!blob) return;
        setCapturedBlob(blob);
        const url = URL.createObjectURL(blob);
        setCapturedPreview(url);
        if (streamRef.current) {
          streamRef.current.getTracks().forEach((t) => t.stop());
        }
      },
      "image/png",
      0.95
    );
  }

  function handleRetake() {
    if (capturedPreview) URL.revokeObjectURL(capturedPreview);
    setCapturedBlob(null);
    setCapturedPreview("");
  }

  function handleAccept() {
    if (!capturedBlob) return;
    const file = new File(
      [capturedBlob],
      `camera_lesion_${Date.now()}.png`,
      { type: "image/png" }
    );
    onCapture(file);
    handleClose();
  }

  function handleClose() {
    if (capturedPreview) URL.revokeObjectURL(capturedPreview);
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
    }
    onClose();
  }

  function toggleFacing() {
    setFacingMode((prev) => (prev === "environment" ? "user" : "environment"));
  }

  return (
    <div className="camera-modal-backdrop" onClick={handleClose}>
      <div className="camera-modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="camera-modal-header">
          <div>
            <h3>Live Lesion Camera Capture</h3>
            <p>Center the skin lesion inside the alignment guide in good lighting</p>
          </div>
          <button className="camera-close-btn" onClick={handleClose} title="Close camera">✕</button>
        </div>

        {cameraError ? (
          <div className="camera-error-box">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#ef4444" strokeWidth="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
            <p>{cameraError}</p>
            <div style={{ display: "flex", gap: "10px", marginTop: "12px", justifyContent: "center" }}>
              <button
                className="primary-button"
                onClick={() => {
                  handleClose();
                  document.getElementById("mobileCameraInput")?.click();
                }}
              >
                Use Native Phone Camera App
              </button>
              <button className="secondary-button" onClick={handleClose}>
                Cancel
              </button>
            </div>
          </div>
        ) : capturedPreview ? (
          <div className="camera-preview-container">
            <img src={capturedPreview} alt="Captured skin lesion" className="camera-captured-image" />
            <div className="camera-actions-row">
              <button className="secondary-button" onClick={handleRetake}>
                Retake Photo
              </button>
              <button className="primary-button" onClick={handleAccept}>
                Use Photo for Analysis
              </button>
            </div>
          </div>
        ) : (
          <div className="camera-viewfinder-container">
            <video ref={videoRef} className="camera-video-stream" autoPlay playsInline muted />
            <div className="camera-reticle">
              <span className="reticle-guide">Align Lesion Here</span>
            </div>

            <div className="camera-controls-bar">
              {hasMultipleCameras ? (
                <button
                  type="button"
                  className="camera-flip-btn"
                  onClick={toggleFacing}
                  title="Switch Front / Rear Camera"
                >
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M20 16v4a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-4"/><polyline points="1 10 5 6 9 10"/><line x1="5" y1="6" x2="5" y2="18"/><polyline points="23 14 19 18 15 14"/><line x1="19" y1="18" x2="19" y2="6"/></svg>
                  Flip
                </button>
              ) : (
                <div style={{ width: "50px" }}></div>
              )}
              <button
                type="button"
                className="camera-shutter-btn"
                onClick={handleSnap}
                title="Capture Photo"
              >
                <div className="shutter-inner"></div>
              </button>
              <div style={{ width: "50px" }}></div>
            </div>
          </div>
        )}
        <canvas ref={canvasRef} style={{ display: "none" }} />
      </div>
    </div>
  );
}

// Case Card Component

function CaseCard({ item, onSelect, onPredict, onOpenConsult, isSelectedForCompare = false, onToggleCompare }) {
  const latestPred = item.latest_prediction;
  const disease = latestPred?.disease_info;
  const imageUrl = item.image?.storage_path
    ? `${API_BASE_URL}/${item.image.storage_path}`
    : null;

  const riskClass = disease?.risk_level ? disease.risk_level.toLowerCase() : "low";

  return (
    <div className="case-card">
      <div className="case-thumb-wrap">
        {imageUrl ? (
          <img className="case-thumb" src={imageUrl} alt={`Case #${item.case_id}`} />
        ) : (
          <div className="case-thumb-placeholder">No Image</div>
        )}
        <span className={`case-status-tag ${item.status === "predicted" ? "good" : "acceptable"}`}>
          {item.status.toUpperCase()}
        </span>
      </div>

      <div className="case-card-body">
        <div className="case-card-title">
          <strong>Case #{item.case_id}</strong>
          <span>{item.created_at?.split(" ")[0]}</span>
        </div>

        {latestPred ? (
          <div className="case-pred-summary has-pred">
            <span
              className={`severity-pill ${riskClass}`}
              style={{ fontSize: "10px", padding: "2px 8px", marginRight: "6px" }}
            >
              {disease?.risk_level || "Class"}
            </span>
            <strong>{disease?.name || latestPred.predicted_class}</strong>
            <span style={{ float: "right", fontFamily: "var(--font-mono)", fontWeight: "700" }}>
              {latestPred.confidence_percent || (latestPred.confidence * 100).toFixed(1)}%
            </span>
          </div>
        ) : (
          <div className="case-pred-summary" style={{ background: "#f8fafc" }}>
            <span style={{ color: "var(--text-muted)" }}>Awaiting AI assessment</span>
          </div>
        )}

        <div className="case-card-actions">
          <button className="secondary-button" style={{ flex: 1 }} onClick={onSelect}>
            View Case
          </button>
          {onOpenConsult && (
            <button
              className="outline-teal-button"
              style={{ padding: "8px 10px", fontSize: "12px" }}
              onClick={onOpenConsult}
              title="Open in 3-Column Clinical Consult Workstation"
            >
              Consult
            </button>
          )}
          {onToggleCompare && (
            <button
              className={isSelectedForCompare ? "primary-button" : "outline-teal-button"}
              style={{ padding: "8px 10px", fontSize: "12px" }}
              onClick={onToggleCompare}
              title="Select for side-by-side comparison"
            >
              {isSelectedForCompare ? "✓" : "⚖️"}
            </button>
          )}
          {item.status === "uploaded" && (
            <button
              className="outline-teal-button"
              style={{ flex: 1 }}
              onClick={onPredict}
            >
              ⚡ Predict
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

// Detailed Prediction Result Component (Image 2 AI Visualizations + Thursday Task 1)
function PredictionResultDisplay({ data, fileName, imageUrl = null, caseId, token, hideQuality = false }) {
  const predictedClass = data.predicted_class;
  const disease = data.disease_info || FALLBACK_CONDITIONS[predictedClass];
  const confidence = data.confidence_percent || (data.confidence * 100).toFixed(1);
  const probabilities = data.class_probabilities || {};
  const topPredictions = data.top_predictions || [];
  const reliability = data.prediction_reliability;
  const modelVersion = data.model_version || data.version_name || "DermAI-EfficientNetB0-v1";
  const predictedAt = data.predicted_at ? new Date(data.predicted_at).toLocaleString() : "Recorded";
  const riskClass = disease?.risk_level ? disease.risk_level.toLowerCase() : "low";

  const [gradcam, setGradcam] = useState(null);
  const [gradcamLoading, setGradcamLoading] = useState(false);
  const [gradcamErr, setGradcamErr] = useState("");
  const [exportingFmt, setExportingFmt] = useState("");
  const [exportNotice, setExportNotice] = useState("");

  useEffect(() => {
    let active = true;
    setGradcam(null);
    setGradcamErr("");
    if (caseId && token) {
      setGradcamLoading(true);
      getCaseGradcam(caseId, token)
        .then((res) => { if (active) setGradcam(res); })
        .catch((err) => { if (active) setGradcamErr(err.message || "Failed to generate Grad-CAM overlay."); })
        .finally(() => { if (active) setGradcamLoading(false); });
    }
    return () => { active = false; };
  }, [caseId, predictedClass, token]);

  async function handleLoadGradcam() {
    if (!caseId || !token) return;
    setGradcamLoading(true);
    setGradcamErr("");
    try {
      const res = await getCaseGradcam(caseId, token);
      setGradcam(res);
    } catch (err) {
      setGradcamErr(err.message || "Failed to generate Grad-CAM overlay.");
    } finally {
      setGradcamLoading(false);
    }
  }

  async function handleExport(fmt) {
    if (!caseId || !token) return;
    setExportingFmt(fmt);
    setExportNotice("");
    try {
      if (fmt === "pdf") {
        await downloadCasePdf(caseId, token);
        setExportNotice("PDF report downloaded successfully.");
      } else if (fmt === "csv") {
        await downloadCaseCsv(caseId, token);
        setExportNotice("CSV data exported successfully.");
      } else if (fmt === "json") {
        await downloadCaseJson(caseId, token);
        setExportNotice("JSON record exported successfully.");
      }
    } catch (err) {
      setExportNotice(`Export failed: ${err.message || "Could not generate file"}`);
    } finally {
      setExportingFmt("");
    }
  }

  return (
    <div className={`prediction-hero-card ${riskClass}`}>
      <div className="pred-header">
        <div>
          <div className="pred-tag-group">
            <span className={`severity-pill ${riskClass}`}>
              {disease?.risk_level || "Unknown"} Risk Level
            </span>
            <span style={{ fontSize: "12px", color: "var(--text-muted)" }}>
              {disease?.category} {data.model_version ? `· ${data.model_version}` : ""}
            </span>
          </div>
          <h3 className="pred-title">{disease?.name} ({predictedClass})</h3>
          <p className="pred-subtitle">{disease?.common_name}</p>
        </div>

        <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", alignItems: "center" }}>
          {caseId && token && (
            <button
              className="outline-teal-button"
              onClick={handleLoadGradcam}
              disabled={gradcamLoading}
            >
              {gradcamLoading ? "Generating Grad-CAM..." : gradcam ? "Refresh Grad-CAM" : "Show Grad-CAM Explainability"}
            </button>
          )}
          {caseId && token && (
            <button
              className="export-btn export-btn-pdf"
              onClick={() => handleExport("pdf")}
              disabled={exportingFmt === "pdf"}
              title="Download official clinical PDF report"
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>
              {exportingFmt === "pdf" ? "Generating PDF..." : "Download PDF Report"}
            </button>
          )}
          {caseId && token && (
            <button
              className="export-btn export-btn-csv"
              onClick={() => handleExport("csv")}
              disabled={exportingFmt === "csv"}
              title="Export structured CSV tabular data"
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
              {exportingFmt === "csv" ? "Exporting CSV..." : "Export CSV"}
            </button>
          )}
          {caseId && token && (
            <button
              className="export-btn export-btn-json"
              onClick={() => handleExport("json")}
              disabled={exportingFmt === "json"}
              title="Export raw JSON structured data"
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>
              {exportingFmt === "json" ? "Exporting JSON..." : "Export JSON"}
            </button>
          )}
          <button
            className="secondary-button"
            onClick={() => window.print()}
            title="Print or export diagnostic summary"
          >
            Print View
          </button>
        </div>
      </div>
      {exportNotice && (
        <p style={{
          fontSize: "12px",
          fontWeight: "500",
          color: exportNotice.includes("failed") ? "#ef4444" : "#0f766e",
          background: exportNotice.includes("failed") ? "#fef2f2" : "#f0fdfa",
          padding: "6px 12px",
          borderRadius: "4px",
          marginTop: "8px",
          border: `1px solid ${exportNotice.includes("failed") ? "#fca5a5" : "#99f6e4"}`
        }}>
          {exportNotice}
        </p>
      )}

      {/* Confidence gauge */}
      <div className="confidence-meter">
        <div className="confidence-circle">{confidence}%</div>
        <div className="confidence-info">
          <strong>Statistical Confidence: {confidence}%</strong>
          <p>
            The EfficientNetB0 neural network assigns highest probability mass to{" "}
            <strong>{disease?.name}</strong>.
          </p>
        </div>
      </div>

      {/* Top-3 Differential Chips + Prediction Reliability & Severity Limitation */}
      {(topPredictions.length > 0 || reliability) && (
        <div className="risk-top3-grid">
          {topPredictions.length > 0 && (
            <div className="risk-box">
              <h5>Top-3 Differential Predictions</h5>
              <div className="top3-chips">
                {topPredictions.map((item) => (
                  <div key={item.rank} className={`top3-chip ${item.rank === 1 ? "primary" : ""}`}>
                    <span>#{item.rank} {item.class_name}</span>
                    <strong>{item.percentage}%</strong>
                  </div>
                ))}
              </div>
            </div>
          )}

          {reliability && (
            <div className="risk-box">
              <h5>Confidence Reliability &amp; Dataset Scope</h5>
              <div className="risk-metrics-row">
                <div>
                  <span>Confidence Tier</span>
                  <strong>{reliability.confidence_tier}</strong>
                </div>
                <div>
                  <span>Top-1 vs Top-2 Margin</span>
                  <strong>{reliability.top1_top2_margin_pct}%</strong>
                </div>
                <div>
                  <span>Severity / Stage Grading</span>
                  <strong>Not Supported</strong>
                </div>
              </div>
              {reliability.ambiguity_notice && (
                <p style={{ marginTop: "8px", fontSize: "11.5px", color: "#b45309", fontWeight: "600" }}>
                  ⚠️ {reliability.ambiguity_notice}
                </p>
              )}
              <p style={{ marginTop: "6px", fontSize: "11px", color: "var(--text-muted)" }}>
                {reliability.limitation_statement}
              </p>
            </div>
          )}
        </div>
      )}

      {/* Live Grad-CAM Saliency Panel */}
      {/* Image 2 Style: Side-by-Side AI Analysis Visualizations (Grad-CAM 3-up + Vertical Confidence Bar Chart) */}
      <div className="ai-viz-grid">
        <div className="ai-viz-card">
          <div className="gradcam-header">
            <h5>XAI Explainability (Grad-CAM Saliency)</h5>
            <span className="quality-badge good">EXPLORATORY SALIENCY</span>
          </div>
          {gradcamLoading ? (
            <p style={{ fontSize: "12.5px", color: "var(--text-muted)", padding: "24px 0" }}>
              Computing Grad-CAM visual attribution...
            </p>
          ) : gradcam ? (
            <div className="gradcam-images-grid three-up">
              <div className="gradcam-img-card">
                <img
                  src={gradcam.original_base64 ? `data:image/png;base64,${gradcam.original_base64}` : imageUrl}
                  alt="Preprocessed 224x224"
                />
                <span>Preprocessed (224×224)</span>
              </div>
              <div className="gradcam-img-card">
                <img src={`data:image/png;base64,${gradcam.heatmap_base64}`} alt="Grad-CAM Heatmap" />
                <span>Grad-CAM Heatmap</span>
              </div>
              <div className="gradcam-img-card">
                <img src={`data:image/png;base64,${gradcam.overlay_base64}`} alt="Important Regions Overlay" />
                <span>Important Regions Overlay</span>
              </div>
            </div>
          ) : gradcamErr ? (
            <p style={{ fontSize: "12px", color: "var(--risk-critical)" }}>{gradcamErr}</p>
          ) : (
            <p style={{ fontSize: "12px", color: "var(--text-muted)" }}>
              {imageUrl ? <img src={imageUrl} alt="Uploaded lesion" style={{ maxHeight: "140px", borderRadius: "8px" }} /> : "Grad-CAM available per case."}
            </p>
          )}
          <p className="gradcam-disclaimer">
            {gradcam?.target_layer || "efficientnetb0/top_activation (7×7×1280)"} · Model: <strong>{modelVersion}</strong> · {predictedAt}
          </p>
        </div>

        {/* Vertical Classification Confidence Column Chart */}
        {probabilities && Object.keys(probabilities).length > 0 && (
          <div className="ai-viz-card">
            <div className="gradcam-header">
              <h5>Classification Confidence (All 6 Classes)</h5>
              <span style={{ fontSize: "11px", color: "var(--text-muted)" }}>Softmax %</span>
            </div>
            <div className="vertical-chart">
              {Object.entries(probabilities).map(([code, prob]) => {
                const isTop = code === predictedClass;
                const info = FALLBACK_CONDITIONS[code];
                return (
                  <div key={code} className="vbar-col" title={`${info?.name || code}: ${prob}%`}>
                    <span className="vbar-val">{prob}%</span>
                    <div className="vbar-track">
                      <div
                        className="vbar-fill"
                        style={{
                          height: `${Math.min(100, Math.max(3, prob))}%`,
                          background: isTop ? "#f43f5e" : "#94a3b8",
                        }}
                      />
                    </div>
                    <span className={`vbar-lbl ${isTop ? "top" : ""}`}>{code}</span>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </div>

      {/* Probability Distribution Bar Chart for All 6 Classes */}
      {probabilities && Object.keys(probabilities).length > 0 && (
        <div className="probabilities-section">
          <h5>Class Probability Distribution (Differential AI Diagnosis)</h5>
          {Object.entries(probabilities)
            .sort((a, b) => b[1] - a[1])
            .map(([code, prob]) => {
              const info = FALLBACK_CONDITIONS[code];
              const isTop = code === predictedClass;
              return (
                <div key={code} className="prob-row">
                  <span
                    className="prob-label"
                    style={{ fontWeight: isTop ? "800" : "500", color: isTop ? "var(--teal-dark)" : "inherit" }}
                  >
                    {info?.name || code} ({code})
                  </span>
                  <div className="prob-bar-track">
                    <div
                      className="prob-bar-fill"
                      style={{
                        width: `${Math.min(100, Math.max(2, prob))}%`,
                        background: isTop ? info?.risk_color || "var(--teal-primary)" : "#94a3b8",
                      }}
                    />
                  </div>
                  <span className="prob-percent">{prob}%</span>
                </div>
              );
            })}
        </div>
      )}

      {/* Quality diagnostics if present */}
      {!hideQuality && data.image_quality && (
        <div className="quality-card">
          <h5>
            <span>Image Quality Pre-Screening</span>
            <span className={`quality-badge ${data.image_quality.status.includes("good") ? "good" : data.image_quality.status.includes("poor") ? "poor" : "acceptable"}`}>
              {data.image_quality.status.replace("_", " ").toUpperCase()}
            </span>
          </h5>
          <div className="quality-grid">
            <div className="quality-metric">
              <span>Laplacian Blur Score</span>
              <strong>{data.image_quality.blur_score}</strong>
            </div>
            <div className="quality-metric">
              <span>Mean Luminance</span>
              <strong>{data.image_quality.brightness}</strong>
            </div>
            <div className="quality-metric">
              <span>Resolution</span>
              <strong>{data.image_quality.width} × {data.image_quality.height}</strong>
            </div>
          </div>
        </div>
      )}

      {/* Clinical guidance & recommendations */}
      {disease && (
        <div className="clinical-advice">
          <strong>Recommended Clinical Action:</strong>
          <p>{disease.recommendation}</p>
        </div>
      )}

      {/* Disclaimer */}
      <div style={{ marginTop: "16px", fontSize: "11.5px", color: "var(--text-light)", fontStyle: "italic" }}>
        ⚠️ {data.disclaimer || "Experimental educational prediction only; not a medical diagnosis."}
      </div>
    </div>
  );
}

// Image 3 Style: Tabbed Case Detail Modal (Analysis | Timeline & History Records | Follow-Up & Consult)
function TabbedCaseModal({ caseData, token, isProcessing, onClose, onPredict, onOpenConsult, onReloadCase, onNotify }) {
  const [activeTab, setActiveTab] = useState("Analysis");
  const [zoomed, setZoomed] = useState(false);
  const [selectedPredIdx, setSelectedPredIdx] = useState(0);
  const [gradcamMeta, setGradcamMeta] = useState(null);

  const [rec, setRec] = useState("Physical Exam");
  const [followUp, setFollowUp] = useState("3 months");
  const [notes, setNotes] = useState("");
  const [savingConsult, setSavingConsult] = useState(false);

  const preds = caseData.predictions || [];
  const activePred = preds[selectedPredIdx] || caseData.latest_prediction;
  const imageUrl = caseData.images?.[0]?.storage_path ? `${API_BASE_URL}/${caseData.images[0].storage_path}` : null;
  const disease = activePred ? (activePred.disease_info || FALLBACK_CONDITIONS[activePred.predicted_class]) : null;
  const riskClass = disease?.risk_level ? disease.risk_level.toLowerCase() : "low";

  useEffect(() => {
    setSelectedPredIdx(0);
    setGradcamMeta(null);
    if (caseData.case?.case_id && token && activePred) {
      getCaseGradcam(caseData.case.case_id, token)
        .then(setGradcamMeta)
        .catch(() => {});
    }
  }, [caseData.case?.case_id, token, Boolean(activePred)]);

  async function handleQuickConsult(e) {
    e.preventDefault();
    setSavingConsult(true);
    try {
      await saveCaseConsult(
        caseData.case.case_id,
        {
          clinical_impression: activePred ? `${activePred.predicted_class} (${activePred.confidence_percent}%)` : "",
          recommendation: rec,
          follow_up_interval: followUp,
          notes,
        },
        token
      );
      onNotify("success", `Consultation saved for Case #${caseData.case.case_id}.`);
      setNotes("");
      onReloadCase();
    } catch (err) {
      onNotify("error", err.message);
    } finally {
      setSavingConsult(false);
    }
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-card dermrx-modal" onClick={(e) => e.stopPropagation()}>
        <button className="modal-close" onClick={onClose}>✕</button>

        <div className="dermrx-grid">
          {/* Left Pane: Original Image + Primary Condition + Date + Limitation */}
          <div className="dermrx-left">
            <div className="dermrx-img-wrap" onClick={() => setZoomed((z) => !z)} title="Click to toggle zoom">
              {imageUrl ? (
                <img
                  src={imageUrl}
                  alt={`Case #${caseData.case.case_id}`}
                  style={{ transform: zoomed ? "scale(1.6)" : "scale(1)", transition: "transform 0.25s ease" }}
                />
              ) : (
                <span style={{ color: "#94a3b8" }}>No image</span>
              )}
              <span className="zoom-pill">{zoomed ? "1.6x Zoom" : "Zoom"}</span>
            </div>

            {activePred ? (
              <div style={{ marginTop: "14px" }}>
                <span className={`severity-pill ${riskClass}`} style={{ fontSize: "10px", padding: "3px 9px" }}>
                  {disease?.category || "Condition"} · Severity Unsupported
                </span>
                <h3 style={{ fontSize: "20px", marginTop: "8px" }}>
                  {disease?.name || activePred.predicted_class} ({activePred.predicted_class})
                </h3>
                <p style={{ fontSize: "12.5px", color: "var(--text-muted)", marginTop: "4px" }}>
                  Model: {activePred.version_name || "DermAI-EfficientNetB0-v1"}
                </p>
                <p style={{ fontSize: "12px", color: "var(--text-light)", marginTop: "8px" }}>
                  Analyzed on: {activePred.predicted_at}
                </p>
              </div>
            ) : (
              <div style={{ marginTop: "14px" }}>
                <h3>Case #{caseData.case.case_id}</h3>
                <p style={{ fontSize: "12px", color: "var(--text-muted)", marginBottom: "10px" }}>Awaiting AI inference</p>
                <button className="primary-button" style={{ width: "100%" }} disabled={isProcessing} onClick={onPredict}>
                  {isProcessing ? "Running Model..." : "⚡ Run AI Diagnosis"}
                </button>
              </div>
            )}

            <button className="outline-teal-button" style={{ width: "100%", marginTop: "14px" }} onClick={onOpenConsult}>
              Open Clinical Workstation
            </button>
          </div>

          {/* Right Pane: Tabs (Analysis | Timeline & Tracking | Follow-Up & Consult) */}
          <div className="dermrx-right">
            <div className="modal-tabs">
              {["Analysis", "Timeline & Tracking", "Follow-Up & Consult"].map((t) => (
                <button
                  key={t}
                  className={`modal-tab ${activeTab === t ? "active" : ""}`}
                  onClick={() => setActiveTab(t)}
                >
                  {t}
                </button>
              ))}
            </div>

            {activeTab === "Analysis" && (
              <div>
                {activePred ? (
                  <>
                    <h4 style={{ marginBottom: "10px" }}>Classification Confidence</h4>
                    <div className="probabilities-section" style={{ margin: "0 0 14px 0", padding: "14px" }}>
                      {Object.entries(activePred.class_probabilities || {})
                        .sort((a, b) => b[1] - a[1])
                        .map(([code, prob]) => {
                          const isTop = code === activePred.predicted_class;
                          return (
                            <div key={code} className="prob-row">
                              <span className="prob-label" style={{ fontWeight: isTop ? "800" : "500" }}>
                                {FALLBACK_CONDITIONS[code]?.name || code}
                              </span>
                              <div className="prob-bar-track">
                                <div
                                  className="prob-bar-fill"
                                  style={{ width: `${Math.min(100, Math.max(2, prob))}%`, background: isTop ? "#ef4444" : "#94a3b8" }}
                                />
                              </div>
                              <span className="prob-percent">{prob}%</span>
                            </div>
                          );
                        })}
                    </div>

                    {/* Grad-CAM Peak Saliency Box (explicitly non-segmentation) */}
                    {gradcamMeta?.activation_region && (
                      <div className="risk-box" style={{ marginBottom: "12px" }}>
                        <h5>Grad-CAM Peak Saliency Region (Exploratory Attribution)</h5>
                        <div className="activation-grid">
                          <div className="activation-cell"><span>Peak X</span><strong>{gradcamMeta.activation_region.peak_x_pct}%</strong></div>
                          <div className="activation-cell"><span>Peak Y</span><strong>{gradcamMeta.activation_region.peak_y_pct}%</strong></div>
                          <div className="activation-cell"><span>Hotspot W</span><strong>{gradcamMeta.activation_region.hotspot_width_pct}%</strong></div>
                          <div className="activation-cell"><span>Hotspot H</span><strong>{gradcamMeta.activation_region.hotspot_height_pct}%</strong></div>
                        </div>
                        <p style={{ fontSize: "11px", color: "var(--text-muted)", marginTop: "6px" }}>
                          {gradcamMeta.activation_region.note}
                        </p>
                      </div>
                    )}

                    {activePred.prediction_reliability && (
                      <p style={{ fontSize: "11.5px", color: "var(--text-muted)" }}>
                        ⚠️ {activePred.prediction_reliability.limitation_statement}
                      </p>
                    )}
                  </>
                ) : (
                  <p style={{ color: "var(--text-muted)" }}>Run AI inference to view class probabilities and Grad-CAM peak saliency.</p>
                )}
              </div>
            )}

            {activeTab === "Timeline & Tracking" && (
              <div>
                <h4 style={{ marginBottom: "8px" }}>Separate Prediction Records ({preds.length})</h4>
                {preds.length === 0 ? (
                  <p style={{ fontSize: "12.5px", color: "var(--text-muted)" }}>No prediction runs recorded yet.</p>
                ) : (
                  <div style={{ display: "flex", flexDirection: "column", gap: "8px", marginBottom: "16px" }}>
                    {preds.map((pr, idx) => (
                      <div
                        key={pr.prediction_id}
                        className={`history-record-row ${selectedPredIdx === idx ? "active" : ""}`}
                      >
                        <div>
                          <strong>#{pr.prediction_id} · {pr.predicted_class} ({pr.confidence_percent}%)</strong>
                          <div style={{ fontSize: "11px", color: "var(--text-muted)" }}>
                            {pr.predicted_at} · {pr.version_name}
                          </div>
                        </div>
                        <button
                          className="secondary-button"
                          style={{ padding: "4px 10px", fontSize: "11.5px" }}
                          onClick={() => {
                            setSelectedPredIdx(idx);
                            setActiveTab("Analysis");
                          }}
                        >
                          Review Record
                        </button>
                      </div>
                    ))}
                  </div>
                )}

                <h4 style={{ marginBottom: "8px" }}>Chronological Action Timeline</h4>
                <div className="timeline-list">
                  {(caseData.timeline || []).map((ev, i) => (
                    <div key={i} className="timeline-item">
                      <span className="timeline-date">{String(ev.timestamp || "").slice(0, 19).replace("T", " ")}</span>
                      <strong>{ev.action}</strong>
                      <span>{ev.details}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {activeTab === "Follow-Up & Consult" && (
              <form onSubmit={handleQuickConsult}>
                <h4 style={{ marginBottom: "10px" }}>Record Clinical Follow-Up</h4>
                <div className="consult-rec-grid">
                  {["Re-take", "Physical Exam", "No Concern Today", "Biopsy/Excision", "Other"].map((opt) => (
                    <button
                      type="button"
                      key={opt}
                      className={`filter-chip ${rec === opt ? "active" : ""}`}
                      onClick={() => setRec(opt)}
                    >
                      {opt}
                    </button>
                  ))}
                </div>
                <div className="form-group" style={{ marginTop: "12px" }}>
                  <label>Follow-Up Interval</label>
                  <select className="form-input" value={followUp} onChange={(e) => setFollowUp(e.target.value)}>
                    <option value="Urgent (1-2 weeks)">Urgent (1-2 weeks)</option>
                    <option value="1 month">1 month</option>
                    <option value="3 months">3 months</option>
                    <option value="6 months">6 months</option>
                    <option value="Annual check">Annual check</option>
                  </select>
                </div>
                <div className="form-group">
                  <label>Clinical Notes</label>
                  <textarea
                    className="form-input"
                    rows={3}
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="Document dermoscopic or clinical observations..."
                  />
                </div>
                <button className="primary-button" type="submit" disabled={savingConsult}>
                  {savingConsult ? "Saving..." : "Save Consult Note"}
                </button>
              </form>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

// Image 1 Style: 3-Column Clinical Consult Workstation (Intake | Timeline + Zoom Viewer | Tele-Derm Consult)
function ClinicalConsultWorkstation({ cases, selectedCaseId, onSelectCaseId, token, onRefreshCases, onNotify }) {
  const [detail, setDetail] = useState(null);
  const [gradcam, setGradcam] = useState(null);
  const [viewerMode, setViewerMode] = useState("original");
  const [zoomPct, setZoomPct] = useState(100);

  // Intake questionnaire state
  const [reason, setReason] = useState("");
  const [skinType, setSkinType] = useState("Type II");
  const [region, setRegion] = useState("Face / Neck");
  const [medHist, setMedHist] = useState("");
  const [sunExp, setSunExp] = useState("Moderate UV exposure");
  const [symptoms, setSymptoms] = useState({ itch: false, grew: false, hurt: false, changed: false, bleed: false, elevation: false });
  const [savingIntake, setSavingIntake] = useState(false);

  // Consult form state
  const [impression, setImpression] = useState("");
  const [recommendation, setRecommendation] = useState("Physical Exam");
  const [followUp, setFollowUp] = useState("3 months");
  const [consultNotes, setConsultNotes] = useState("");
  const [savingConsult, setSavingConsult] = useState(false);

  const currentIndex = Math.max(0, cases.findIndex((c) => c.case_id === selectedCaseId));
  const activeId = cases[currentIndex]?.case_id || selectedCaseId;

  useEffect(() => {
    if (!activeId || !token) return;
    setGradcam(null);
    setViewerMode("original");
    setZoomPct(100);
    getCase(activeId, token)
      .then((d) => {
        setDetail(d);
        if (d.intake) {
          setReason(d.intake.reason_for_visit || "");
          setSkinType(d.intake.skin_type || "Type II");
          setRegion(d.intake.anatomical_region || "Face / Neck");
          setMedHist(d.intake.medical_history || "");
          setSunExp(d.intake.sun_exposure || "Moderate UV exposure");
          setSymptoms({ itch: false, grew: false, hurt: false, changed: false, bleed: false, elevation: false, ...(d.intake.symptoms || {}) });
        } else {
          setReason("");
          setMedHist("");
          setSymptoms({ itch: false, grew: false, hurt: false, changed: false, bleed: false, elevation: false });
        }
        setImpression(d.latest_prediction ? `${d.latest_prediction.predicted_class} (${d.latest_prediction.confidence_percent}%)` : "");
      })
      .catch((err) => onNotify("error", err.message));

    getCaseGradcam(activeId, token).then(setGradcam).catch(() => {});
  }, [activeId, token]);

  if (!cases.length) {
    return (
      <section className="content-card">
        <h3>Clinical Consult Workstation</h3>
        <p style={{ color: "var(--text-muted)", marginTop: "8px" }}>Upload a skin image first to open the 3-column clinical consult workspace.</p>
      </section>
    );
  }

  const origUrl = detail?.images?.[0]?.storage_path ? `${API_BASE_URL}/${detail.images[0].storage_path}` : null;
  const activeImgSrc =
    viewerMode === "heatmap" && gradcam?.heatmap_base64
      ? `data:image/png;base64,${gradcam.heatmap_base64}`
      : viewerMode === "overlay" && gradcam?.overlay_base64
      ? `data:image/png;base64,${gradcam.overlay_base64}`
      : origUrl;

  async function handleSaveIntake() {
    if (!activeId) return;
    setSavingIntake(true);
    try {
      await saveCaseIntake(
        activeId,
        { reason_for_visit: reason, skin_type: skinType, anatomical_region: region, symptoms, medical_history: medHist, sun_exposure: sunExp },
        token
      );
      onNotify("success", `Patient intake saved for Case #${activeId}`);
      getCase(activeId, token).then(setDetail);
    } catch (err) {
      onNotify("error", err.message);
    } finally {
      setSavingIntake(false);
    }
  }

  async function handleSaveAndNext(e) {
    e.preventDefault();
    if (!activeId) return;
    setSavingConsult(true);
    try {
      await saveCaseConsult(
        activeId,
        { clinical_impression: impression, recommendation, follow_up_interval: followUp, notes: consultNotes },
        token
      );
      onNotify("success", `Consult saved for Case #${activeId}`);
      setConsultNotes("");
      onRefreshCases();
      if (currentIndex + 1 < cases.length) {
        onSelectCaseId(cases[currentIndex + 1].case_id);
      } else {
        getCase(activeId, token).then(setDetail);
      }
    } catch (err) {
      onNotify("error", err.message);
    } finally {
      setSavingConsult(false);
    }
  }

  return (
    <div className="consult-shell">
      {/* Top Patient / Case Header */}
      <div className="consult-topbar">
        <div className="consult-patient-meta">
          <strong>Case #{activeId}</strong>
          <span>Skin Type: {skinType}</span>
          <span>Region: {region}</span>
          <span>Prediction: {detail?.latest_prediction ? `${detail.latest_prediction.predicted_class} (${detail.latest_prediction.confidence_percent}%)` : "Pending"}</span>
        </div>
        <div className="consult-pager">
          <button
            className="secondary-button"
            style={{ padding: "5px 10px", fontSize: "12px" }}
            disabled={currentIndex <= 0}
            onClick={() => onSelectCaseId(cases[currentIndex - 1].case_id)}
          >
            ← Prev
          </button>
          <span>Case {currentIndex + 1} / {cases.length}</span>
          <button
            className="secondary-button"
            style={{ padding: "5px 10px", fontSize: "12px" }}
            disabled={currentIndex >= cases.length - 1}
            onClick={() => onSelectCaseId(cases[currentIndex + 1].case_id)}
          >
            Next →
          </button>
        </div>
      </div>

      {/* 3-Column DermEngine-style Grid */}
      <div className="consult-3col">
        {/* Left: Collapsible Patient Intake Questionnaire */}
        <div className="consult-col">
          <h4>Patient Intake &amp; Lesion History</h4>
          <details open className="intake-accordion">
            <summary>Reason for Visit &amp; Site</summary>
            <div className="intake-body">
              <label>Anatomical Region</label>
              <select className="form-input" value={region} onChange={(e) => setRegion(e.target.value)}>
                {["Face / Neck", "Scalp", "Chest", "Back", "Arm / Forearm", "Hand", "Thigh / Leg", "Other"].map((r) => (
                  <option key={r} value={r}>{r}</option>
                ))}
              </select>
              <label style={{ marginTop: "8px", display: "block" }}>Fitzpatrick Skin Type</label>
              <select className="form-input" value={skinType} onChange={(e) => setSkinType(e.target.value)}>
                {["Type I", "Type II", "Type III", "Type IV", "Type V", "Type VI"].map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
              <label style={{ marginTop: "8px", display: "block" }}>Reason for Visit</label>
              <textarea className="form-input" rows={2} value={reason} onChange={(e) => setReason(e.target.value)} placeholder="e.g., Changing pigmented spot..." />
            </div>
          </details>

          <details open className="intake-accordion">
            <summary>PAD-UFES Lesion Symptoms</summary>
            <div className="intake-symptoms">
              {Object.keys(symptoms).map((k) => (
                <label key={k} className="symptom-check">
                  <input
                    type="checkbox"
                    checked={Boolean(symptoms[k])}
                    onChange={(e) => setSymptoms((prev) => ({ ...prev, [k]: e.target.checked }))}
                  />
                  <span>{k}</span>
                </label>
              ))}
            </div>
          </details>

          <details className="intake-accordion">
            <summary>Past Medical &amp; UV History</summary>
            <div className="intake-body">
              <label>Medical / Skin Cancer History</label>
              <input className="form-input" value={medHist} onChange={(e) => setMedHist(e.target.value)} placeholder="Personal or family history..." />
              <label style={{ marginTop: "8px", display: "block" }}>Sun / Tanning Exposure</label>
              <input className="form-input" value={sunExp} onChange={(e) => setSunExp(e.target.value)} />
            </div>
          </details>

          <button className="outline-teal-button" style={{ width: "100%", marginTop: "10px" }} onClick={handleSaveIntake} disabled={savingIntake}>
            {savingIntake ? "Saving..." : "Save Intake Questionnaire"}
          </button>
        </div>

        {/* Center: Timeline + Zoomable Image Viewer + Thumbnail Strip */}
        <div className="consult-col">
          <div className="consult-timeline-box">
            <h5>Case Action Timeline</h5>
            {(detail?.timeline || []).slice(0, 4).map((ev, i) => (
              <div key={i} className="consult-tl-row">
                <span>{String(ev.timestamp || "").slice(0, 16).replace("T", " ")}</span>
                <strong>{ev.action}</strong>
                <span>{ev.details}</span>
              </div>
            ))}
          </div>

          <div className="consult-viewer-stage">
            {activeImgSrc ? (
              <img
                src={activeImgSrc}
                alt="Case Viewer"
                style={{ transform: `scale(${zoomPct / 100})`, transition: "transform 0.15s ease" }}
              />
            ) : (
              <span style={{ color: "#94a3b8" }}>Loading image...</span>
            )}
          </div>

          <div className="consult-zoom-bar">
            <span>Zoom: {zoomPct}%</span>
            <input type="range" min={50} max={250} value={zoomPct} onChange={(e) => setZoomPct(Number(e.target.value))} />
            <button className="secondary-button" style={{ padding: "3px 8px", fontSize: "11px" }} onClick={() => setZoomPct(100)}>Reset</button>
          </div>

          <div className="consult-thumb-strip">
            <button className={`thumb-btn ${viewerMode === "original" ? "active" : ""}`} onClick={() => setViewerMode("original")}>
              {origUrl && <img src={origUrl} alt="Orig" />}
              <span>Original</span>
            </button>
            <button className={`thumb-btn ${viewerMode === "heatmap" ? "active" : ""}`} disabled={!gradcam} onClick={() => setViewerMode("heatmap")}>
              {gradcam?.heatmap_base64 && <img src={`data:image/png;base64,${gradcam.heatmap_base64}`} alt="CAM" />}
              <span>Grad-CAM</span>
            </button>
            <button className={`thumb-btn ${viewerMode === "overlay" ? "active" : ""}`} disabled={!gradcam} onClick={() => setViewerMode("overlay")}>
              {gradcam?.overlay_base64 && <img src={`data:image/png;base64,${gradcam.overlay_base64}`} alt="Overlay" />}
              <span>Overlay</span>
            </button>
          </div>
        </div>

        {/* Right: Tele-Derm Consult & Recommendation Panel */}
        <form className="consult-col" onSubmit={handleSaveAndNext}>
          <h4>Add Tele-Derm Consult</h4>
          <div className="form-group">
            <label>Clinical Impression (Optional)</label>
            <input className="form-input" value={impression} onChange={(e) => setImpression(e.target.value)} placeholder="e.g., Suspicious pigmented lesion" />
          </div>

          <label style={{ fontSize: "12px", fontWeight: "700", display: "block", marginBottom: "6px" }}>Recommendation *</label>
          <div className="consult-rec-grid">
            {["Re-take", "Physical Exam", "No Concern Today", "Biopsy/Excision", "Other"].map((opt) => (
              <button
                type="button"
                key={opt}
                className={`filter-chip ${recommendation === opt ? "active" : ""}`}
                onClick={() => setRecommendation(opt)}
              >
                {opt}
              </button>
            ))}
          </div>

          <div className="form-group" style={{ marginTop: "12px" }}>
            <label>Follow Up</label>
            <select className="form-input" value={followUp} onChange={(e) => setFollowUp(e.target.value)}>
              <option value="Urgent (1-2 weeks)">Urgent (1-2 weeks)</option>
              <option value="1 month">1 month</option>
              <option value="3 months">3 months</option>
              <option value="6 months">6 months</option>
              <option value="Annual check">Annual check</option>
            </select>
          </div>

          <div className="form-group">
            <label>Notes *</label>
            <textarea
              className="form-input"
              rows={4}
              required
              value={consultNotes}
              onChange={(e) => setConsultNotes(e.target.value)}
              placeholder="Document clinical notes and follow-up plan..."
            />
          </div>

          <button className="primary-button" type="submit" style={{ width: "100%" }} disabled={savingConsult}>
            {savingConsult ? "Saving..." : currentIndex + 1 < cases.length ? "Save & Next Case →" : "Save Consult Note"}
          </button>
        </form>
      </div>
    </div>
  );
}
