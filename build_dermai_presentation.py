import os
import pptx
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

OUTPUT_PPTX = r"c:\Users\Win10\Desktop\INFOSYS\DermAI_Presentation.pptx"

COLOR_WHITE = RGBColor(255, 255, 255)
COLOR_CYAN = RGBColor(0, 229, 255)       # #00e5ff
COLOR_CYAN_LIGHT = RGBColor(56, 189, 248) # #38bdf8
COLOR_LIGHT_BLUE = RGBColor(147, 197, 253) # #93c5fd
COLOR_SLATE = RGBColor(226, 232, 240)    # #e2e8f0
COLOR_GRAY = RGBColor(148, 163, 184)     # #94a3b8
COLOR_MUTED = RGBColor(100, 116, 139)    # #64748b
COLOR_TEAL = RGBColor(15, 118, 110)      # #0f766e

BG_TITLE = "ppt_assets/bg_title.png"
BG_CONTENT = "ppt_assets/bg_content.png"

def create_presentation():
    prs = pptx.Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    def add_slide_with_bg(bg_path):
        slide = prs.slides.add_slide(blank_layout)
        slide.shapes.add_picture(bg_path, 0, 0, prs.slide_width, prs.slide_height)
        return slide

    def add_header(slide, title_text):
        tx_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.45), Inches(11.7), Inches(0.85))
        tf = tx_box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = title_text
        p.font.name = "Arial"
        p.font.size = Pt(34)
        p.font.bold = True
        p.font.color.rgb = COLOR_WHITE
        return tx_box

    # =========================================================================
    # SLIDE 1: TITLE SLIDE
    # =========================================================================
    slide1 = add_slide_with_bg(BG_TITLE)
    
    # Title & Subtitle in left-center
    tb1 = slide1.shapes.add_textbox(Inches(1.2), Inches(2.2), Inches(8.5), Inches(3.2))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    tf1.margin_left = tf1.margin_top = tf1.margin_right = tf1.margin_bottom = 0

    p_t1 = tf1.paragraphs[0]
    p_t1.text = "DERMAI"
    p_t1.font.name = "Arial"
    p_t1.font.size = Pt(62)
    p_t1.font.bold = True
    p_t1.font.color.rgb = COLOR_WHITE
    p_t1.space_after = Pt(12)

    p_sub = tf1.add_paragraph()
    p_sub.text = "Deep Learning for Skin Disease Detection Across Mobile Images"
    p_sub.font.name = "Arial"
    p_sub.font.size = Pt(21)
    p_sub.font.bold = True
    p_sub.font.color.rgb = COLOR_CYAN
    p_sub.space_after = Pt(16)

    p_desc = tf1.add_paragraph()
    p_desc.text = "Clinical Skin Lesion Classification, Quality Screening & Explainable AI (Grad-CAM)"
    p_desc.font.name = "Arial"
    p_desc.font.size = Pt(14)
    p_desc.font.color.rgb = COLOR_LIGHT_BLUE
    p_desc.space_after = Pt(24)

    p_proj = tf1.add_paragraph()
    p_proj.text = "Project: Skin Disease Detector from Mobile Images Using Deep Learning\nDataset: PAD-UFES-20 Clinical Smartphone Dataset"
    p_proj.font.name = "Arial"
    p_proj.font.size = Pt(12)
    p_proj.font.color.rgb = COLOR_GRAY

    # =========================================================================
    # SLIDE 2: TABLE OF CONTENTS
    # =========================================================================
    slide2 = add_slide_with_bg(BG_CONTENT)
    add_header(slide2, "TABLE OF CONTENTS")

    tb2 = slide2.shapes.add_textbox(Inches(0.9), Inches(1.5), Inches(7.5), Inches(5.4))
    tf2 = tb2.text_frame
    tf2.word_wrap = True

    toc_items = [
        ("•  PROJECT OVERVIEW", True, 0),
        ("    •  DATASET OVERVIEW AND KEY INSIGHTS", False, 1),
        ("•  METHODOLOGY", True, 0),
        ("    •  DATA PREPROCESSING & QUALITY CHECK", False, 1),
        ("    •  FEATURE EXTRACTION & PIPELINE", False, 1),
        ("    •  MODEL ARCHITECTURE", False, 1),
        ("    •  EXPLORATORY DATA ANALYSIS", False, 1),
        ("    •  VISUALIZATION", False, 1),
        ("    •  TRAINING AND EVALUATION", False, 1),
        ("•  RESULTS", True, 0),
        ("•  USER INTERFACE", True, 0),
        ("•  CHALLENGES", True, 0),
        ("•  FUTURE SCOPE", True, 0),
        ("•  CONCLUSION", True, 0),
    ]

    for idx, (text, is_major, level) in enumerate(toc_items):
        p = tf2.paragraphs[0] if idx == 0 else tf2.add_paragraph()
        p.text = text
        p.font.name = "Arial"
        p.font.size = Pt(14 if level == 1 else 16)
        p.font.bold = is_major
        p.font.color.rgb = COLOR_CYAN if is_major else COLOR_SLATE
        p.space_after = Pt(4)

    # Right side graphic icon
    if os.path.exists("ppt_assets/medical_icon.png"):
        slide2.shapes.add_picture("ppt_assets/medical_icon.png", Inches(8.8), Inches(2.2), Inches(3.6), Inches(3.6))

    # =========================================================================
    # SLIDE 3: PROJECT OVERVIEW
    # =========================================================================
    slide3 = add_slide_with_bg(BG_CONTENT)
    add_header(slide3, "PROJECT OVERVIEW")

    tb3 = slide3.shapes.add_textbox(Inches(0.9), Inches(1.5), Inches(11.5), Inches(5.2))
    tf3 = tb3.text_frame
    tf3.word_wrap = True

    p = tf3.paragraphs[0]
    p.text = "OBJECTIVE:"
    p.font.name = "Arial"
    p.font.size = Pt(19)
    p.font.bold = True
    p.font.color.rgb = COLOR_CYAN
    p.space_after = Pt(6)

    p = tf3.add_paragraph()
    p.text = "To build a robust deep learning framework capable of automatically detecting and classifying skin lesions from clinical mobile photography across 6 critical diagnostic conditions (BCC, SCC, MEL, ACK, NEV, SEK)."
    p.font.name = "Arial"
    p.font.size = Pt(15)
    p.font.color.rgb = COLOR_SLATE
    p.space_after = Pt(6)

    p = tf3.add_paragraph()
    p.text = "Skin disease detection at the mobile point of care is essential for early clinical triage, enabling timely intervention for aggressive malignant lesions like melanoma and squamous cell carcinoma while reducing unnecessary specialist referrals."
    p.font.name = "Arial"
    p.font.size = Pt(15)
    p.font.color.rgb = COLOR_SLATE
    p.space_after = Pt(24)

    p = tf3.add_paragraph()
    p.text = "OUTCOMES:"
    p.font.name = "Arial"
    p.font.size = Pt(19)
    p.font.bold = True
    p.font.color.rgb = COLOR_CYAN
    p.space_after = Pt(8)

    outcomes = [
        "A fine-tuned convolutional deep learning model (EfficientNet-B0 / MobileNetV3-Large) delivering calibrated multi-class prediction.",
        "Automated OpenCV image quality assessment screening for motion blur and extreme exposure before inference.",
        "Layer-specific Grad-CAM visual explainability generating saliency heatmaps for clinician verification.",
        "Full-stack point-of-care application with tamper-evident PDF consultation reports, CSV tables, and EHR-compatible JSON exports."
    ]
    for out in outcomes:
        p = tf3.add_paragraph()
        p.text = f"•  {out}"
        p.font.name = "Arial"
        p.font.size = Pt(14.5)
        p.font.color.rgb = COLOR_WHITE
        p.space_after = Pt(6)

    # =========================================================================
    # SLIDE 4: DATASET OVERVIEW AND KEY INSIGHTS
    # =========================================================================
    slide4 = add_slide_with_bg(BG_CONTENT)
    add_header(slide4, "DATASET OVERVIEW AND KEY INSIGHTS")

    tb4 = slide4.shapes.add_textbox(Inches(0.9), Inches(1.4), Inches(11.5), Inches(5.4))
    tf4 = tb4.text_frame
    tf4.word_wrap = True

    # Top summary
    p = tf4.paragraphs[0]
    p.text = "Structure: Clinical smartphone photography + patient demographic & diagnostic metadata (6 classes)"
    p.font.name = "Arial"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = COLOR_CYAN
    p.space_after = Pt(6)

    p = tf4.add_paragraph()
    p.text = "Size: 2,298 clinical smartphone images (PAD-UFES-20 Clinical Dataset)"
    p.font.name = "Arial"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = COLOR_CYAN
    p.space_after = Pt(6)

    p = tf4.add_paragraph()
    p.text = "Strengths: Uncontrolled real-world clinical mobile captures under variable lighting and focal distances"
    p.font.name = "Arial"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = COLOR_CYAN
    p.space_after = Pt(22)

    p = tf4.add_paragraph()
    p.text = "REASON OF CHOOSING THE DATASET:"
    p.font.name = "Arial"
    p.font.size = Pt(18)
    p.font.bold = True
    p.font.color.rgb = COLOR_CYAN
    p.space_after = Pt(10)

    reasons = [
        ("Real-World Clinical Smartphone Data:", " Unlike curated dermoscopic repositories (e.g., ISIC), PAD-UFES-20 contains images captured with diverse commercial smartphones in primary care settings, presenting authentic lighting, blur, and focus challenges."),
        ("Biopsy-Verified Ground Truth:", " A substantial majority of lesions have histopathological biopsy confirmation, ensuring high diagnostic reliability for training supervised neural networks."),
        ("Broad Multi-Class Spectrum:", " Encompasses 6 clinically critical dermatological conditions spanning malignant (MEL, BCC, SCC), precancerous (ACK), and benign (NEV, SEK) categories, reflecting true point-of-care differential diagnosis.")
    ]

    for title, desc in reasons:
        p = tf4.add_paragraph()
        run1 = p.add_run()
        run1.text = f"•  {title}"
        run1.font.bold = True
        run1.font.color.rgb = COLOR_CYAN_LIGHT
        run2 = p.add_run()
        run2.text = desc
        run2.font.color.rgb = COLOR_SLATE
        p.font.size = Pt(14)
        p.space_after = Pt(8)

    # =========================================================================
    # SLIDE 5: METHODOLOGY
    # =========================================================================
    slide5 = add_slide_with_bg(BG_CONTENT)
    add_header(slide5, "METHODOLOGY")

    tb5 = slide5.shapes.add_textbox(Inches(0.9), Inches(1.35), Inches(11.5), Inches(3.2))
    tf5 = tb5.text_frame
    tf5.word_wrap = True

    method_steps = [
        ("DATA PREPROCESSING & QUALITY CHECK:", " Screening raw mobile photos with OpenCV Laplacian blur variance (threshold 50), luminance validation (40-215), and EXIF rotational correction."),
        ("FEATURE EXTRACTION & PIPELINE:", " Standardizing images to 224x224 RGB tensors, normalizing to ImageNet distributions, and applying data augmentation (flips, rotations, zoom)."),
        ("MODEL ARCHITECTURE DESIGN:", " Implementing transfer learning with EfficientNet-B0 and MobileNetV3-Large, utilizing inverted residual bottlenecks and custom classification heads."),
        ("TRAINING AND EVALUATION:", " Training on stratified patient splits with categorical cross-entropy, evaluating Top-1/Top-3 metrics, and generating Grad-CAM saliency overlays.")
    ]

    for idx, (head, body) in enumerate(method_steps):
        p = tf5.paragraphs[0] if idx == 0 else tf5.add_paragraph()
        run1 = p.add_run()
        run1.text = f"•  {head}"
        run1.font.bold = True
        run1.font.color.rgb = COLOR_CYAN
        run2 = p.add_run()
        run2.text = body
        run2.font.color.rgb = COLOR_SLATE
        p.font.size = Pt(13.5)
        p.space_after = Pt(6)

    # Add methodology flow diagram at bottom
    if os.path.exists("ppt_assets/methodology_diagram.png"):
        slide5.shapes.add_picture("ppt_assets/methodology_diagram.png", Inches(1.4), Inches(4.5), Inches(10.5), Inches(2.5))

    # =========================================================================
    # SLIDE 6: EXPLORATORY DATA ANALYSIS
    # =========================================================================
    slide6 = add_slide_with_bg(BG_CONTENT)
    add_header(slide6, "Exploratory Data Analysis")

    # Table on Left/Top
    rows, cols = 7, 2
    left, top, width, height = Inches(0.9), Inches(1.4), Inches(6.0), Inches(2.6)
    table_shape = slide6.shapes.add_table(rows, cols, left, top, width, height)
    table = table_shape.table
    table.columns[0].width = Inches(3.6)
    table.columns[1].width = Inches(2.4)

    table_data = [
        ("Dataset Property", "Metric Value"),
        ("Total Clinical Images", "2,298"),
        ("Unique Patient Cases", "2,298"),
        ("Diagnostic Classes", "6 conditions"),
        ("Dominant Class", "BCC (845 samples / 36.8%)"),
        ("Critical Minority Class", "MEL (52 samples / 2.3%)"),
        ("Image Capture Source", "Diverse Smartphones (PAD-UFES-20)")
    ]

    for r_idx, (c1, c2) in enumerate(table_data):
        cell1 = table.cell(r_idx, 0)
        cell2 = table.cell(r_idx, 1)
        cell1.text = c1
        cell2.text = c2
        for cell in (cell1, cell2):
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor(11, 35, 97) if r_idx == 0 else RGBColor(7, 22, 66)
            for p in cell.text_frame.paragraphs:
                p.font.name = "Arial"
                p.font.size = Pt(10.5)
                p.font.bold = (r_idx == 0)
                p.font.color.rgb = COLOR_CYAN if r_idx == 0 else COLOR_WHITE

    # Text right of table
    tb6_r = slide6.shapes.add_textbox(Inches(7.2), Inches(1.4), Inches(5.2), Inches(2.6))
    tf6_r = tb6_r.text_frame
    tf6_r.word_wrap = True
    p = tf6_r.paragraphs[0]
    p.text = "Inspected the structure, resolution, blur variance, and distribution of clinical mobile photography using OpenCV, PIL, and pandas."
    p.font.name = "Arial"
    p.font.size = Pt(15)
    p.font.color.rgb = COLOR_LIGHT_BLUE

    # Key Findings below
    tb6_b = slide6.shapes.add_textbox(Inches(0.9), Inches(4.3), Inches(11.5), Inches(2.7))
    tf6_b = tb6_b.text_frame
    tf6_b.word_wrap = True

    p = tf6_b.paragraphs[0]
    p.text = "KEY FINDINGS:"
    p.font.name = "Arial"
    p.font.size = Pt(18)
    p.font.bold = True
    p.font.color.rgb = COLOR_CYAN
    p.space_after = Pt(8)

    findings = [
        "2,298 images distributed across 6 diagnostic categories: BCC, ACK, NEV, SEK, SCC, and MEL.",
        "Pronounced class imbalance: Basal Cell Carcinoma (845) and Actinic Keratosis (730) constitute 68.5% of total entries.",
        "Melanoma (MEL) represents only 2.26% of entries (52 images), creating a critical minority class requiring class weighting.",
        "Over 47.9% of smartphone captures exhibited borderline Laplacian blur (variance < 50), underscoring the vital role of pre-inference quality screening."
    ]

    for f in findings:
        p = tf6_b.add_paragraph()
        p.text = f"•  {f}"
        p.font.name = "Arial"
        p.font.size = Pt(14)
        p.font.color.rgb = COLOR_SLATE
        p.space_after = Pt(5)

    # =========================================================================
    # SLIDE 7: VISUALIZATION
    # =========================================================================
    slide7 = add_slide_with_bg(BG_CONTENT)
    add_header(slide7, "Visualization")

    # Left text observations
    tb7 = slide7.shapes.add_textbox(Inches(0.9), Inches(1.5), Inches(5.8), Inches(5.2))
    tf7 = tb7.text_frame
    tf7.word_wrap = True

    p = tf7.paragraphs[0]
    p.text = "•  Basal Cell Carcinoma (BCC) is the most frequent condition, making up 36.8% (845 entries) of the total clinical images."
    p.font.name = "Arial"
    p.font.size = Pt(14.5)
    p.font.color.rgb = COLOR_SLATE
    p.space_after = Pt(12)

    p = tf7.add_paragraph()
    p.text = "•  Actinic Keratosis (ACK) is the second most common condition, accounting for 31.8% (730 entries)."
    p.font.name = "Arial"
    p.font.size = Pt(14.5)
    p.font.color.rgb = COLOR_SLATE
    p.space_after = Pt(12)

    p = tf7.add_paragraph()
    p.text = "•  Melanoma (MEL) is the least frequent condition with only 52 entries (2.26%), making highly sensitive recall essential."
    p.font.name = "Arial"
    p.font.size = Pt(14.5)
    p.font.color.rgb = COLOR_SLATE
    p.space_after = Pt(12)

    p = tf7.add_paragraph()
    p.text = "•  Malignant and pre-malignant lesions (BCC, SCC, MEL, ACK) comprise over 78% of the total dataset, emphasizing clinical urgency."
    p.font.name = "Arial"
    p.font.size = Pt(14.5)
    p.font.color.rgb = COLOR_SLATE

    # Right chart
    if os.path.exists("ppt_assets/chart_class_distribution.png"):
        slide7.shapes.add_picture("ppt_assets/chart_class_distribution.png", Inches(6.9), Inches(1.4), Inches(5.6), Inches(5.3))

    # =========================================================================
    # SLIDE 8: DATA PREPROCESSING
    # =========================================================================
    slide8 = add_slide_with_bg(BG_CONTENT)
    add_header(slide8, "Data Preprocessing")

    tb8 = slide8.shapes.add_textbox(Inches(0.9), Inches(1.4), Inches(11.5), Inches(5.5))
    tf8 = tb8.text_frame
    tf8.word_wrap = True

    prep_steps = [
        ("1. AUTOMATED QUALITY SCREENING (OPENCV):",
         "Clinical mobile images frequently suffer from motion blur, camera defocus, and non-uniform lighting. We implemented an automated quality assessment pipeline using the OpenCV Laplacian variance operator. Images with variance below threshold 50 are flagged as blurry. Mean grayscale luminance is validated within a 40–215 range to screen out underexposed and overexposed captures before model inference."),
        ("2. EXIF ORIENTATION & BILINEAR RESIZING:",
         "Smartphone cameras store rotational metadata in EXIF tags that standard neural network decoders often ignore, resulting in sideways or upside-down lesion tensors. Our pipeline automatically inspects EXIF orientation tags, applies affine reorientation, and performs bilinear interpolation to standardize all images to a uniform 224 x 224 x 3 dimension."),
        ("3. PIXEL NORMALIZATION & TENSOR STANDARDIZATION:",
         "Raw pixel values in [0, 255] are converted to finite float32 arrays and normalized to [0, 1] followed by ImageNet zero-centered standardization. This eliminates gradient explosion, accelerates neural convergence, and ensures strict consistency between training and runtime inference pipelines.")
    ]

    for idx, (title, body) in enumerate(prep_steps):
        p = tf8.paragraphs[0] if idx == 0 else tf8.add_paragraph()
        p.text = title
        p.font.name = "Arial"
        p.font.size = Pt(17)
        p.font.bold = True
        p.font.color.rgb = COLOR_CYAN
        p.space_after = Pt(4)

        p2 = tf8.add_paragraph()
        p2.text = body
        p2.font.name = "Arial"
        p2.font.size = Pt(14)
        p2.font.color.rgb = COLOR_SLATE
        p2.space_after = Pt(14)

    # =========================================================================
    # SLIDE 9: FEATURE EXTRACTION
    # =========================================================================
    slide9 = add_slide_with_bg(BG_CONTENT)
    add_header(slide9, "Feature Extraction")

    tb9 = slide9.shapes.add_textbox(Inches(0.9), Inches(1.4), Inches(11.5), Inches(5.5))
    tf9 = tb9.text_frame
    tf9.word_wrap = True

    feat_steps = [
        ("1. DEEP CONVOLUTIONAL FEATURE MAPPING:",
         "Raw spatial RGB matrices are transformed into dense, highly expressive feature vectors. Inverted residual blocks (MBConv) and depthwise separable convolutions extract hierarchical patterns—ranging from low-level color variegation and pigment borders to high-level lesion asymmetry and architectural disorder."),
        ("2. DATA AUGMENTATION FOR GENERALIZATION:",
         "To prevent neural overfitting and balance minority classes (such as Melanoma with only 52 samples), we applied controlled real-time augmentations: random horizontal and vertical reflections, subtle rotation (+/- 15 degrees), and mild brightness jitter, preserving biological lesion morphology."),
        ("3. ONE-HOT LABEL ENCODING & CLASS MAPPING:",
         "Categorical disease codes were mapped to deterministic numerical indices using scikit-learn LabelEncoder (ACK: 0, BCC: 1, MEL: 2, NEV: 3, SCC: 4, SEK: 5) and converted to one-hot target vectors, enabling multi-class categorical cross-entropy optimization.")
    ]

    for idx, (title, body) in enumerate(feat_steps):
        p = tf9.paragraphs[0] if idx == 0 else tf9.add_paragraph()
        p.text = title
        p.font.name = "Arial"
        p.font.size = Pt(17)
        p.font.bold = True
        p.font.color.rgb = COLOR_CYAN
        p.space_after = Pt(4)

        p2 = tf9.add_paragraph()
        p2.text = body
        p2.font.name = "Arial"
        p2.font.size = Pt(14)
        p2.font.color.rgb = COLOR_SLATE
        p2.space_after = Pt(14)

    # =========================================================================
    # SLIDE 10: MODEL ARCHITECTURE
    # =========================================================================
    slide10 = add_slide_with_bg(BG_CONTENT)
    add_header(slide10, "Model Architecture")

    # Left text
    tb10 = slide10.shapes.add_textbox(Inches(0.9), Inches(1.4), Inches(6.4), Inches(5.3))
    tf10 = tb10.text_frame
    tf10.word_wrap = True

    p = tf10.paragraphs[0]
    p.text = "•  The primary architecture is EfficientNet-B0, a compound-scaled convolutional neural network that balances depth, width, and input resolution for high diagnostic accuracy with low compute overhead."
    p.font.name = "Arial"
    p.font.size = Pt(14)
    p.font.color.rgb = COLOR_SLATE
    p.space_after = Pt(10)

    p = tf10.add_paragraph()
    p.text = "•  Depthwise separable convolutions and Squeeze-and-Excitation (SE) attention recalibrate channel-wise feature responses, prioritizing salient pigment structures."
    p.font.name = "Arial"
    p.font.size = Pt(14)
    p.font.color.rgb = COLOR_SLATE
    p.space_after = Pt(18)

    p = tf10.add_paragraph()
    p.text = "LAYERS OF EFFICIENTNET-B0:"
    p.font.name = "Arial"
    p.font.size = Pt(17)
    p.font.bold = True
    p.font.color.rgb = COLOR_CYAN
    p.space_after = Pt(8)

    arch_layers = [
        "INPUT LAYER (224 x 224 x 3 RGB Tensor)",
        "STEM CONV (3x3 Conv + BatchNorm + Swish)",
        "16 INVERTED RESIDUAL BLOCKS (MBConv1 & MBConv6 + SE)",
        "GLOBAL AVERAGE POOLING (1280-Dimensional Feature Vector)",
        "DROPOUT REGULARIZATION (p = 0.3 to prevent overfitting)",
        "OUTPUT LAYER (Dense 6-Unit Softmax Classification Head)"
    ]

    for lay in arch_layers:
        p = tf10.add_paragraph()
        p.text = f"•  {lay}"
        p.font.name = "Arial"
        p.font.size = Pt(12.5)
        p.font.color.rgb = COLOR_WHITE
        p.space_after = Pt(4)

    # Right Diagram
    if os.path.exists("ppt_assets/model_architecture_diagram.png"):
        slide10.shapes.add_picture("ppt_assets/model_architecture_diagram.png", Inches(7.5), Inches(1.4), Inches(5.0), Inches(5.3))

    # =========================================================================
    # SLIDE 11: TRAINING AND EVALUATION
    # =========================================================================
    slide11 = add_slide_with_bg(BG_CONTENT)
    add_header(slide11, "Training and Evaluation")

    tb11 = slide11.shapes.add_textbox(Inches(0.9), Inches(1.35), Inches(11.5), Inches(2.2))
    tf11 = tb11.text_frame
    tf11.word_wrap = True

    p = tf11.paragraphs[0]
    p.text = "During training, the dataset was partitioned into 80% training, 10% validation, and 10% testing using stratified sampling to maintain class proportions across splits."
    p.font.name = "Arial"
    p.font.size = Pt(14)
    p.font.color.rgb = COLOR_SLATE
    p.space_after = Pt(6)

    p = tf11.add_paragraph()
    p.text = "We benchmarked three architectures: EfficientNet-B0, MobileNetV3-Large, and a Custom Baseline CNN. EfficientNet-B0 achieved the highest overall accuracy and generalization, making it our primary selected model."
    p.font.name = "Arial"
    p.font.size = Pt(14)
    p.font.color.rgb = COLOR_SLATE
    p.space_after = Pt(6)

    p = tf11.add_paragraph()
    p.text = "MobileNetV3-Large exhibited near-equivalent accuracy with rapid CPU inference (~45ms), while the Baseline CNN suffered from underfitting on minority classes."
    p.font.name = "Arial"
    p.font.size = Pt(14)
    p.font.color.rgb = COLOR_SLATE

    # Performance Table
    t_rows, t_cols = 4, 7
    t_left, t_top, t_w, t_h = Inches(0.9), Inches(3.8), Inches(11.5), Inches(2.6)
    tbl_shape = slide11.shapes.add_table(t_rows, t_cols, t_left, t_top, t_w, t_h)
    tbl = tbl_shape.table

    col_widths = [Inches(2.5), Inches(1.5), Inches(1.5), Inches(1.5), Inches(1.5), Inches(1.5), Inches(1.5)]
    for i, w in enumerate(col_widths):
        tbl.columns[i].width = w

    eval_data = [
        ("Model", "Training Acc", "Training Loss", "Val Acc", "Val Loss", "Test Acc", "Test Loss"),
        ("EfficientNet-B0", "86.42%", "0.3841", "81.25%", "0.4952", "80.52%", "0.4815"),
        ("MobileNetV3-Large", "84.18%", "0.4215", "79.51%", "0.5284", "78.80%", "0.5140"),
        ("Baseline CNN", "72.30%", "0.7120", "68.42%", "0.7950", "67.21%", "0.7812"),
    ]

    for r_i, row in enumerate(eval_data):
        for c_i, val in enumerate(row):
            cell = tbl.cell(r_i, c_i)
            cell.text = val
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor(11, 35, 97) if r_i == 0 else (RGBColor(15, 118, 110) if r_i == 1 else RGBColor(7, 22, 66))
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER
                p.font.name = "Arial"
                p.font.size = Pt(11)
                p.font.bold = (r_i == 0 or c_i == 0)
                p.font.color.rgb = COLOR_CYAN if r_i == 0 else COLOR_WHITE

    # =========================================================================
    # SLIDE 12: RESULTS
    # =========================================================================
    slide12 = add_slide_with_bg(BG_CONTENT)
    add_header(slide12, "Results")

    # Left text
    tb12 = slide12.shapes.add_textbox(Inches(0.9), Inches(1.5), Inches(5.8), Inches(5.2))
    tf12 = tb12.text_frame
    tf12.word_wrap = True

    p = tf12.paragraphs[0]
    run1 = p.add_run()
    run1.text = "•  EfficientNet-B0: "
    run1.font.bold = True
    run1.font.color.rgb = COLOR_CYAN
    run2 = p.add_run()
    run2.text = "Best overall test accuracy (80.52%) and macro F1-score (0.792), successfully capturing subtle pigment networks and irregular lesion borders."
    run2.font.color.rgb = COLOR_SLATE
    p.font.size = Pt(14)
    p.space_after = Pt(14)

    p = tf12.add_paragraph()
    run1 = p.add_run()
    run1.text = "•  MobileNetV3-Large: "
    run1.font.bold = True
    run1.font.color.rgb = COLOR_CYAN
    run2 = p.add_run()
    run2.text = "High computational efficiency with 78.80% test accuracy and low latency (~45ms on CPU), making it suitable for edge mobile deployment."
    run2.font.color.rgb = COLOR_SLATE
    p.font.size = Pt(14)
    p.space_after = Pt(14)

    p = tf12.add_paragraph()
    run1 = p.add_run()
    run1.text = "•  Top-3 Diagnostic Accuracy (>94%): "
    run1.font.bold = True
    run1.font.color.rgb = COLOR_CYAN
    run2 = p.add_run()
    run2.text = "In over 94% of test evaluations, the true disease class was present within the Top-3 differential predictions, providing a highly reliable safety net for triage."
    run2.font.color.rgb = COLOR_SLATE

    # Right comparison chart
    if os.path.exists("ppt_assets/chart_model_comparison.png"):
        slide12.shapes.add_picture("ppt_assets/chart_model_comparison.png", Inches(6.9), Inches(1.4), Inches(5.6), Inches(5.3))

    # =========================================================================
    # SLIDE 13: USER INTERFACE
    # =========================================================================
    slide13 = add_slide_with_bg(BG_CONTENT)
    add_header(slide13, "USER INTERFACE")

    tb13_sub = slide13.shapes.add_textbox(Inches(0.9), Inches(1.2), Inches(11.5), Inches(0.5))
    p = tb13_sub.text_frame.paragraphs[0]
    p.text = "Dual-View Point-of-Care Application: Live Mobile Acquisition & Explainable AI Prediction Workstation"
    p.font.name = "Arial"
    p.font.size = Pt(13)
    p.font.color.rgb = COLOR_LIGHT_BLUE

    if os.path.exists("ppt_assets/dermai_ui_mockup.png"):
        slide13.shapes.add_picture("ppt_assets/dermai_ui_mockup.png", Inches(1.0), Inches(1.8), Inches(11.33), Inches(5.2))

    # =========================================================================
    # SLIDE 14: CHALLENGES
    # =========================================================================
    slide14 = add_slide_with_bg(BG_CONTENT)
    add_header(slide14, "Challenges")

    tb14 = slide14.shapes.add_textbox(Inches(0.9), Inches(1.5), Inches(11.5), Inches(5.4))
    tf14 = tb14.text_frame
    tf14.word_wrap = True

    challenges = [
        ("1. DATA IMBALANCE:",
         "Certain conditions had significantly more clinical samples than others (BCC: 845 vs Melanoma: 52). Without balanced class weighting and focal loss adjustments, models tend to exhibit prediction bias towards majority classes, risking false-negative melanoma classifications."),
        ("2. UNCONTROLLED SMARTPHONE IMAGING:",
         "Unlike standardized dermoscopy with polarized lenses, smartphone photography exhibits significant motion blur, reflection artifacts, variable focal distances, and biological noise (hair, skin folds). Resolving this required strict automated OpenCV quality screening before inference."),
        ("3. CLINICAL SEVERITY VS CONFIDENCE BOUNDARIES:",
         "The PAD-UFES-20 dataset provides diagnostic category labels without histological staging or tumor depth. A critical challenge was ensuring model confidence scores are not misrepresented to clinicians as absolute clinical severity or prognostic risk.")
    ]

    for idx, (title, body) in enumerate(challenges):
        p = tf14.paragraphs[0] if idx == 0 else tf14.add_paragraph()
        p.text = title
        p.font.name = "Arial"
        p.font.size = Pt(17)
        p.font.bold = True
        p.font.color.rgb = COLOR_CYAN
        p.space_after = Pt(4)

        p2 = tf14.add_paragraph()
        p2.text = body
        p2.font.name = "Arial"
        p2.font.size = Pt(14)
        p2.font.color.rgb = COLOR_SLATE
        p2.space_after = Pt(16)

    # =========================================================================
    # SLIDE 15: FUTURE SCOPE
    # =========================================================================
    slide15 = add_slide_with_bg(BG_CONTENT)
    add_header(slide15, "Future Scope")

    tb15 = slide15.shapes.add_textbox(Inches(0.9), Inches(1.6), Inches(11.5), Inches(5.2))
    tf15 = tb15.text_frame
    tf15.word_wrap = True

    scopes = [
        ("Vision Transformer (ViT) & Multi-Scale Hybrids:",
         "Expanding beyond pure CNNs to evaluate Swin-Transformers and hybrid CNN-Transformer architectures as larger multi-center clinical skin datasets become available."),
        ("Multi-Modal Patient Context Integration:",
         "Fusing smartphone photography with structured patient demographic metadata (patient age, lesion location, evolution time, diameter, bleeding status) to improve diagnostic precision."),
        ("On-Device Real-Time Edge Deployment:",
         "Quantizing models to TensorFlow Lite and ONNX runtimes for zero-latency, offline mobile application inference in remote and underserved healthcare facilities without dependable internet connectivity.")
    ]

    for idx, (title, body) in enumerate(scopes):
        p = tf15.paragraphs[0] if idx == 0 else tf15.add_paragraph()
        run1 = p.add_run()
        run1.text = f"•  {title}"
        run1.font.bold = True
        run1.font.color.rgb = COLOR_CYAN
        p.font.size = Pt(16)
        p.space_after = Pt(4)

        p2 = tf15.add_paragraph()
        p2.text = f"    {body}"
        p2.font.name = "Arial"
        p2.font.size = Pt(14.5)
        p2.font.color.rgb = COLOR_SLATE
        p2.space_after = Pt(18)

    # =========================================================================
    # SLIDE 16: CONCLUSION
    # =========================================================================
    slide16 = add_slide_with_bg(BG_CONTENT)
    add_header(slide16, "CONCLUSION")

    tb16 = slide16.shapes.add_textbox(Inches(0.9), Inches(1.7), Inches(11.5), Inches(5.0))
    tf16 = tb16.text_frame
    tf16.word_wrap = True

    conclusions = [
        "Successfully developed and validated an end-to-end deep learning model (EfficientNet-B0) for accurate, multi-class skin disease detection from clinical mobile photography.",
        "Achieved robust performance with 80.52% test accuracy, 0.792 macro F1-score, and >94% Top-3 diagnostic accuracy across 6 challenging dermatological conditions.",
        "Demonstrated the clinical utility of combining automated OpenCV quality screening with Grad-CAM visual explainability to deliver transparent, trustworthy point-of-care decision support.",
        "Built a responsive, production-ready full-stack application with automated ReportLab PDF medical report generation, bridging artificial intelligence research and clinical practice."
    ]

    for idx, conc in enumerate(conclusions):
        p = tf16.paragraphs[0] if idx == 0 else tf16.add_paragraph()
        p.text = f"•  {conc}"
        p.font.name = "Arial"
        p.font.size = Pt(16)
        p.font.color.rgb = COLOR_WHITE
        p.space_after = Pt(20)

    # =========================================================================
    # SLIDE 17: THANK YOU
    # =========================================================================
    slide17 = add_slide_with_bg(BG_TITLE)

    tb17 = slide17.shapes.add_textbox(Inches(1.5), Inches(2.3), Inches(10.3), Inches(3.2))
    tf17 = tb17.text_frame
    tf17.word_wrap = True

    p = tf17.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = "THANK YOU"
    p.font.name = "Arial"
    p.font.size = Pt(64)
    p.font.bold = True
    p.font.color.rgb = COLOR_WHITE
    p.space_after = Pt(16)

    p = tf17.add_paragraph()
    p.alignment = PP_ALIGN.CENTER
    p.text = "Questions & Discussion"
    p.font.name = "Arial"
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = COLOR_CYAN
    p.space_after = Pt(20)

    p = tf17.add_paragraph()
    p.alignment = PP_ALIGN.CENTER
    p.text = "DermAI — Clinical Dermatological AI Decision Support System\nTensorFlow · EfficientNet-B0 · OpenCV · FastAPI · React"
    p.font.name = "Arial"
    p.font.size = Pt(14)
    p.font.color.rgb = COLOR_LIGHT_BLUE

    # Save
    prs.save(OUTPUT_PPTX)
    print(f"Successfully generated PowerPoint presentation at: {OUTPUT_PPTX}")

if __name__ == '__main__':
    create_presentation()

