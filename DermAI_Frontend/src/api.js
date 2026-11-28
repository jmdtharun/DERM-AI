const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export { API_BASE_URL };

export async function register(email, password) {
  const response = await fetch(`${API_BASE_URL}/register`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ email, password }),
  });

  const data = await response.json();
  if (!response.ok) {
    const errorMsg =
      typeof data.detail === "string"
        ? data.detail
        : data.detail?.[0]?.msg || "Registration failed";
    throw new Error(errorMsg);
  }
  return data;
}

export async function login(email, password) {
  const formData = new URLSearchParams();
  formData.append("username", email);
  formData.append("password", password);

  const response = await fetch(`${API_BASE_URL}/login`, {
    method: "POST",
    headers: {
      "Content-Type": "application/x-www-form-urlencoded",
    },
    body: formData,
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || "Login failed");
  }
  return data;
}

export async function getMe(token) {
  const response = await fetch(`${API_BASE_URL}/me`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || "Failed to get user profile");
  }
  return data;
}

export async function uploadImage(file, token) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/upload`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
    body: formData,
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || "Image upload failed");
  }
  return data;
}

export async function predictCase(caseId, token, force = false) {
  const url = `${API_BASE_URL}/cases/${caseId}/predict${force ? "?force=true" : ""}`;
  const response = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  const data = await response.json();
  if (!response.ok) {
    if (response.status === 422 && data.detail?.error === "image_quality_too_low") {
      const err = new Error("Image quality is too low for reliable diagnosis");
      err.quality = data.detail.quality;
      err.canForce = true;
      throw err;
    }
    throw new Error(data.detail || "Model prediction failed");
  }
  return data;
}

export async function assessCaseQuality(caseId, token) {
  const response = await fetch(`${API_BASE_URL}/cases/${caseId}/assess-quality`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || "Failed to assess image quality");
  }
  return data;
}

export async function getCases(token) {
  const response = await fetch(`${API_BASE_URL}/cases`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || "Failed to list user cases");
  }
  return data;
}

export async function getCase(caseId, token) {
  const response = await fetch(`${API_BASE_URL}/cases/${caseId}`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || "Failed to get case");
  }
  return data;
}

export async function getConditions() {
  const response = await fetch(`${API_BASE_URL}/conditions`);
  const data = await response.json();
  if (!response.ok) {
    throw new Error("Failed to load condition reference library");
  }
  return data;
}

export async function getCaseGradcam(caseId, token) {
  const response = await fetch(`${API_BASE_URL}/cases/${caseId}/gradcam`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || "Failed to generate Grad-CAM explanation");
  }
  return data;
}

export async function getSystemAnalytics(token) {
  const response = await fetch(`${API_BASE_URL}/analytics/system`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || "Failed to load system analytics");
  }
  return data;
}

export async function saveCaseIntake(caseId, payload, token) {
  const response = await fetch(`${API_BASE_URL}/cases/${caseId}/intake`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || "Failed to save intake questionnaire");
  }
  return data;
}

export async function saveCaseConsult(caseId, payload, token) {
  const response = await fetch(`${API_BASE_URL}/cases/${caseId}/consult`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || "Failed to save clinical consult");
  }
  return data;
}

export async function downloadCasePdf(caseId, token) {
  const response = await fetch(`${API_BASE_URL}/cases/${caseId}/export/pdf`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });
  if (!response.ok) {
    throw new Error("Failed to generate PDF report");
  }
  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `dermai_analysis_report_case_${caseId}.pdf`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}

export async function downloadCaseCsv(caseId, token) {
  const response = await fetch(`${API_BASE_URL}/cases/${caseId}/export/csv`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });
  if (!response.ok) {
    throw new Error("Failed to export CSV");
  }
  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `dermai_case_${caseId}.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}

export async function downloadCaseJson(caseId, token) {
  const response = await fetch(`${API_BASE_URL}/cases/${caseId}/export/json`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });
  if (!response.ok) {
    throw new Error("Failed to export JSON");
  }
  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `dermai_case_${caseId}.json`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}

export async function downloadAllCasesCsv(token) {
  const response = await fetch(`${API_BASE_URL}/cases/export/csv`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });
  if (!response.ok) {
    throw new Error("Failed to export all cases CSV");
  }
  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "dermai_all_cases.csv";
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}
