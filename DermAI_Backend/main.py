import os
import io
import base64
import json
import sqlite3
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from datetime import datetime, timedelta, timezone

import numpy as np
import tensorflow as tf
from fastapi import (
    FastAPI,
    Depends,
    File,
    HTTPException,
    UploadFile,
    Query,
    Response,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from dotenv import load_dotenv
from jose import JWTError, jwt
from PIL import Image, ImageOps, UnidentifiedImageError
from pwdlib import PasswordHash
from pydantic import BaseModel

from gradcam import compute_gradcam
from preprocessing import assess_image_quality
from report_generator import generate_case_json, generate_cases_csv, generate_case_pdf
from inference import (
    InferenceExecutionError,
    InferenceInputError,
    LABELS_PATH,
    MODEL_PATH,
    MODEL_VERSION,
    assess_prediction_reliability,
    load_model_artifact,
    predict_image,
)


load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "dermai.db"
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
if not JWT_SECRET_KEY:
    raise RuntimeError("Set JWT_SECRET_KEY in your .env file")

ALGORITHM = "HS256"
TOKEN_MINUTES = 30
MAX_FILE_SIZE = 10 * 1024 * 1024
password_hash = PasswordHash.recommended()
ALLOWED_FORMATS = {"JPEG": ".jpg", "PNG": ".png"}

skin_model, CLASS_LABELS, _ = load_model_artifact()

DISEASE_METADATA = {
    "ACK": {
        "code": "ACK",
        "name": "Actinic Keratosis",
        "common_name": "Solar Keratosis / Precancerous Patch",
        "category": "Precancerous",
        "risk_level": "Moderate",
        "risk_color": "#eab308",
        "description": "A rough, scaly patch on the skin caused by chronic ultraviolet (UV) radiation. A small percentage can progress to invasive squamous cell carcinoma if left untreated.",
        "symptoms": "Rough, sandpaper-like scaly patch, pink/red/brown base, occasional itching or burning sensation.",
        "recommendation": "Dermatological evaluation recommended. Treatment options include cryotherapy, photodynamic therapy, or topical 5-FU/imiquimod.",
    },
    "BCC": {
        "code": "BCC",
        "name": "Basal Cell Carcinoma",
        "common_name": "Basal Cell Skin Cancer",
        "category": "Malignant (Non-Melanoma)",
        "risk_level": "High",
        "risk_color": "#f97316",
        "description": "The most frequent form of skin cancer worldwide. Originates in the basal layer of the epidermis. Highly curable when detected early, but can be locally destructive to surrounding cartilage and bone.",
        "symptoms": "Pearly or translucent papule, rolled border, central ulceration or bleeding, telangiectasia (visible tiny blood vessels).",
        "recommendation": "Prompt specialist biopsy and surgical consultation (Mohs micrographic surgery or standard surgical excision).",
    },
    "MEL": {
        "code": "MEL",
        "name": "Melanoma",
        "common_name": "Malignant Melanoma",
        "category": "Malignant (Melanoma)",
        "risk_level": "Critical",
        "risk_color": "#ef4444",
        "description": "The deadliest form of skin cancer, arising from pigment-producing melanocytes. It carries high potential for aggressive lymphatic and hematogenous metastasis if not caught in early in-situ stages.",
        "symptoms": "Follows ABCDE criteria: Asymmetry, irregular Borders, varied Colors (black/brown/blue/red), Diameter > 6mm, and Evolving/changing lesion.",
        "recommendation": "URGENT consultation with a dermatologist or surgical oncologist. Immediate excisional biopsy and histopathological staging required.",
    },
    "NEV": {
        "code": "NEV",
        "name": "Melanocytic Nevus",
        "common_name": "Common Mole / Birthmark",
        "category": "Benign",
        "risk_level": "Low",
        "risk_color": "#10b981",
        "description": "A non-cancerous proliferation of melanocytic cells. Extremely common and benign, typically developing during childhood and young adulthood.",
        "symptoms": "Uniformly pigmented, symmetrical round or oval macule or papule with sharp, distinct margins.",
        "recommendation": "Routine clinical self-monitoring. Seek medical review if the mole undergoes changes in size, shape, elevation, or pigment pattern.",
    },
    "SCC": {
        "code": "SCC",
        "name": "Squamous Cell Carcinoma",
        "common_name": "Squamous Cell Skin Cancer",
        "category": "Malignant (Non-Melanoma)",
        "risk_level": "High",
        "risk_color": "#ea580c",
        "description": "The second most prevalent skin cancer, arising from the squamous cells of the epidermis. Unlike BCC, SCC has a notable risk of metastasizing to regional lymph nodes.",
        "symptoms": "Firm red nodule, keratotic crusted papule, or non-healing ulcer that may bleed easily upon touch.",
        "recommendation": "Prompt biopsy and dermatologic surgery. Complete surgical margin clearance or Mohs surgery advised.",
    },
    "SEK": {
        "code": "SEK",
        "name": "Seborrheic Keratosis",
        "common_name": "Benign Warty Skin Growth",
        "category": "Benign",
        "risk_level": "Low",
        "risk_color": "#06b6d4",
        "description": "A benign, non-cancerous epithelial skin tumor commonly seen with aging. Completely harmless, though its dark pigment can clinically mimic melanoma to an untrained eye.",
        "symptoms": "Waxy, elevated, 'stuck-on' plaque with a rough or verrucous surface, ranging from tan to deep brown-black.",
        "recommendation": "No treatment necessary except for cosmetic preference or if irritated by friction. Dermatologist check advised if diagnosis is uncertain.",
    },
}


def connect_db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_db():
    with connect_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS cases (
                case_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'uploaded',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            );

            CREATE TABLE IF NOT EXISTS uploaded_images (
                image_id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id INTEGER NOT NULL,
                storage_path TEXT NOT NULL,
                file_type TEXT NOT NULL,
                validation_status TEXT NOT NULL DEFAULT 'pending',
                original_filename TEXT,
                mime_type TEXT,
                file_size INTEGER,
                uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (case_id) REFERENCES cases(case_id)
            );

            CREATE TABLE IF NOT EXISTS model_versions (
                model_id INTEGER PRIMARY KEY AUTOINCREMENT,
                version_name TEXT NOT NULL UNIQUE,
                model_path TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS prediction_history (
                prediction_id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id INTEGER NOT NULL,
                model_id INTEGER NOT NULL,
                predicted_class TEXT,
                confidence REAL,
                probabilities_json TEXT,
                predicted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (case_id) REFERENCES cases(case_id),
                FOREIGN KEY (model_id) REFERENCES model_versions(model_id)
            );
            """
        )

        # Column migrations for existing databases
        img_cols = [
            r[1]
            for r in conn.execute("PRAGMA table_info(uploaded_images)").fetchall()
        ]
        if "original_filename" not in img_cols:
            conn.execute("ALTER TABLE uploaded_images ADD COLUMN original_filename TEXT")
        if "mime_type" not in img_cols:
            conn.execute("ALTER TABLE uploaded_images ADD COLUMN mime_type TEXT")
        if "file_size" not in img_cols:
            conn.execute("ALTER TABLE uploaded_images ADD COLUMN file_size INTEGER")

        pred_cols = [
            r[1]
            for r in conn.execute("PRAGMA table_info(prediction_history)").fetchall()
        ]
        if "probabilities_json" not in pred_cols:
            conn.execute("ALTER TABLE prediction_history ADD COLUMN probabilities_json TEXT")

        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS case_intake (
                case_id INTEGER PRIMARY KEY,
                reason_for_visit TEXT DEFAULT '',
                skin_type TEXT DEFAULT 'Not specified',
                anatomical_region TEXT DEFAULT 'Not specified',
                symptoms_json TEXT DEFAULT '{}',
                medical_history TEXT DEFAULT '',
                sun_exposure TEXT DEFAULT '',
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (case_id) REFERENCES cases(case_id)
            );

            CREATE TABLE IF NOT EXISTS case_consults (
                consult_id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                clinical_impression TEXT DEFAULT '',
                recommendation TEXT NOT NULL,
                follow_up_interval TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (case_id) REFERENCES cases(case_id),
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            );
            """
        )

        # Ensure Admin and Clinician accounts exist with expected roles
        admin_row = conn.execute("SELECT user_id FROM users WHERE email = 'admin@dermai.org'").fetchone()
        if not admin_row:
            conn.execute(
                "INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)",
                ("admin@dermai.org", password_hash.hash("DermAIAdmin2026!"), "admin"),
            )
        else:
            conn.execute(
                "UPDATE users SET role = 'admin' WHERE email = 'admin@dermai.org'"
            )

        demo_row = conn.execute("SELECT user_id FROM users WHERE email = 'demo@dermai.org'").fetchone()
        if not demo_row:
            conn.execute(
                "INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)",
                ("demo@dermai.org", password_hash.hash("ClinicalDemo2026!"), "clinician"),
            )


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_db()
    yield


app = FastAPI(
    title="DermAI API",
    version="1.0.0",
    description="Educational AI skin lesion assessment prototype API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount uploads directory for static image serving
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")


class RegisterRequest(BaseModel):
    email: str
    password: str


class CaseIntakeRequest(BaseModel):
    reason_for_visit: str = ""
    skin_type: str = "Not specified"
    anatomical_region: str = "Not specified"
    symptoms: dict[str, bool] = {}
    medical_history: str = ""
    sun_exposure: str = ""


class CaseConsultRequest(BaseModel):
    clinical_impression: str = ""
    recommendation: str
    follow_up_interval: str = ""
    notes: str = ""


def create_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": str(user_id),
            "iat": now,
            "exp": now + timedelta(minutes=TOKEN_MINUTES),
        },
        JWT_SECRET_KEY,
        algorithm=ALGORITHM,
    )


def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(
            token,
            JWT_SECRET_KEY,
            algorithms=[ALGORITHM],
        )

        subject = payload.get("sub")
        if not subject:
            raise HTTPException(
                status_code=401,
                detail="Invalid token",
            )

        user_id = int(subject)

    except (JWTError, ValueError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    with connect_db() as conn:
        user = conn.execute(
            """
            SELECT user_id, email, role
            FROM users
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="User no longer exists",
        )

    return dict(user)


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "DermAI API",
        "version": "1.0.0",
        "model_loaded": skin_model is not None,
    }


@app.get("/conditions")
def get_conditions():
    """Returns educational descriptions, clinical details, and risk categories for all 6 skin lesions."""
    return DISEASE_METADATA


@app.post("/register", status_code=201)
def register(data: RegisterRequest):
    email = data.email.strip().lower()
    password = data.password

    if "@" not in email or len(email) > 254:
        raise HTTPException(
            status_code=400,
            detail="Invalid email",
        )

    if len(password) < 12:
        raise HTTPException(
            status_code=400,
            detail="Password must be at least 12 characters",
        )

    if len(password) > 128:
        raise HTTPException(
            status_code=400,
            detail="Password must be at most 128 characters",
        )

    hashed = password_hash.hash(password)

    try:
        with connect_db() as conn:
            cur = conn.execute(
                """
                INSERT INTO users (email, password_hash)
                VALUES (?, ?)
                """,
                (email, hashed),
            )
            user_id = cur.lastrowid

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Email already registered",
        )

    return {
        "user_id": user_id,
        "email": email,
        "message": "User registered successfully",
    }


@app.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends()):
    email = form.username.strip().lower()

    with connect_db() as conn:
        user = conn.execute(
            """
            SELECT user_id, email, password_hash
            FROM users
            WHERE email = ?
            """,
            (email,),
        ).fetchone()

    if not user or not password_hash.verify(
        form.password,
        user["password_hash"],
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return {
        "access_token": create_token(user["user_id"]),
        "token_type": "bearer",
        "expires_in": TOKEN_MINUTES * 60,
    }


@app.get("/me")
def me(user=Depends(get_current_user)):
    return user


@app.post("/upload", status_code=201)
async def upload_image(
    file: UploadFile = File(...),
    user=Depends(get_current_user),
):
    contents = await file.read(MAX_FILE_SIZE + 1)

    if not contents:
        raise HTTPException(
            status_code=400,
            detail="Empty file",
        )

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File exceeds 10 MB",
        )

    # Step 1: verify file format and integrity
    try:
        with Image.open(io.BytesIO(contents)) as image:
            image_format = image.format
            image.verify()
    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError,
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid or corrupted image",
        )

    if image_format not in ALLOWED_FORMATS:
        raise HTTPException(
            status_code=415,
            detail="Only JPEG and PNG images are supported",
        )

    # Step 2: confirm pixels can be safely decoded
    try:
        with Image.open(io.BytesIO(contents)) as image:
            image.load()
    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError,
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid or corrupted image",
        )

    ext = ALLOWED_FORMATS[image_format]
    storage_name = f"{uuid.uuid4().hex}{ext}"

    final_path = UPLOAD_DIR / storage_name
    temp_path = UPLOAD_DIR / f".{storage_name}.tmp"
    file_moved = False

    try:
        with open(temp_path, "xb") as f:
            f.write(contents)
            f.flush()
            os.fsync(f.fileno())

        with connect_db() as conn:
            cur = conn.execute(
                """
                INSERT INTO cases (user_id, status)
                VALUES (?, ?)
                """,
                (user["user_id"], "uploaded"),
            )
            case_id = cur.lastrowid

            conn.execute(
                """
                INSERT INTO uploaded_images
                    (case_id, storage_path, file_type, validation_status,
                     original_filename, mime_type, file_size)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    case_id,
                    f"uploads/{storage_name}",
                    image_format,
                    "valid",
                    file.filename or "unknown",
                    file.content_type or f"image/{image_format.lower()}",
                    len(contents),
                ),
            )

            os.replace(temp_path, final_path)
            file_moved = True

        initial_quality = assess_image_quality(str(final_path))

        return {
            "case_id": case_id,
            "status": "uploaded",
            "image_format": image_format,
            "message": "Image validated and saved",
            "storage_path": f"uploads/{storage_name}",
            "image_url": f"/uploads/{storage_name}",
            "quality": initial_quality,
        }

    except Exception:
        temp_path.unlink(missing_ok=True)
        if file_moved:
            final_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail="Upload could not be saved. Please retry.",
        )


def _enrich_prediction(pred_row) -> dict:
    p = dict(pred_row)
    p["confidence_percent"] = round(p["confidence"] * 100, 2)
    class_probs = None
    if p.get("probabilities_json"):
        try:
            class_probs = json.loads(p["probabilities_json"])
        except Exception:
            class_probs = None
    p["class_probabilities"] = class_probs
    p_class = p["predicted_class"]
    p["disease_info"] = DISEASE_METADATA.get(p_class)
    if class_probs:
        ranked = sorted(class_probs.items(), key=lambda kv: kv[1], reverse=True)[:3]
        top_preds = [
            {"rank": idx + 1, "class_name": k, "score": round(v / 100.0, 4), "percentage": v}
            for idx, (k, v) in enumerate(ranked)
        ]
        p["top_predictions"] = top_preds
        p["prediction_reliability"] = assess_prediction_reliability(top_preds, p["confidence"])
    return p


@app.get("/cases")
def list_user_cases(user=Depends(get_current_user)):
    """Lists all cases for the current authenticated user with their latest image and prediction details."""
    with connect_db() as conn:
        cases_rows = conn.execute(
            """
            SELECT c.case_id, c.status, c.created_at
            FROM cases c
            WHERE c.user_id = ?
            ORDER BY c.case_id DESC
            """,
            (user["user_id"],),
        ).fetchall()

        cases_list = []
        for c in cases_rows:
            case_id = c["case_id"]

            img = conn.execute(
                """
                SELECT image_id, storage_path, file_type, validation_status,
                       original_filename, file_size, uploaded_at
                FROM uploaded_images
                WHERE case_id = ?
                ORDER BY image_id DESC
                LIMIT 1
                """,
                (case_id,),
            ).fetchone()

            pred = conn.execute(
                """
                SELECT p.prediction_id, p.predicted_class, p.confidence,
                       p.probabilities_json, p.predicted_at, m.version_name
                FROM prediction_history p
                JOIN model_versions m ON p.model_id = m.model_id
                WHERE p.case_id = ?
                ORDER BY p.prediction_id DESC
                LIMIT 1
                """,
                (case_id,),
            ).fetchone()

            img_data = None
            if img:
                img_data = dict(img)
                img_data["image_url"] = f"/{img_data['storage_path']}"

            pred_data = _enrich_prediction(pred) if pred else None

            cases_list.append(
                {
                    "case_id": case_id,
                    "status": c["status"],
                    "created_at": c["created_at"],
                    "image": img_data,
                    "latest_prediction": pred_data,
                }
            )

    return {"cases": cases_list, "total": len(cases_list)}


@app.get("/cases/{case_id}")
def get_case(
    case_id: int,
    user=Depends(get_current_user),
):
    with connect_db() as conn:
        case = conn.execute(
            """
            SELECT case_id, status, created_at
            FROM cases
            WHERE case_id = ? AND user_id = ?
            """,
            (case_id, user["user_id"]),
        ).fetchone()

        if case is None:
            raise HTTPException(
                status_code=404,
                detail="Case not found",
            )

        images = conn.execute(
            """
            SELECT image_id, storage_path, file_type,
                   validation_status, original_filename, file_size, uploaded_at
            FROM uploaded_images
            WHERE case_id = ?
            ORDER BY image_id ASC
            """,
            (case_id,),
        ).fetchall()

        predictions = conn.execute(
            """
            SELECT p.prediction_id, p.predicted_class, p.confidence,
                   p.probabilities_json, p.predicted_at, m.version_name
            FROM prediction_history p
            JOIN model_versions m ON p.model_id = m.model_id
            WHERE p.case_id = ?
            ORDER BY p.prediction_id DESC
            """,
            (case_id,),
        ).fetchall()

        intake_row = conn.execute(
            "SELECT * FROM case_intake WHERE case_id = ?",
            (case_id,),
        ).fetchone()

        consult_rows = conn.execute(
            """
            SELECT consult_id, clinical_impression, recommendation, follow_up_interval, notes, created_at
            FROM case_consults
            WHERE case_id = ?
            ORDER BY consult_id DESC
            """,
            (case_id,),
        ).fetchall()

    images_data = []
    for img in images:
        d = dict(img)
        d["image_url"] = f"/{d['storage_path']}"
        images_data.append(d)

    preds_data = [_enrich_prediction(pred) for pred in predictions]

    intake_data = None
    if intake_row:
        intake_data = dict(intake_row)
        try:
            intake_data["symptoms"] = json.loads(intake_data.get("symptoms_json") or "{}")
        except Exception:
            intake_data["symptoms"] = {}

    consults_data = [dict(r) for r in consult_rows]

    timeline = []
    for img in images_data:
        timeline.append({
            "timestamp": img.get("uploaded_at"),
            "actor": "User",
            "action": "Imaging",
            "details": f"Uploaded {img.get('original_filename') or 'lesion image'} ({img.get('file_type')})",
        })
    for pred in preds_data:
        timeline.append({
            "timestamp": pred.get("predicted_at"),
            "actor": pred.get("version_name") or "AI Model",
            "action": "AI Analysis",
            "details": f"Predicted {pred.get('predicted_class')} ({pred.get('confidence_percent')}%)",
        })
    if intake_data:
        timeline.append({
            "timestamp": intake_data.get("updated_at"),
            "actor": "User / Intake",
            "action": "Questionnaire",
            "details": f"Region: {intake_data.get('anatomical_region')} · Skin Type: {intake_data.get('skin_type')}",
        })
    for c_item in consults_data:
        timeline.append({
            "timestamp": c_item.get("created_at"),
            "actor": "Clinician",
            "action": f"Consult ({c_item.get('recommendation')})",
            "details": c_item.get("notes") or c_item.get("clinical_impression") or "Consult note recorded",
        })
    timeline.sort(key=lambda x: str(x.get("timestamp") or ""), reverse=True)

    return {
        "case": dict(case),
        "images": images_data,
        "predictions": preds_data,
        "latest_prediction": preds_data[0] if preds_data else None,
        "intake": intake_data,
        "consults": consults_data,
        "timeline": timeline,
    }


@app.get("/cases/{case_id}/image")
def get_case_image(
    case_id: int,
    user=Depends(get_current_user),
):
    """Secure direct image download/preview endpoint for a case."""
    with connect_db() as conn:
        case = conn.execute(
            "SELECT case_id FROM cases WHERE case_id = ? AND user_id = ?",
            (case_id, user["user_id"]),
        ).fetchone()

        if not case:
            raise HTTPException(status_code=404, detail="Case not found")

        img = conn.execute(
            "SELECT storage_path, file_type FROM uploaded_images WHERE case_id = ? ORDER BY image_id DESC LIMIT 1",
            (case_id,),
        ).fetchone()

    if not img:
        raise HTTPException(status_code=404, detail="No image found for this case")

    file_path = BASE_DIR / img["storage_path"]
    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="Stored image file not found")

    media_type = "image/png" if img["file_type"] == "PNG" else "image/jpeg"
    return FileResponse(file_path, media_type=media_type)


@app.get("/cases/{case_id}/export/json")
def export_case_json(
    case_id: int,
    user=Depends(get_current_user),
):
    """Export full structured clinical record and prediction details in JSON format."""
    detail = get_case(case_id, user=user)
    case_info = {
        "id": case_id,
        "patient_id": detail["case"].get("patient_id"),
        "created_at": detail["case"].get("created_at"),
        "prediction": detail.get("latest_prediction"),
        "predictions_history": detail.get("predictions", []),
        "quality_assessment": detail["images"][0].get("quality") if detail.get("images") else {},
        "intake": detail.get("intake"),
        "consult": detail.get("consults")[0] if detail.get("consults") else None,
        "timeline": detail.get("timeline", []),
    }
    json_str = generate_case_json(case_info)
    return Response(
        content=json_str,
        media_type="application/json",
        headers={"Content-Disposition": f"attachment; filename=dermai_case_{case_id}.json"},
    )


@app.get("/cases/{case_id}/export/csv")
def export_case_csv(
    case_id: int,
    user=Depends(get_current_user),
):
    """Export structured case prediction summary in CSV format."""
    detail = get_case(case_id, user=user)
    case_info = {
        "id": case_id,
        "patient_id": detail["case"].get("patient_id"),
        "created_at": detail["case"].get("created_at"),
        "prediction": detail.get("latest_prediction"),
        "quality_assessment": detail["images"][0].get("quality") if detail.get("images") else {},
        "filename": detail["images"][0].get("original_filename") if detail.get("images") else "",
    }
    csv_str = generate_cases_csv([case_info])
    return Response(
        content=csv_str,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=dermai_case_{case_id}.csv"},
    )


@app.get("/cases/{case_id}/export/pdf")
def export_case_pdf(
    case_id: int,
    user=Depends(get_current_user),
):
    """Generate and stream a clinical decision-support PDF report for this case."""
    detail = get_case(case_id, user=user)
    orig_path = None
    if detail.get("images"):
        rel_path = detail["images"][0].get("storage_path")
        if rel_path:
            p = BASE_DIR / rel_path
            if p.is_file():
                orig_path = str(p)

    gradcam_path = None
    gradcam_dir = BASE_DIR / "reports" / "gradcam"
    gradcam_dir.mkdir(parents=True, exist_ok=True)
    possible_overlay = gradcam_dir / f"gradcam_case_{case_id}_overlay.png"
    if possible_overlay.is_file():
        gradcam_path = str(possible_overlay)
    elif orig_path and detail.get("latest_prediction"):
        try:
            pred_class = (
                detail["latest_prediction"].get("predicted_class")
                or detail["latest_prediction"].get("predicted_condition")
            )
            model, labels, _ = load_model_artifact()
            class_to_id = {v: int(k) for k, v in labels.items()}
            target_idx = class_to_id.get(pred_class, 0)
            xai_res = compute_gradcam(orig_path, model, target_idx)
            possible_overlay.write_bytes(xai_res["overlay_png_bytes"])
            gradcam_path = str(possible_overlay)
        except Exception:
            pass

    case_info = {
        "id": case_id,
        "patient_id": detail["case"].get("patient_id"),
        "created_at": detail["case"].get("created_at"),
        "prediction": detail.get("latest_prediction"),
        "quality_assessment": detail["images"][0].get("quality") if detail.get("images") else {},
        "intake": detail.get("intake"),
        "consult": detail.get("consults")[0] if detail.get("consults") else None,
    }

    pdf_bytes = generate_case_pdf(
        case_info,
        original_image_path=orig_path,
        gradcam_image_path=gradcam_path,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=dermai_analysis_report_case_{case_id}.pdf"},
    )


@app.get("/cases/export/csv")
def export_all_cases_csv(
    user=Depends(get_current_user),
):
    """Export all accessible patient cases in CSV format."""
    cases_data = list_user_cases(user=user)
    cases_formatted = []
    for c in cases_data.get("cases", []):
        cases_formatted.append({
            "id": c.get("id"),
            "patient_id": c.get("patient_id"),
            "created_at": c.get("created_at"),
            "prediction": {
                "predicted_condition": c.get("predicted_class"),
                "confidence_percent": c.get("confidence"),
                "top_predictions": (
                    [{"condition": c.get("predicted_class"), "confidence_pct": f"{c.get('confidence')}%"}]
                    if c.get("predicted_class")
                    else []
                ),
            },
            "quality_assessment": {"status": c.get("quality_status")},
            "filename": c.get("original_filename"),
        })
    csv_str = generate_cases_csv(cases_formatted)
    return Response(
        content=csv_str,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=dermai_all_cases.csv"},
    )


@app.post("/cases/{case_id}/assess-quality")
def assess_case_quality(
    case_id: int,
    user=Depends(get_current_user),
):
    """Performs non-destructive technical image quality assessment on the case's image."""
    with connect_db() as conn:
        case = conn.execute(
            "SELECT case_id FROM cases WHERE case_id = ? AND user_id = ?",
            (case_id, user["user_id"]),
        ).fetchone()

        if case is None:
            raise HTTPException(status_code=404, detail="Case not found")

        image_row = conn.execute(
            "SELECT storage_path FROM uploaded_images WHERE case_id = ? ORDER BY image_id DESC LIMIT 1",
            (case_id,),
        ).fetchone()

    if image_row is None:
        raise HTTPException(status_code=404, detail="No image found for this case")

    image_path = BASE_DIR / image_row["storage_path"]
    if not image_path.is_file():
        raise HTTPException(status_code=404, detail="Stored image file not found")

    return assess_image_quality(str(image_path))


@app.post("/cases/{case_id}/predict")
def predict_skin_disease(
    case_id: int,
    force: bool = Query(
        False,
        description="Force prediction even if technical quality is poor or sub-optimal",
    ),
    user=Depends(get_current_user),
):
    # Confirm case ownership
    with connect_db() as conn:
        case = conn.execute(
            """
            SELECT case_id
            FROM cases
            WHERE case_id = ? AND user_id = ?
            """,
            (case_id, user["user_id"]),
        ).fetchone()

        if case is None:
            raise HTTPException(
                status_code=404,
                detail="Case not found",
            )

        image_row = conn.execute(
            """
            SELECT storage_path
            FROM uploaded_images
            WHERE case_id = ?
            ORDER BY image_id DESC
            LIMIT 1
            """,
            (case_id,),
        ).fetchone()

    if image_row is None:
        raise HTTPException(
            status_code=404,
            detail="No image found for this case",
        )

    image_path = BASE_DIR / image_row["storage_path"]

    if not image_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Stored image file not found",
        )

    # Technical quality assessment
    quality = assess_image_quality(str(image_path))
    if quality["status"] in {"poor_quality", "invalid"} and not force:
        raise HTTPException(
            status_code=422,
            detail={
                "error": "image_quality_too_low",
                "quality": quality,
            },
        )

    # Run reusable preprocessing + EfficientNetB0 inference module
    try:
        inf_result = predict_image(
            str(image_path),
            top_n=3,
            model=skin_model,
            class_labels=CLASS_LABELS,
        )
    except InferenceInputError:
        raise HTTPException(
            status_code=400,
            detail="Could not read the stored image",
        )
    except InferenceExecutionError as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )

    predicted_class = inf_result["predicted_class"]
    confidence = inf_result["confidence"]
    class_probs = inf_result["class_probabilities"]
    top_predictions = inf_result["top_predictions"]
    predicted_at = inf_result["predicted_at"]

    # Save model version and prediction to database
    with connect_db() as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO model_versions
                (version_name, model_path)
            VALUES (?, ?)
            """,
            (MODEL_VERSION, str(MODEL_PATH)),
        )

        model_row = conn.execute(
            """
            SELECT model_id
            FROM model_versions
            WHERE version_name = ?
            """,
            (MODEL_VERSION,),
        ).fetchone()

        if model_row is None:
            raise HTTPException(
                status_code=500,
                detail="Could not register the model version",
            )

        conn.execute(
            """
            INSERT INTO prediction_history
                (case_id, model_id, predicted_class, confidence, probabilities_json)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                case_id,
                model_row["model_id"],
                predicted_class,
                confidence,
                json.dumps(class_probs),
            ),
        )

        conn.execute(
            """
            UPDATE cases
            SET status = ?
            WHERE case_id = ? AND user_id = ?
            """,
            ("predicted", case_id, user["user_id"]),
        )

    return {
        "case_id": case_id,
        "inference_status": inf_result["inference_status"],
        "model_version": MODEL_VERSION,
        "predicted_at": predicted_at,
        "predicted_class": predicted_class,
        "confidence": inf_result["confidence_percent"],
        "confidence_percent": inf_result["confidence_percent"],
        "top_predictions": top_predictions,
        "class_probabilities": class_probs,
        "prediction_reliability": inf_result["prediction_reliability"],
        "disease_info": DISEASE_METADATA.get(predicted_class),
        "image_quality": quality,
        "disclaimer": (
            "Experimental educational prediction only; severity, stage, and urgency cannot be determined "
            "from the dataset. Consult a dermatologist for any clinical concern."
        ),
    }


def _rgb_array_to_base64_png(arr: np.ndarray) -> str:
    buf = io.BytesIO()
    Image.fromarray(arr.astype(np.uint8)).save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


@app.get("/cases/{case_id}/gradcam")
def get_case_gradcam(
    case_id: int,
    user=Depends(get_current_user),
):
    """Generate live Grad-CAM visual saliency overlay for an owned case image."""
    with connect_db() as conn:
        case = conn.execute(
            "SELECT case_id FROM cases WHERE case_id = ? AND user_id = ?",
            (case_id, user["user_id"]),
        ).fetchone()
        if case is None:
            raise HTTPException(status_code=404, detail="Case not found")

        image_row = conn.execute(
            "SELECT storage_path FROM uploaded_images WHERE case_id = ? ORDER BY image_id DESC LIMIT 1",
            (case_id,),
        ).fetchone()

    if image_row is None:
        raise HTTPException(status_code=404, detail="No image found for this case")

    image_path = BASE_DIR / image_row["storage_path"]
    if not image_path.is_file():
        raise HTTPException(status_code=404, detail="Stored image file not found")

    try:
        gcam = compute_gradcam(str(image_path), model=skin_model, class_labels=CLASS_LABELS)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Grad-CAM generation failed: {exc}")

    return {
        "case_id": case_id,
        "model_version": MODEL_VERSION,
        "target_layer": gcam["target_layer"],
        "predicted_class": gcam["predicted_class"],
        "confidence_percent": gcam["confidence_percent"],
        "is_blank_cam": gcam["is_blank_cam"],
        "activation_region": gcam["activation_region"],
        "original_base64": _rgb_array_to_base64_png(gcam["original_rgb"]),
        "overlay_base64": _rgb_array_to_base64_png(gcam["overlay_rgb"]),
        "heatmap_base64": _rgb_array_to_base64_png(gcam["heatmap_rgb"]),
        "disclaimer": (
            "Exploratory Grad-CAM spatial saliency visualization only; "
            "not lesion segmentation or clinical diagnostic proof."
        ),
    }


@app.put("/cases/{case_id}/intake")
def upsert_case_intake(
    case_id: int,
    payload: CaseIntakeRequest,
    user=Depends(get_current_user),
):
    """Save or update patient/lesion intake questionnaire for an owned case."""
    with connect_db() as conn:
        case = conn.execute(
            "SELECT case_id FROM cases WHERE case_id = ? AND user_id = ?",
            (case_id, user["user_id"]),
        ).fetchone()
        if case is None:
            raise HTTPException(status_code=404, detail="Case not found")

        conn.execute(
            """
            INSERT INTO case_intake (
                case_id, reason_for_visit, skin_type, anatomical_region,
                symptoms_json, medical_history, sun_exposure, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(case_id) DO UPDATE SET
                reason_for_visit = excluded.reason_for_visit,
                skin_type = excluded.skin_type,
                anatomical_region = excluded.anatomical_region,
                symptoms_json = excluded.symptoms_json,
                medical_history = excluded.medical_history,
                sun_exposure = excluded.sun_exposure,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                case_id,
                payload.reason_for_visit.strip(),
                payload.skin_type.strip(),
                payload.anatomical_region.strip(),
                json.dumps(payload.symptoms),
                payload.medical_history.strip(),
                payload.sun_exposure.strip(),
            ),
        )

    return {"case_id": case_id, "status": "saved", "message": "Patient intake saved"}


@app.post("/cases/{case_id}/consult", status_code=201)
def add_case_consult(
    case_id: int,
    payload: CaseConsultRequest,
    user=Depends(get_current_user),
):
    """Record a Tele-Derm clinical consultation note and recommendation for an owned case."""
    if not payload.recommendation.strip():
        raise HTTPException(status_code=400, detail="Recommendation is required")

    with connect_db() as conn:
        case = conn.execute(
            "SELECT case_id FROM cases WHERE case_id = ? AND user_id = ?",
            (case_id, user["user_id"]),
        ).fetchone()
        if case is None:
            raise HTTPException(status_code=404, detail="Case not found")

        cur = conn.execute(
            """
            INSERT INTO case_consults (
                case_id, user_id, clinical_impression, recommendation, follow_up_interval, notes
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                case_id,
                user["user_id"],
                payload.clinical_impression.strip(),
                payload.recommendation.strip(),
                payload.follow_up_interval.strip(),
                payload.notes.strip(),
            ),
        )
        consult_id = cur.lastrowid

    return {
        "consult_id": consult_id,
        "case_id": case_id,
        "recommendation": payload.recommendation.strip(),
        "message": "Consultation recorded",
    }


def _read_json_if_exists(path: Path):
    if path.is_file():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
    return None


@app.get("/analytics/system")
def get_system_analytics(user=Depends(get_current_user)):
    """Aggregate non-PII system telemetry, model comparison, and calibration benchmarks. Restricted to Admin."""
    if user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin authorization required to access system telemetry.",
        )
    with connect_db() as conn:
        total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        total_cases = conn.execute("SELECT COUNT(*) FROM cases").fetchone()[0]
        predicted_cases = conn.execute("SELECT COUNT(*) FROM cases WHERE status = 'predicted'").fetchone()[0]
        total_predictions = conn.execute("SELECT COUNT(*) FROM prediction_history").fetchone()[0]
        class_rows = conn.execute(
            "SELECT predicted_class, COUNT(*) as cnt FROM prediction_history GROUP BY predicted_class"
        ).fetchall()
        model_rows = conn.execute(
            "SELECT model_id, version_name, created_at FROM model_versions ORDER BY model_id DESC"
        ).fetchall()

    reports_dir = BASE_DIR / "reports"
    return {
        "database_telemetry": {
            "total_users": total_users,
            "total_cases": total_cases,
            "predicted_cases": predicted_cases,
            "pending_cases": total_cases - predicted_cases,
            "total_predictions": total_predictions,
            "prediction_class_counts": {r["predicted_class"]: r["cnt"] for r in class_rows},
            "registered_models": [dict(m) for m in model_rows],
        },
        "eda_summary": _read_json_if_exists(reports_dir / "eda_summary.json"),
        "calibration_and_test": _read_json_if_exists(reports_dir / "evaluation_and_calibration.json"),
        "advanced_models": _read_json_if_exists(reports_dir / "advanced_models" / "advanced_model_comparison.json"),
        "gradcam_audit": _read_json_if_exists(reports_dir / "gradcam" / "gradcam_results.json"),
    }