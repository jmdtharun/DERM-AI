import React from "react";

export default function LandingPageView({
  onStartAnalysis,
  onOpenAuth,
  backendHealthy = true,
  conditions = {},
}) {
  const lesionList = [
    {
      code: "BCC",
      name: "Basal Cell Carcinoma",
      category: "Malignant (Non-Melanoma)",
      categoryClass: "tag-malignant",
      description:
        "The most common form of skin cancer globally. Arises from basal cells in the deepest layer of the epidermis, typically presenting as a pearly or translucent papule with telangiectasia.",
    },
    {
      code: "SCC",
      name: "Squamous Cell Carcinoma",
      category: "Malignant (Non-Melanoma)",
      categoryClass: "tag-malignant",
      description:
        "The second most common skin cancer, developing from squamous keratinocytes. Often manifests as a firm, hyperkeratotic, crusting nodule or non-healing ulcer with potential to metastasize.",
    },
    {
      code: "MEL",
      name: "Melanoma",
      category: "Malignant (Melanoma)",
      categoryClass: "tag-critical",
      description:
        "The most aggressive and lethal cutaneous neoplasm, arising from transformed melanocytes. Clinically assessed using ABCDE criteria (Asymmetry, Border irregularity, Color variegation, Diameter >6mm, Evolving).",
    },
    {
      code: "ACK",
      name: "Actinic Keratosis",
      category: "Pre-Malignant",
      categoryClass: "tag-premalignant",
      description:
        "A chronic, UV-induced intraepidermal lesion considered a direct precursor to invasive cutaneous squamous cell carcinoma. Characterized by rough, erythematous, sandpaper-like scaly plaques.",
    },
    {
      code: "NEV",
      name: "Melanocytic Nevus",
      category: "Benign",
      categoryClass: "tag-benign",
      description:
        "A benign circumscribed proliferation of melanocytes. Displays uniform pigmentation, symmetrical oval or circular architecture, and well-demarcated margins.",
    },
    {
      code: "SEK",
      name: "Seborrheic Keratosis",
      category: "Benign",
      categoryClass: "tag-benign",
      description:
        "A non-cancerous benign epidermal proliferation commonly developing with aging. Appears as a well-circumscribed, waxy or verrucous plaque with a characteristic 'stuck-on' visual morphology.",
    },
  ];

  return (
    <div className="landing-wrapper">
      {/* 1. Header Navigation */}
      <header className="landing-nav">
        <div className="landing-nav-inner">
          <div className="landing-brand">
            <div className="brand-icon">D</div>
            <div>
              <span className="brand-title">DermAI</span>
              <span className="brand-subtitle">Clinical Decision Support</span>
            </div>
          </div>

          <nav className="landing-links" aria-label="Landing Navigation">
            <a href="#workflow" className="landing-nav-link">Workflow</a>
            <a href="#capabilities" className="landing-nav-link">Capabilities</a>
            <a href="#lesions" className="landing-nav-link">Lesion Guide</a>
            <a href="#safety" className="landing-nav-link">Clinical Safety</a>
          </nav>

          <div className="landing-nav-actions">
            <div className="landing-status-indicator" title={backendHealthy ? "FastAPI backend active" : "Backend unreachable"}>
              <span className={`status-dot ${backendHealthy ? "status-online" : "status-offline"}`} />
              <span className="status-label">{backendHealthy ? "API Online" : "Connecting..."}</span>
            </div>

            <button
              type="button"
              className="landing-btn-login"
              onClick={() => onOpenAuth("login")}
            >
              Sign In
            </button>

            <button
              type="button"
              className="landing-btn-cta"
              onClick={onStartAnalysis}
            >
              Start Skin Analysis
            </button>
          </div>
        </div>
      </header>

      {/* 2. Hero Section */}
      <section className="landing-hero">
        <div className="landing-hero-content">
          <div className="landing-badge">
            <span className="landing-badge-icon">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></svg>
            </span>
            <span>CLINICAL DERMATOLOGICAL DECISION SUPPORT SYSTEM</span>
          </div>

          <h1 className="landing-title">
            Objective, Explainable Skin Lesion Classification at the Point of Care
          </h1>

          <p className="landing-description">
            DermAI assists clinicians and triage specialists in evaluating clinical skin photography across 6 primary diagnostic classes. Powered by deep convolutional neural networks with automated photographic quality assessment, calibrated differential probabilities, and Grad-CAM visual attention heatmaps.
          </p>

          <div className="landing-hero-actions">
            <button
              type="button"
              className="landing-cta-primary"
              onClick={onStartAnalysis}
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>
              Start Skin-Image Analysis
            </button>

            <button
              type="button"
              className="landing-cta-secondary"
              onClick={() => onOpenAuth("login")}
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4"/><polyline points="10 17 15 12 10 7"/><line x1="15" y1="12" x2="3" y2="12"/></svg>
              Sign In to Workspace
            </button>
          </div>

          <div className="landing-meta-strip">
            <div className="landing-meta-item">
              <span className="landing-meta-value">6 Classes</span>
              <span className="landing-meta-desc">BCC, SCC, MEL, ACK, NEV, SEK</span>
            </div>
            <div className="landing-meta-divider" />
            <div className="landing-meta-item">
              <span className="landing-meta-value">PAD-UFES-20</span>
              <span className="landing-meta-desc">Real-World Clinical Smartphone Data</span>
            </div>
            <div className="landing-meta-divider" />
            <div className="landing-meta-item">
              <span className="landing-meta-value">Automated QA</span>
              <span className="landing-meta-desc">Laplacian Blur & Exposure Screening</span>
            </div>
            <div className="landing-meta-divider" />
            <div className="landing-meta-item">
              <span className="landing-meta-value">Grad-CAM XAI</span>
              <span className="landing-meta-desc">Saliency Localization Heatmaps</span>
            </div>
            <div className="landing-meta-divider" />
            <div className="landing-meta-item">
              <span className="landing-meta-value">PDF Reports</span>
              <span className="landing-meta-desc">Tamper-Evident Medical Documentation</span>
            </div>
          </div>
        </div>
      </section>

      {/* 3. Four-Step Workflow Section */}
      <section id="workflow" className="landing-section landing-workflow-section">
        <div className="landing-section-header">
          <span className="section-eyebrow">STANDARDIZED PIPELINE</span>
          <h2 className="section-heading">How DermAI Works: Standardized 4-Step Clinical Workflow</h2>
          <p className="section-subheading">
            From patient image acquisition through automated quality assurance to calibrated multi-class inference and visual consultation documentation.
          </p>
        </div>

        <div className="workflow-grid">
          <div className="workflow-card">
            <div className="workflow-step-num">01</div>
            <div className="workflow-card-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>
            </div>
            <h3>Image Acquisition</h3>
            <p>
              Upload clinical macro-photography or capture directly on mobile/webcam using an integrated visual alignment reticle for proper focal distance and framing.
            </p>
            <div className="workflow-tag">JPEG & PNG · Up to 10 MB</div>
          </div>

          <div className="workflow-card">
            <div className="workflow-step-num">02</div>
            <div className="workflow-card-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
            </div>
            <h3>Automated Quality Screening</h3>
            <p>
              OpenCV Laplacian variance screens for motion blur (&sigma;<sup>2</sup> &ge; 50). Mean luminance verifies illumination (40–215), preventing out-of-distribution inference failures.
            </p>
            <div className="workflow-tag">Blur & Exposure Checks</div>
          </div>

          <div className="workflow-card">
            <div className="workflow-step-num">03</div>
            <div className="workflow-card-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="2" y="3" width="20" height="14" rx="2" ry="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>
            </div>
            <h3>Deep Model Inference</h3>
            <p>
              Preprocessed inputs (224&times;224 RGB, standardized float32 arrays) are evaluated by fine-tuned convolutional architectures, producing a full 6-class calibrated probability vector.
            </p>
            <div className="workflow-tag">MobileNetV3 / EfficientNet-B0</div>
          </div>

          <div className="workflow-card">
            <div className="workflow-step-num">04</div>
            <div className="workflow-card-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
            </div>
            <h3>Differential & Explainability</h3>
            <p>
              Inspect Top-3 differential predictions, review layer-specific Grad-CAM visual heatmaps highlighting salient regions, and export hospital-grade medical PDF reports.
            </p>
            <div className="workflow-tag">Grad-CAM & PDF Export</div>
          </div>
        </div>
      </section>

      {/* 4. Core Capabilities Section */}
      <section id="capabilities" className="landing-section landing-capabilities-section">
        <div className="landing-section-header">
          <span className="section-eyebrow">SYSTEM CAPABILITIES</span>
          <h2 className="section-heading">Clinical-Grade Decision Support Capabilities</h2>
          <p className="section-subheading">
            Built from first principles for diagnostic transparency, reproducibility, and clinical safety.
          </p>
        </div>

        <div className="capabilities-grid">
          <div className="capability-card">
            <div className="capability-icon">
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><path d="M8 12h8"/><path d="M12 8v8"/></svg>
            </div>
            <h3>Multi-Class Differential Diagnosis</h3>
            <p>
              Rather than collapsing predictions into a forced binary decision, DermAI generates a continuous probability distribution across 6 distinct benign, precancerous, and malignant conditions. Clinicians view the complete Top-3 differential ranking with explicit ambiguity detection when margins are narrow.
            </p>
          </div>

          <div className="capability-card">
            <div className="capability-icon">
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
            </div>
            <h3>Grad-CAM Visual Explainability (XAI)</h3>
            <p>
              Grad-CAM computes the gradients of the predicted class score with respect to the final convolutional feature maps, creating a visual heat map superimposed over the original lesion photograph. This allows clinicians to verify whether the model attended to true pigment structures or camera artifacts.
            </p>
          </div>

          <div className="capability-card">
            <div className="capability-icon">
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
            </div>
            <h3>Case History & Longitudinal Tracking</h3>
            <p>
              Every analysis is permanently committed to an ACID-compliant database tagged by user, original image storage path, model version, and timestamp. Clinicians can review longitudinal progression, retrieve historical cases, and compare up to three cases side-by-side.
            </p>
          </div>

          <div className="capability-card">
            <div className="capability-icon">
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
            </div>
            <h3>Standardized Multi-Format Medical Reports</h3>
            <p>
              Generate high-clarity ReportLab Platypus PDF consultation reports featuring dual visual evidence plates (original lesion and Grad-CAM overlay side-by-side), patient intake metadata, and clinical consult notes, alongside structured CSV and JSON exports for clinical workflows.
            </p>
          </div>
        </div>
      </section>

      {/* 5. 6-Class Lesion Reference Guide */}
      <section id="lesions" className="landing-section landing-lesions-section">
        <div className="landing-section-header">
          <span className="section-eyebrow">DIAGNOSTIC SCOPE</span>
          <h2 className="section-heading">Supported Dermatological Lesion Classes</h2>
          <p className="section-subheading">
            Trained and evaluated on the PAD-UFES-20 dermatological smartphone dataset across 6 primary conditions.
          </p>
        </div>

        <div className="lesions-grid">
          {lesionList.map((item) => (
            <div key={item.code} className="lesion-card">
              <div className="lesion-card-header">
                <div>
                  <span className="lesion-code">{item.code}</span>
                  <h4 className="lesion-name">{item.name}</h4>
                </div>
                <span className={`lesion-tag ${item.categoryClass}`}>
                  {item.category}
                </span>
              </div>
              <p className="lesion-desc">{item.description}</p>
            </div>
          ))}
        </div>
      </section>

      {/* 6. Clinical Safety & Limitation Statement */}
      <section id="safety" className="landing-section landing-safety-section">
        <div className="safety-callout-card">
          <div className="safety-callout-header">
            <div className="safety-icon-wrapper">
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#0f766e" strokeWidth="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
            </div>
            <div>
              <h3>Clinical Safety & Diagnostic Limitation Advisory</h3>
              <p className="safety-subtitle">Essential regulatory notice regarding AI-assisted dermatological triage</p>
            </div>
          </div>

          <div className="safety-content">
            <div className="safety-point">
              <strong>Informational and Decision-Support Only:</strong>
              <p>
                DermAI is an investigational computer-aided triage tool. Predictions generated by this system are purely statistical and informational. They do NOT constitute an automated medical diagnosis, clinical biopsy, or definitive pathological confirmation.
              </p>
            </div>

            <div className="safety-point">
              <strong>Mandatory Professional Evaluation:</strong>
              <p>
                This application is never a substitute for in-person evaluation, dermoscopy, or biopsy performed by a licensed board-certified dermatologist. Any suspicious, enlarging, or symptomatic lesion must undergo urgent specialist clinical examination.
              </p>
            </div>

            <div className="safety-point">
              <strong>No Fabricated Severity or Staging:</strong>
              <p>
                In strict adherence to medical safety principles, DermAI does NOT fabricate clinical severity, cancer staging, or prognostic risks. The PAD-UFES-20 training dataset contains class labels only; confidence percentages reflect dataset conditional likelihoods, not absolute clinical risk.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* 7. Bottom Call to Action */}
      <section className="landing-bottom-cta">
        <div className="landing-bottom-inner">
          <h2>Ready to Evaluate a Clinical Skin Lesion?</h2>
          <p>
            Experience our calibrated deep learning pipeline with automated quality validation and Grad-CAM explainability.
          </p>
          <div className="landing-bottom-buttons">
            <button
              type="button"
              className="landing-cta-primary"
              onClick={onStartAnalysis}
            >
              Start Skin-Image Analysis
            </button>
            <button
              type="button"
              className="landing-cta-secondary"
              onClick={() => onOpenAuth("login")}
            >
              Sign In to Workspace
            </button>
          </div>
        </div>
      </section>

      {/* 8. Footer */}
      <footer className="landing-footer">
        <div className="landing-footer-inner">
          <div className="footer-left">
            <strong>DermAI — Dermatology AI Decision Support System</strong>
            <p>Developed with TensorFlow, OpenCV, FastAPI, and React. Built on PAD-UFES-20 Dataset.</p>
          </div>
          <div className="footer-right">
            <span>Week 7 Milestone Release · Version 1.0 ML</span>
          </div>
        </div>
      </footer>
    </div>
  );
}

