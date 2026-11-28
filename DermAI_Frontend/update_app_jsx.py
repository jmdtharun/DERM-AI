import re
from pathlib import Path

path = Path(r"c:\Users\Win10\Desktop\INFOSYS\DermAI_Frontend\src\App.jsx")
content = path.read_text(encoding="utf-8")

# 1. Update imports
old_import = """import {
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
} from "./api";"""

new_import = """import {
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
}"""

content = content.replace(old_import, new_import)

# 2. Update navItems
old_nav = """  const navItems = [
    { id: "Dashboard", label: "User Dashboard", icon: "⌂" },
    { id: "New Case", label: "Image Analysis", icon: "🩺" },
    { id: "Clinical Consult", label: "Clinical Consult", icon: "🩻" },
    { id: "Case History", label: "History & Timeline", icon: "📂" },
    { id: "Clinician View", label: "Clinician Review", icon: "⚕️" },
    { id: "Admin & Telemetry", label: "Admin & AI Metrics", icon: "📊" },
    { id: "Condition Library", label: "Lesion Library", icon: "📖" },
    { id: "System Architecture", label: "System Architecture", icon: "🔬" },
  ];"""

new_nav = """  const navItems = [
    { id: "Dashboard", label: "User Dashboard", icon: "dashboard" },
    { id: "New Case", label: "Image Analysis", icon: "analysis" },
    { id: "Clinical Consult", label: "Clinical Consult", icon: "consult" },
    { id: "Case History", label: "History & Timeline", icon: "history" },
    { id: "Clinician View", label: "Clinician Review", icon: "clinician" },
    { id: "Admin & Telemetry", label: "Admin & AI Metrics", icon: "metrics" },
    { id: "Condition Library", label: "Lesion Library", icon: "library" },
    { id: "System Architecture", label: "System Architecture", icon: "architecture" },
  ];"""

content = content.replace(old_nav, new_nav)

# 3. Replace nav item rendering with renderNavIcon
content = content.replace('<span className="nav-icon">{item.icon}</span>', '<span className="nav-icon">{renderNavIcon(item.icon)}</span>')
content = content.replace('{item.icon} {item.label}', '<>{renderNavIcon(item.icon)} <span>{item.label}</span></>')

# 4. Remove other emojis
content = content.replace('<div className="stat-icon teal">📁</div>', '<div className="stat-icon teal"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg></div>')
content = content.replace('<div className="stat-icon rose">🧠</div>', '<div className="stat-icon rose"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="4" y="4" width="16" height="16" rx="2"/><circle cx="9" cy="9" r="1"/><circle cx="15" cy="15" r="1"/></svg></div>')
content = content.replace('<div className="upload-icon-circle">📷</div>', '<div className="upload-icon-circle"><svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg></div>')
content = content.replace('📅 Chronological Timeline', 'Chronological Timeline')
content = content.replace('🔄 Refresh', 'Refresh')
content = content.replace('🔄 Refresh Telemetry', 'Refresh Telemetry')
content = content.replace('<div className="case-thumb-placeholder">📷</div>', '<div className="case-thumb-placeholder">No Image</div>')
content = content.replace('🩻 Consult', 'Consult')
content = content.replace('"{gradcamLoading ? \\"Generating Grad-CAM...\\" : gradcam ? \\"🔄 Refresh Grad-CAM\\" : \\"🧠 Show Grad-CAM Explainability\\"}"', '{gradcamLoading ? "Generating Grad-CAM..." : gradcam ? "Refresh Grad-CAM" : "Show Grad-CAM Explainability"}')
content = content.replace('gradcam ? "🔄 Refresh Grad-CAM" : "🧠 Show Grad-CAM Explainability"', 'gradcam ? "Refresh Grad-CAM" : "Show Grad-CAM Explainability"')
content = content.replace('<h5>🧠 XAI Explainability (Grad-CAM)</h5>', '<h5>XAI Explainability (Grad-CAM Saliency)</h5>')
content = content.replace('<h5>📊 Classification Confidence for All Classes</h5>', '<h5>Classification Confidence (All 6 Classes)</h5>')
content = content.replace('zoomed ? "🔍 1.6x" : "🔍 Zoom"', 'zoomed ? "1.6x Zoom" : "Zoom"')
content = content.replace('🩻 Open 3-Column Clinical Workstation', 'Open Clinical Workstation')
content = content.replace('"{savingIntake ? \\"Saving...\\" : \\"💾 Save Intake Questionnaire\\"}"', '{savingIntake ? "Saving..." : "Save Intake Questionnaire"}')
content = content.replace('savingIntake ? "Saving..." : "💾 Save Intake Questionnaire"', 'savingIntake ? "Saving..." : "Save Intake Questionnaire"')

# 5. Export buttons integration
old_print_button = """                  <button
                    className="btn btn-secondary"
                    onClick={() => window.print()}
                  >
                    🖨️ Export / Print Report
                  </button>"""

new_export_buttons = """                  <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
                    <button
                      className="btn btn-primary"
                      onClick={() => downloadCasePdf(selectedCase.id, token)}
                    >
                      Download PDF Report
                    </button>
                    <button
                      className="btn btn-secondary"
                      onClick={() => downloadCaseCsv(selectedCase.id, token)}
                    >
                      Export CSV
                    </button>
                    <button
                      className="btn btn-secondary"
                      onClick={() => downloadCaseJson(selectedCase.id, token)}
                    >
                      Export JSON
                    </button>
                    <button
                      className="btn btn-ghost"
                      onClick={() => window.print()}
                    >
                      Print View
                    </button>
                  </div>"""

content = content.replace(old_print_button, new_export_buttons)

path.write_text(content, encoding="utf-8")
print("App.jsx updated cleanly without emojis and with full export functionality!")

