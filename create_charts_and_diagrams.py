import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.makedirs('ppt_assets', exist_ok=True)

# -------------------------------------------------------------
# 1. Methodology Flow Diagram (Slide 5)
# -------------------------------------------------------------
def create_methodology_flow():
    fig, ax = plt.subplots(figsize=(10, 3.2), facecolor='#060f2b')
    ax.set_facecolor('#060f2b')
    ax.axis('off')

    stages = [
        "Data\nPreprocessing",
        "Feature\nExtraction",
        "Model\nArchitecture\nDesign",
        "Training and\nEvaluation"
    ]

    box_w = 0.18
    box_h = 0.65
    gap = 0.06
    start_x = 0.05
    y = 0.18

    for i, title in enumerate(stages):
        x = start_x + i * (box_w + gap)
        # Draw box
        rect = plt.Rectangle((x, y), box_w, box_h, facecolor='#0b2361', edgecolor='#00f2fe', linewidth=2.5, zorder=2)
        ax.add_patch(rect)
        # Text
        ax.text(x + box_w / 2, y + box_h / 2, title, color='#ffffff', fontsize=12, fontweight='bold',
                ha='center', va='center', zorder=3, linespacing=1.2)

        # Draw arrow to next box
        if i < len(stages) - 1:
            ax.annotate('', xy=(x + box_w + gap - 0.005, y + box_h / 2),
                        xytext=(x + box_w + 0.005, y + box_h / 2),
                        arrowprops=dict(facecolor='#00f2fe', edgecolor='#00f2fe', width=3, headwidth=10, headlength=10),
                        zorder=4)

    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    plt.tight_layout()
    plt.savefig('ppt_assets/methodology_diagram.png', dpi=200, facecolor=fig.get_facecolor(), edgecolor='none')
    plt.close()
    print("Created methodology_diagram.png")

# -------------------------------------------------------------
# 2. Class Distribution Bar Chart (Slide 7)
# -------------------------------------------------------------
def create_class_distribution_chart():
    fig, ax = plt.subplots(figsize=(8, 5.2), facecolor='#060f2b')
    ax.set_facecolor('#071642')

    classes = ['BCC\n(Basal Cell)', 'ACK\n(Actinic Ker.)', 'NEV\n(Nevus)', 'SEK\n(Seborrheic)', 'SCC\n(Squamous)', 'MEL\n(Melanoma)']
    counts = [845, 730, 244, 235, 192, 52]
    colors = ['#00e5ff', '#00b0ff', '#38bdf8', '#60a5fa', '#93c5fd', '#ef4444']

    bars = ax.bar(classes, counts, color=colors, width=0.55, edgecolor='#00f2fe', linewidth=1.5, zorder=3)

    # Grid lines
    ax.grid(axis='y', color='#1e3a8a', linestyle='--', alpha=0.6, zorder=1)

    # Value labels
    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 18, f"{int(h)}\n({h/sum(counts)*100:.1f}%)",
                ha='center', va='bottom', color='#ffffff', fontsize=10, fontweight='bold')

    ax.set_ylabel('Image Frequency (PAD-UFES-20)', color='#93c5fd', fontsize=12, fontweight='bold')
    ax.set_title('Skin Lesion Class Distribution (N = 2,298)', color='#00e5ff', fontsize=14, fontweight='bold', pad=20)
    ax.tick_params(colors='#e2e8f0', labelsize=10)
    ax.spines['bottom'].set_color('#00e5ff')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#1e3a8a')
    ax.set_ylim(0, 980)

    plt.tight_layout()
    plt.savefig('ppt_assets/chart_class_distribution.png', dpi=200, facecolor=fig.get_facecolor(), edgecolor='none')
    plt.close()
    print("Created chart_class_distribution.png")

# -------------------------------------------------------------
# 3. Model Architecture Diagram (Slide 10)
# -------------------------------------------------------------
def create_model_architecture_diagram():
    fig, ax = plt.subplots(figsize=(7, 5.2), facecolor='#060f2b')
    ax.set_facecolor('#071642')
    ax.axis('off')

    # Draw Squeeze-and-Excitation / MBConv Block Schematic
    title_box = plt.Rectangle((0.08, 0.88), 0.84, 0.10, facecolor='#0b2361', edgecolor='#00f2fe', linewidth=2)
    ax.add_patch(title_box)
    ax.text(0.5, 0.93, "Inverted Residual Block (MBConv + SE)", color='#00e5ff', fontsize=13, fontweight='bold', ha='center', va='center')

    layers = [
        ("Input Feature Tensor", "224 x 224 x 3 (RGB Input)", "#1e3a8a"),
        ("1x1 Conv (Expansion)", "Expands channel dimension by 6x", "#0284c7"),
        ("3x3 Depthwise Conv", "Spatial filtering with Swish activation", "#0369a1"),
        ("Squeeze-and-Excitation (SE)", "Global pooling + Channel recalibration", "#0f766e"),
        ("1x1 Conv (Projection)", "Linear projection back to bottleneck", "#0284c7"),
        ("Residual Connection", "Element-wise addition (skip connection)", "#1d4ed8"),
        ("Global Average Pooling & Head", "Dropout (0.3) -> Dense Softmax (6 Classes)", "#0f766e")
    ]

    for idx, (name, desc, col) in enumerate(layers):
        y_pos = 0.76 - idx * 0.115
        rect = plt.Rectangle((0.12, y_pos), 0.76, 0.085, facecolor=col, edgecolor='#00f2fe', linewidth=1.5, zorder=2)
        ax.add_patch(rect)
        ax.text(0.5, y_pos + 0.052, name, color='#ffffff', fontsize=10.5, fontweight='bold', ha='center', va='center', zorder=3)
        ax.text(0.5, y_pos + 0.022, desc, color='#94a3b8', fontsize=8.5, ha='center', va='center', zorder=3)

        if idx < len(layers) - 1:
            ax.annotate('', xy=(0.5, y_pos - 0.025), xytext=(0.5, y_pos - 0.005),
                        arrowprops=dict(facecolor='#00e5ff', edgecolor='#00e5ff', width=1.5, headwidth=6, headlength=6),
                        zorder=4)

    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    plt.tight_layout()
    plt.savefig('ppt_assets/model_architecture_diagram.png', dpi=200, facecolor=fig.get_facecolor(), edgecolor='none')
    plt.close()
    print("Created model_architecture_diagram.png")

# -------------------------------------------------------------
# 4. Model Comparison Bar Chart (Slide 12)
# -------------------------------------------------------------
def create_model_comparison_chart():
    fig, ax = plt.subplots(figsize=(8, 5.2), facecolor='#060f2b')
    ax.set_facecolor('#071642')

    models = ['EfficientNet-B0\n(Selected Model)', 'MobileNetV3-Large\n(Edge Lightweight)', 'Baseline CNN\n(Custom 4-Block)']
    test_acc = [80.52, 78.80, 67.21]
    f1_scores = [79.20, 77.40, 65.10]

    x = np.arange(len(models))
    width = 0.35

    rects1 = ax.bar(x - width/2, test_acc, width, label='Test Accuracy (%)', color='#00e5ff', edgecolor='#00f2fe', linewidth=1.5, zorder=3)
    rects2 = ax.bar(x + width/2, f1_scores, width, label='Macro F1-Score (%)', color='#3b82f6', edgecolor='#60a5fa', linewidth=1.5, zorder=3)

    ax.grid(axis='y', color='#1e3a8a', linestyle='--', alpha=0.6, zorder=1)

    for bar in rects1:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2, h + 1.2, f"{h:.1f}%", ha='center', va='bottom', color='#00e5ff', fontsize=10, fontweight='bold')

    for bar in rects2:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2, h + 1.2, f"{h:.1f}%", ha='center', va='bottom', color='#93c5fd', fontsize=10, fontweight='bold')

    ax.set_ylabel('Performance Score (%)', color='#93c5fd', fontsize=12, fontweight='bold')
    ax.set_title('Test Accuracy & Macro F1-Score Comparison', color='#00e5ff', fontsize=14, fontweight='bold', pad=20)
    ax.set_xticks(x)
    ax.set_xticklabels(models, color='#ffffff', fontsize=10, fontweight='bold')
    ax.tick_params(colors='#e2e8f0', labelsize=10)
    ax.legend(facecolor='#0b2361', edgecolor='#00f2fe', labelcolor='#ffffff', fontsize=10, loc='lower right')
    ax.spines['bottom'].set_color('#00e5ff')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#1e3a8a')
    ax.set_ylim(50, 92)

    plt.tight_layout()
    plt.savefig('ppt_assets/chart_model_comparison.png', dpi=200, facecolor=fig.get_facecolor(), edgecolor='none')
    plt.close()
    print("Created chart_model_comparison.png")

# -------------------------------------------------------------
# 5. Dual UI Mockup (Slide 13)
# -------------------------------------------------------------
def create_ui_mockup():
    w, h = 1300, 680
    canvas = Image.new('RGB', (w, h), '#030712')
    draw = ImageDraw.Draw(canvas)

    # Panel 1: Landing Page & Live Camera Viewfinder (Left)
    p1_x, p1_y, p1_w, p1_h = 40, 40, 580, 600
    draw.rectangle([(p1_x, p1_y), (p1_x + p1_w, p1_y + p1_h)], fill='#0f172a', outline='#00f2fe', width=3)
    # Header bar
    draw.rectangle([(p1_x, p1_y), (p1_x + p1_w, p1_y + 50)], fill='#0b2361')
    draw.text((p1_x + 20, p1_y + 15), "DermAI Workspace - Point-of-Care Acquisition", fill='#00e5ff')
    # Camera viewfinder mockup
    vf_x, vf_y, vf_w, vf_h = p1_x + 30, p1_y + 70, p1_w - 60, 360
    draw.rectangle([(vf_x, vf_y), (vf_x + vf_w, vf_y + vf_h)], fill='#020617', outline='#38bdf8', width=2)
    # Alignment reticle
    cx, cy = vf_x + vf_w // 2, vf_y + vf_h // 2
    draw.ellipse([(cx - 70, cy - 70), (cx + 70, cy + 70)], outline='#00f2fe', width=2)
    draw.line([(cx - 90, cy), (cx + 90, cy)], fill='#00f2fe', width=1)
    draw.line([(cx, cy - 90), (cx, cy + 90)], fill='#00f2fe', width=1)
    draw.text((cx - 85, cy + 85), "[ Focal Alignment Target ]", fill='#38bdf8')
    # Controls
    draw.rectangle([(p1_x + 30, p1_y + 450), (p1_x + 270, p1_y + 500)], fill='#0f766e', outline='#2dd4bf', width=1)
    draw.text((p1_x + 50, p1_y + 465), "Capture Lesion Photo", fill='#ffffff')
    draw.rectangle([(p1_x + 290, p1_y + 450), (p1_x + p1_w - 30, p1_y + 500)], fill='#1e293b', outline='#64748b', width=1)
    draw.text((p1_x + 320, p1_y + 465), "Switch Camera", fill='#ffffff')
    # QA badge
    draw.rectangle([(p1_x + 30, p1_y + 525), (p1_x + p1_w - 30, p1_y + 575)], fill='#064e3b', outline='#10b981', width=1)
    draw.text((p1_x + 45, p1_y + 540), "QA Status: PASSED (Laplacian Blur: 142.8 > 50, Exposure: 128)", fill='#6ee7b7')

    # Panel 2: Clinical Prediction & Grad-CAM Heatmap (Right)
    p2_x, p2_y, p2_w, p2_h = 670, 40, 590, 600
    draw.rectangle([(p2_x, p2_y), (p2_x + p2_w, p2_y + p2_h)], fill='#0f172a', outline='#00f2fe', width=3)
    # Header bar
    draw.rectangle([(p2_x, p2_y), (p2_x + p2_w, p2_y + 50)], fill='#0b2361')
    draw.text((p2_x + 20, p2_y + 15), "AI Diagnostic Evaluation & Saliency (XAI)", fill='#00e5ff')
    # Lesion image preview & Grad-CAM plate
    img_box_x, img_box_y = p2_x + 30, p2_y + 70
    draw.rectangle([(img_box_x, img_box_y), (img_box_x + 240, img_box_y + 200)], fill='#1e293b', outline='#475569', width=2)
    draw.text((img_box_x + 40, img_box_y + 85), "[ Original Lesion ]", fill='#94a3b8')

    cam_box_x = img_box_x + 270
    draw.rectangle([(cam_box_x, img_box_y), (cam_box_x + 240, img_box_y + 200)], fill='#1e1b4b', outline='#a855f7', width=2)
    # Simulated Grad-CAM heatmap rings
    gcx, gcy = cam_box_x + 120, img_box_y + 100
    draw.ellipse([(gcx - 50, gcy - 50), (gcx + 50, gcy + 50)], fill='#ef4444')
    draw.ellipse([(gcx - 30, gcy - 30), (gcx + 30, gcy + 30)], fill='#eab308')
    draw.ellipse([(gcx - 12, gcy - 12), (gcx + 12, gcy + 12)], fill='#ffffff')
    draw.text((cam_box_x + 25, img_box_y + 175), "Grad-CAM Saliency Map", fill='#f3e8ff')

    # Top-3 Differential Table
    t_y = p2_y + 290
    draw.text((p2_x + 30, t_y), "Calibrated Top-3 Differential Diagnosis:", fill='#38bdf8')
    # Row 1
    draw.rectangle([(p2_x + 30, t_y + 25), (p2_x + p2_w - 30, t_y + 60)], fill='#450a0a', outline='#ef4444', width=1)
    draw.text((p2_x + 45, t_y + 35), "1. BCC - Basal Cell Carcinoma (Malignant)", fill='#fca5a5')
    draw.text((p2_x + 450, t_y + 35), "84.5% Conf.", fill='#fca5a5')
    # Row 2
    draw.rectangle([(p2_x + 30, t_y + 68), (p2_x + p2_w - 30, t_y + 103)], fill='#1e293b', outline='#475569', width=1)
    draw.text((p2_x + 45, t_y + 78), "2. ACK - Actinic Keratosis (Pre-Malignant)", fill='#e2e8f0')
    draw.text((p2_x + 450, t_y + 78), "9.8% Conf.", fill='#94a3b8')
    # Row 3
    draw.rectangle([(p2_x + 30, t_y + 111), (p2_x + p2_w - 30, t_y + 146)], fill='#1e293b', outline='#475569', width=1)
    draw.text((p2_x + 45, t_y + 121), "3. SCC - Squamous Cell Carcinoma", fill='#e2e8f0')
    draw.text((p2_x + 450, t_y + 121), "3.4% Conf.", fill='#94a3b8')

    # Export Buttons
    draw.rectangle([(p2_x + 30, t_y + 170), (p2_x + 195, t_y + 215)], fill='#0f766e', outline='#2dd4bf', width=1)
    draw.text((p2_x + 45, t_y + 185), "Download PDF Report", fill='#ffffff')
    draw.rectangle([(p2_x + 215, t_y + 170), (p2_x + 365, t_y + 215)], fill='#1e293b', outline='#00f2fe', width=1)
    draw.text((p2_x + 245, t_y + 185), "Export CSV Data", fill='#00f2fe')
    draw.rectangle([(p2_x + 385, t_y + 170), (p2_x + p2_w - 30, t_y + 215)], fill='#1e293b', outline='#94a3b8', width=1)
    draw.text((p2_x + 420, t_y + 185), "Export JSON", fill='#94a3b8')

    canvas.save('ppt_assets/dermai_ui_mockup.png', quality=95)
    print("Created dermai_ui_mockup.png")

# -------------------------------------------------------------
# 6. Medical Graphic for Slide 2 / 16 (Stand / Microscope / Cross)
# -------------------------------------------------------------
def create_medical_icon():
    w, h = 400, 400
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Glowing circle backdrop
    draw.ellipse([(40, 40), (360, 360)], fill=(11, 35, 97, 220), outline=(0, 242, 254, 255), width=4)
    # Inner medical cross
    cx, cy = 200, 200
    arm_w, arm_l = 36, 90
    draw.rectangle([(cx - arm_w//2, cy - arm_l), (cx + arm_w//2, cy + arm_l)], fill=(0, 229, 255, 255))
    draw.rectangle([(cx - arm_l, cy - arm_w//2), (cx + arm_l, cy + arm_w//2)], fill=(0, 229, 255, 255))
    # Stethoscope / AI Neural rings
    draw.ellipse([(cx - 130, cy - 130), (cx + 130, cy + 130)], outline=(56, 189, 248, 180), width=3)
    # Stand base
    draw.rectangle([(80, 340), (320, 365)], fill=(15, 118, 110, 255), outline=(45, 212, 191, 255), width=2)

    img.save('ppt_assets/medical_icon.png')
    print("Created medical_icon.png")

if __name__ == '__main__':
    create_methodology_flow()
    create_class_distribution_chart()
    create_model_architecture_diagram()
    create_model_comparison_chart()
    create_ui_mockup()
    create_medical_icon()

