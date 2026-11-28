# DermAI Frontend

A modern clinical workspace for skin lesion image analysis, case management, and dermatological education.

## Features

- **Dashboard:** Real-time statistics, case counters, and quick actions.
- **AI Diagnosis Studio:** Drag-and-drop image uploader with EXIF auto-orientation, OpenCV quality diagnostics, and live EfficientNetB0 classification.
- **Differential Probability Breakdown:** Animated percentage charts across all 6 lesions (ACK, BCC, MEL, NEV, SCC, SEK).
- **Case History Archive:** Search, filter, and inspect past patient cases with full image zoom and historical telemetry.
- **Dermatological Lesion Library:** Educational guide on clinical characteristics, symptoms, ABCDE guidelines for melanoma, and specialist recommendations.
- **Report Export:** Formatted clinical case summary ready for print or PDF export.
- **Authentication:** In-app tabbed Sign In & Register modal with demo test account autofill.

## Running Locally

1. Install dependencies:
```bash
npm install
```

2. Start the development server:
```bash
npm run dev
```

3. Open `http://localhost:5173` in your browser. Ensure the FastAPI backend is running on `http://127.0.0.1:8000`.

## Production Build

```bash
npm run build
```
Build output is saved to `dist/`.
