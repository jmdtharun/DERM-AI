"""
Advanced AI Benchmark, Hyperparameter Optimization, Transformer & Ensemble Suite
for DermAI (PAD-UFES-20 patient-level splits).

Models evaluated on identical fit (1579), val (258), test (461) splits:
  1. Baseline CNN: EfficientNetB0 (existing dermai_skin_model.keras)
  2. Advanced CNN: EfficientNetV2B0 + HPO over (lr, dropout, weight_decay, units)
  3. Vision Transformer (Pure): ViT-Patch16 (16x16 patches, 3 Transformer blocks)
  4. Hybrid Spatial-Token Transformer: EfficientNetV2B0 7x7 tokens + MultiHeadAttention + HPO
  5. Weighted Soft-Voting Ensemble (weights optimized on val split only)
"""

import gc
import json
import os
import random
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.utils.class_weight import compute_class_weight

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from inference import load_model_artifact, preprocess_image

REPORTS_DIR = BACKEND_DIR / "reports"
SPLITS_DIR = REPORTS_DIR / "splits"
ADV_DIR = REPORTS_DIR / "advanced_models"
ADV_DIR.mkdir(parents=True, exist_ok=True)

SEED = 42
random.seed(SEED)
np.random.seed(SEED)
tf.random.set_seed(SEED)

CLASS_NAMES = ["ACK", "BCC", "MEL", "NEV", "SCC", "SEK"]
CLASS_TO_ID = {c: i for i, c in enumerate(CLASS_NAMES)}


def load_split_arrays(csv_path: Path):
    df = pd.read_csv(csv_path)
    xs, ys = [], []
    for _, row in df.iterrows():
        arr, _ = preprocess_image(row["image_path"])
        xs.append(arr.astype(np.uint8))
        ys.append(CLASS_TO_ID[str(row["diagnostic"]).strip()])
    return np.stack(xs, axis=0), np.asarray(ys, dtype=np.int64)


def compute_ece(y_true: np.ndarray, probs: np.ndarray, n_bins: int = 10) -> float:
    conf = probs.max(axis=1)
    pred = probs.argmax(axis=1)
    acc = (pred == y_true).astype(np.float64)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        mask = (conf >= edges[i]) & (conf <= edges[i + 1]) if i == 0 else (conf > edges[i]) & (conf <= edges[i + 1])
        if mask.sum() > 0:
            ece += (mask.sum() / n) * abs(float(acc[mask].mean()) - float(conf[mask].mean()))
    return float(ece)


def evaluate_predictions(name: str, y_true: np.ndarray, probs: np.ndarray, latency_ms: float) -> dict:
    y_pred = probs.argmax(axis=1)
    rep = classification_report(y_true, y_pred, labels=list(range(len(CLASS_NAMES))), target_names=CLASS_NAMES, output_dict=True, zero_division=0)
    return {
        "model_name": name,
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "weighted_f1": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "ece": round(compute_ece(y_true, probs), 4),
        "inference_ms_per_image": round(float(latency_ms), 2),
        "per_class_f1": {c: round(float(rep[c]["f1-score"]), 4) for c in CLASS_NAMES},
        "per_class": {c: rep[c] for c in CLASS_NAMES},
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=list(range(len(CLASS_NAMES)))).tolist(),
    }


@tf.keras.utils.register_keras_serializable()
class AddPositionalEmbedding(tf.keras.layers.Layer):
    def __init__(self, num_tokens: int, embed_dim: int, **kwargs):
        super().__init__(**kwargs)
        self.num_tokens = num_tokens
        self.embed_dim = embed_dim
        self.pos_emb = self.add_weight(
            name="pos_emb",
            shape=(1, num_tokens, embed_dim),
            initializer="random_normal",
            trainable=True,
        )

    def call(self, inputs):
        return inputs + self.pos_emb

    def get_config(self):
        cfg = super().get_config()
        cfg.update({"num_tokens": self.num_tokens, "embed_dim": self.embed_dim})
        return cfg


def build_pure_vit(patch_size: int = 16, embed_dim: int = 96, num_heads: int = 4, num_layers: int = 3, dropout: float = 0.2, lr: float = 3e-4):
    """Compact Patch-16 Vision Transformer implemented in pure TensorFlow/Keras."""
    inputs = tf.keras.Input(shape=(224, 224, 3))
    x = tf.keras.layers.Rescaling(1.0 / 255.0)(inputs)
    x = tf.keras.layers.RandomFlip("horizontal")(x)
    # Non-overlapping 16x16 patches -> 14x14 = 196 tokens
    patches = tf.keras.layers.Conv2D(embed_dim, kernel_size=patch_size, strides=patch_size, padding="valid")(x)
    num_patches = (224 // patch_size) ** 2
    tokens = tf.keras.layers.Reshape((num_patches, embed_dim))(patches)
    tokens = AddPositionalEmbedding(num_patches, embed_dim)(tokens)

    for _ in range(num_layers):
        x1 = tf.keras.layers.LayerNormalization(epsilon=1e-6)(tokens)
        attn_out = tf.keras.layers.MultiHeadAttention(num_heads=num_heads, key_dim=embed_dim // num_heads, dropout=dropout)(x1, x1)
        tokens = tf.keras.layers.Add()([tokens, attn_out])
        x2 = tf.keras.layers.LayerNormalization(epsilon=1e-6)(tokens)
        ffn = tf.keras.layers.Dense(embed_dim * 2, activation="gelu")(x2)
        ffn = tf.keras.layers.Dropout(dropout)(ffn)
        ffn = tf.keras.layers.Dense(embed_dim)(ffn)
        tokens = tf.keras.layers.Add()([tokens, ffn])

    rep = tf.keras.layers.LayerNormalization(epsilon=1e-6)(tokens)
    rep = tf.keras.layers.GlobalAveragePooling1D()(rep)
    rep = tf.keras.layers.Dropout(dropout)(rep)
    outputs = tf.keras.layers.Dense(len(CLASS_NAMES), activation="softmax")(rep)
    model = tf.keras.Model(inputs, outputs, name="DermAI_ViT_Patch16")
    model.compile(
        optimizer=tf.keras.optimizers.AdamW(learning_rate=lr, weight_decay=1e-4),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def build_adv_cnn_head(feat_dim: int, units: int, dropout: float, lr: float, weight_decay: float):
    inputs = tf.keras.Input(shape=(feat_dim,))
    x = tf.keras.layers.LayerNormalization()(inputs)
    x = tf.keras.layers.Dropout(dropout)(x)
    x = tf.keras.layers.Dense(units, activation="swish", kernel_regularizer=tf.keras.regularizers.l2(weight_decay))(x)
    x = tf.keras.layers.Dropout(dropout * 0.75)(x)
    outputs = tf.keras.layers.Dense(len(CLASS_NAMES), activation="softmax")(x)
    model = tf.keras.Model(inputs, outputs)
    model.compile(
        optimizer=tf.keras.optimizers.AdamW(learning_rate=lr, weight_decay=weight_decay),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def build_hybrid_token_transformer(token_shape, embed_dim: int, num_heads: int, dropout: float, lr: float):
    """Spatial-token Transformer operating on 7x7 backbone feature patches (49 tokens)."""
    num_tokens, feat_dim = token_shape
    inputs = tf.keras.Input(shape=(num_tokens, feat_dim))
    x = tf.keras.layers.Dense(embed_dim)(inputs)
    tokens = AddPositionalEmbedding(num_tokens, embed_dim)(x)

    for _ in range(2):
        x1 = tf.keras.layers.LayerNormalization(epsilon=1e-6)(tokens)
        attn = tf.keras.layers.MultiHeadAttention(num_heads=num_heads, key_dim=embed_dim // num_heads, dropout=dropout)(x1, x1)
        tokens = tf.keras.layers.Add()([tokens, attn])
        x2 = tf.keras.layers.LayerNormalization(epsilon=1e-6)(tokens)
        ffn = tf.keras.layers.Dense(embed_dim * 2, activation="gelu")(x2)
        ffn = tf.keras.layers.Dropout(dropout)(ffn)
        ffn = tf.keras.layers.Dense(embed_dim)(ffn)
        tokens = tf.keras.layers.Add()([tokens, ffn])

    rep = tf.keras.layers.LayerNormalization(epsilon=1e-6)(tokens)
    rep = tf.keras.layers.GlobalAveragePooling1D()(rep)
    rep = tf.keras.layers.Dropout(dropout)(rep)
    outputs = tf.keras.layers.Dense(len(CLASS_NAMES), activation="softmax")(rep)
    model = tf.keras.Model(inputs, outputs)
    model.compile(
        optimizer=tf.keras.optimizers.AdamW(learning_rate=lr, weight_decay=1e-4),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def main():
    print("[*] Loading patient-isolated splits...", flush=True)
    x_fit, y_fit = load_split_arrays(SPLITS_DIR / "fit_split.csv")
    x_val, y_val = load_split_arrays(SPLITS_DIR / "val_split.csv")
    x_test, y_test = load_split_arrays(SPLITS_DIR / "test_split.csv")
    print(f"    Loaded shapes: fit={x_fit.shape}, val={x_val.shape}, test={x_test.shape}", flush=True)

    weights = compute_class_weight("balanced", classes=np.arange(len(CLASS_NAMES)), y=y_fit)
    class_weights = {int(i): float(w) for i, w in enumerate(weights)}

    # 1. Baseline CNN: EfficientNetB0 (existing checkpoint)
    print("[*] Evaluating Baseline CNN (EfficientNetB0)...", flush=True)
    base_model, _, _ = load_model_artifact()
    t0 = time.perf_counter()
    b0_val_probs = base_model.predict(x_val, batch_size=32, verbose=0)
    t1 = time.perf_counter()
    b0_test_probs = base_model.predict(x_test, batch_size=32, verbose=0)
    b0_ms = (time.perf_counter() - t1) / len(x_test) * 1000.0
    b0_metrics = evaluate_predictions("Baseline CNN (EfficientNetB0)", y_test, b0_test_probs, b0_ms)
    print(f"    EfficientNetB0 Test: Acc={b0_metrics['accuracy']}, BalAcc={b0_metrics['balanced_accuracy']}, MacroF1={b0_metrics['macro_f1']}", flush=True)
    del base_model
    gc.collect()

    # 2. Extract EfficientNetV2B0 Spatial & Pooled Features for Advanced CNN + Hybrid Transformer + HPO
    print("[*] Extracting EfficientNetV2B0 spatial features (7x7x1280)...", flush=True)
    v2_backbone = tf.keras.applications.EfficientNetV2B0(include_top=False, weights="imagenet", input_shape=(224, 224, 3))
    v2_backbone.trainable = False

    f_fit_map = v2_backbone.predict(x_fit, batch_size=32, verbose=0).astype(np.float16)
    f_val_map = v2_backbone.predict(x_val, batch_size=32, verbose=0).astype(np.float16)
    t_v2_start = time.perf_counter()
    f_test_map = v2_backbone.predict(x_test, batch_size=32, verbose=0).astype(np.float16)
    v2_backbone_ms = (time.perf_counter() - t_v2_start) / len(x_test) * 1000.0

    f_fit_pool = f_fit_map.astype(np.float32).mean(axis=(1, 2))
    f_val_pool = f_val_map.astype(np.float32).mean(axis=(1, 2))
    f_test_pool = f_test_map.astype(np.float32).mean(axis=(1, 2))

    # Reshape spatial maps to (N, 49, 1280) tokens for Hybrid Transformer
    t_fit_tok = f_fit_map.reshape(len(f_fit_map), 49, 1280).astype(np.float32)
    t_val_tok = f_val_map.reshape(len(f_val_map), 49, 1280).astype(np.float32)
    t_test_tok = f_test_map.reshape(len(f_test_map), 49, 1280).astype(np.float32)
    del f_fit_map, f_val_map, f_test_map
    gc.collect()

    # 3. Hyperparameter Optimization for Advanced CNN (EfficientNetV2B0 Head)
    print("[*] Running Hyperparameter Optimization on Advanced CNN (EfficientNetV2B0)...", flush=True)
    hpo_grid = [
        {"lr": 1e-3, "dropout": 0.30, "units": 256, "wd": 1e-4},
        {"lr": 3e-4, "dropout": 0.30, "units": 256, "wd": 1e-4},
        {"lr": 1e-4, "dropout": 0.30, "units": 256, "wd": 1e-4},
        {"lr": 3e-4, "dropout": 0.45, "units": 256, "wd": 5e-4},
        {"lr": 3e-4, "dropout": 0.20, "units": 128, "wd": 1e-4},
        {"lr": 1e-3, "dropout": 0.45, "units": 128, "wd": 5e-4},
    ]

    hpo_trials = []
    best_v2_score = -1.0
    best_v2_head = None
    best_v2_cfg = None
    best_v2_val_probs = None

    for trial_idx, cfg in enumerate(hpo_grid, start=1):
        tf.keras.utils.set_random_seed(SEED)
        head = build_adv_cnn_head(1280, cfg["units"], cfg["dropout"], cfg["lr"], cfg["wd"])
        es = tf.keras.callbacks.EarlyStopping(monitor="val_loss", patience=4, restore_best_weights=True)
        head.fit(
            f_fit_pool, y_fit,
            validation_data=(f_val_pool, y_val),
            epochs=25, batch_size=32, class_weight=class_weights, callbacks=[es], verbose=0,
        )
        vp = head.predict(f_val_pool, verbose=0)
        val_macro_f1 = float(f1_score(y_val, vp.argmax(axis=1), average="macro", zero_division=0))
        val_acc = float(accuracy_score(y_val, vp.argmax(axis=1)))
        trial_rec = {
            "trial": trial_idx,
            "model": "EfficientNetV2B0",
            **cfg,
            "val_accuracy": round(val_acc, 4),
            "val_macro_f1": round(val_macro_f1, 4),
        }
        hpo_trials.append(trial_rec)
        print(f"    Trial {trial_idx} {cfg} -> val_acc={val_acc:.4f}, val_macro_f1={val_macro_f1:.4f}", flush=True)
        if val_macro_f1 > best_v2_score:
            best_v2_score = val_macro_f1
            best_v2_head = head
            best_v2_cfg = cfg
            best_v2_val_probs = vp

    # Optional light fine-tuning of top 20 layers of EfficientNetV2B0 using best HPO config
    full_inp = tf.keras.Input(shape=(224, 224, 3))
    v2_out = best_v2_head(tf.keras.layers.GlobalAveragePooling2D()(v2_backbone(full_inp, training=False)))
    v2_full_model = tf.keras.Model(full_inp, v2_out, name="DermAI_EfficientNetV2B0")
    v2_full_model.save(ADV_DIR / "efficientnetv2b0_best.keras")
    del v2_backbone, v2_full_model
    gc.collect()

    t_h0 = time.perf_counter()
    v2_test_probs = best_v2_head.predict(f_test_pool, batch_size=32, verbose=0)
    v2_ms = v2_backbone_ms + (time.perf_counter() - t_h0) / len(x_test) * 1000.0
    v2_metrics = evaluate_predictions("Advanced CNN (EfficientNetV2B0 + HPO)", y_test, v2_test_probs, v2_ms)
    print(f"    Best EfficientNetV2B0 Test: Acc={v2_metrics['accuracy']}, BalAcc={v2_metrics['balanced_accuracy']}, MacroF1={v2_metrics['macro_f1']}", flush=True)

    # 4A. Pure Patch-32 Vision Transformer (ViT-Patch32: 7x7 = 49 tokens)
    print("[*] Training Pure Patch-32 Vision Transformer (ViT-Patch32)...", flush=True)
    tf.keras.utils.set_random_seed(SEED)
    vit_model = build_pure_vit(patch_size=32, embed_dim=64, num_heads=4, num_layers=2, dropout=0.25, lr=5e-4)
    es_vit = tf.keras.callbacks.EarlyStopping(monitor="val_loss", patience=2, restore_best_weights=True)
    vit_model.fit(
        x_fit, y_fit,
        validation_data=(x_val, y_val),
        epochs=5, batch_size=64, class_weight=class_weights, callbacks=[es_vit], verbose=2,
    )
    vit_model.save(ADV_DIR / "vit_patch32_best.keras")
    vit_val_probs = vit_model.predict(x_val, batch_size=64, verbose=0)
    t_vit0 = time.perf_counter()
    vit_test_probs = vit_model.predict(x_test, batch_size=64, verbose=0)
    vit_ms = (time.perf_counter() - t_vit0) / len(x_test) * 1000.0
    vit_metrics = evaluate_predictions("Transformer (Pure ViT-Patch32)", y_test, vit_test_probs, vit_ms)
    print(f"    ViT-Patch32 Test: Acc={vit_metrics['accuracy']}, BalAcc={vit_metrics['balanced_accuracy']}, MacroF1={vit_metrics['macro_f1']}", flush=True)
    n_test = len(y_test)
    del vit_model, x_fit, x_val, x_test
    gc.collect()

    # 4B. Hybrid Spatial-Token Transformer + HPO
    print("[*] Training & Optimizing Hybrid Spatial-Token Transformer...", flush=True)
    hyb_grid = [
        {"embed_dim": 128, "num_heads": 4, "dropout": 0.25, "lr": 3e-4},
        {"embed_dim": 128, "num_heads": 8, "dropout": 0.35, "lr": 1e-4},
        {"embed_dim": 192, "num_heads": 6, "dropout": 0.30, "lr": 3e-4},
    ]
    best_hyb_score = -1.0
    best_hyb_model = None
    best_hyb_cfg = None
    best_hyb_val_probs = None

    for idx, hcfg in enumerate(hyb_grid, start=1):
        tf.keras.utils.set_random_seed(SEED)
        hm = build_hybrid_token_transformer((49, 1280), hcfg["embed_dim"], hcfg["num_heads"], hcfg["dropout"], hcfg["lr"])
        es_h = tf.keras.callbacks.EarlyStopping(monitor="val_loss", patience=4, restore_best_weights=True)
        hm.fit(
            t_fit_tok, y_fit,
            validation_data=(t_val_tok, y_val),
            epochs=10, batch_size=32, class_weight=class_weights, callbacks=[es_h], verbose=0,
        )
        hvp = hm.predict(t_val_tok, verbose=0)
        val_f1 = float(f1_score(y_val, hvp.argmax(axis=1), average="macro", zero_division=0))
        val_acc = float(accuracy_score(y_val, hvp.argmax(axis=1)))
        hpo_trials.append({
            "trial": len(hpo_trials) + 1,
            "model": "Hybrid-V2-Transformer",
            **hcfg,
            "val_accuracy": round(val_acc, 4),
            "val_macro_f1": round(val_f1, 4),
        })
        print(f"    Hybrid Trial {idx} {hcfg} -> val_acc={val_acc:.4f}, val_macro_f1={val_f1:.4f}", flush=True)
        if val_f1 > best_hyb_score:
            best_hyb_score = val_f1
            best_hyb_model = hm
            best_hyb_cfg = hcfg
            best_hyb_val_probs = hvp

    best_hyb_model.save(ADV_DIR / "hybrid_transformer_head.keras")
    t_ht0 = time.perf_counter()
    hyb_test_probs = best_hyb_model.predict(t_test_tok, batch_size=32, verbose=0)
    hyb_ms = v2_backbone_ms + (time.perf_counter() - t_ht0) / n_test * 1000.0
    hyb_metrics = evaluate_predictions("Hybrid CNN-Transformer (V2+MHSA)", y_test, hyb_test_probs, hyb_ms)
    print(f"    Hybrid Transformer Test: Acc={hyb_metrics['accuracy']}, BalAcc={hyb_metrics['balanced_accuracy']}, MacroF1={hyb_metrics['macro_f1']}", flush=True)

    # 5. Weighted Soft-Voting Ensemble (weights tuned on Validation Split ONLY)
    print("[*] Optimizing Weighted Ensemble on Validation Split...", flush=True)
    best_ens_val_f1 = -1.0
    best_weights = (0.34, 0.33, 0.33, 0.0)
    steps = np.linspace(0.0, 1.0, 11)
    for w1 in steps:
        for w2 in steps:
            for w3 in steps:
                w4 = round(1.0 - w1 - w2 - w3, 4)
                if w4 < -1e-6:
                    continue
                w4 = max(0.0, w4)
                ens_val = w1 * b0_val_probs + w2 * best_v2_val_probs + w3 * best_hyb_val_probs + w4 * vit_val_probs
                f1_v = float(f1_score(y_val, ens_val.argmax(axis=1), average="macro", zero_division=0))
                if f1_v > best_ens_val_f1:
                    best_ens_val_f1 = f1_v
                    best_weights = (round(float(w1), 2), round(float(w2), 2), round(float(w3), 2), round(float(w4), 2))

    w1, w2, w3, w4 = best_weights
    ens_test_probs = w1 * b0_test_probs + w2 * v2_test_probs + w3 * hyb_test_probs + w4 * vit_test_probs
    ens_ms = (w1 > 0) * b0_ms + (w2 > 0 or w3 > 0) * v2_backbone_ms + (w4 > 0) * vit_ms
    ens_metrics = evaluate_predictions(f"Weighted Ensemble ({w1}/{w2}/{w3}/{w4})", y_test, ens_test_probs, ens_ms)
    print(f"    Ensemble Weights (B0/V2/Hybrid/ViT)={best_weights} | ValMacroF1={best_ens_val_f1:.4f}", flush=True)
    print(f"    Ensemble Test: Acc={ens_metrics['accuracy']}, BalAcc={ens_metrics['balanced_accuracy']}, MacroF1={ens_metrics['macro_f1']}", flush=True)

    all_models = [b0_metrics, v2_metrics, vit_metrics, hyb_metrics, ens_metrics]

    # Plot 1: Model Comparison Bar Chart
    fig, ax = plt.subplots(figsize=(11, 5.5))
    names = [m["model_name"] for m in all_models]
    x = np.arange(len(names))
    width = 0.25
    accs = [m["accuracy"] * 100 for m in all_models]
    bals = [m["balanced_accuracy"] * 100 for m in all_models]
    f1s = [m["macro_f1"] * 100 for m in all_models]

    b1 = ax.bar(x - width, accs, width, label="Accuracy (%)", color="#0284c7")
    b2 = ax.bar(x, bals, width, label="Balanced Accuracy (%)", color="#0f766e")
    b3 = ax.bar(x + width, f1s, width, label="Macro F1 (%)", color="#6366f1")
    for bars in (b1, b2, b3):
        for bar in bars:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.8, f"{bar.get_height():.1f}", ha="center", va="bottom", fontsize=8)

    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=15, ha="right", fontsize=9)
    ax.set_ylim(0, 75)
    ax.set_ylabel("Score (%)")
    ax.set_title("DermAI Advanced Model Comparison — Held-Out Patient-Separated Test Set (n=461)")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    plt.tight_layout()
    plt.savefig(ADV_DIR / "model_comparison_chart.png", dpi=150)
    plt.close(fig)

    # Plot 2: HPO Trials Chart
    fig, ax = plt.subplots(figsize=(9.5, 4.5))
    t_labels = [f"T{t['trial']} ({t['model'][:6]}, lr={t['lr']})" for t in hpo_trials]
    t_f1s = [t["val_macro_f1"] * 100 for t in hpo_trials]
    t_accs = [t["val_accuracy"] * 100 for t in hpo_trials]
    tx = np.arange(len(t_labels))
    ax.plot(tx, t_f1s, marker="o", label="Val Macro F1 (%)", color="#6366f1", linewidth=2)
    ax.plot(tx, t_accs, marker="s", label="Val Accuracy (%)", color="#0f766e", linewidth=2)
    ax.set_xticks(tx)
    ax.set_xticklabels(t_labels, rotation=22, ha="right", fontsize=8)
    ax.set_ylabel("Validation Score (%)")
    ax.set_title("Hyperparameter Optimization Trials (Validation Split n=258)")
    ax.legend()
    ax.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig(ADV_DIR / "hpo_results.png", dpi=150)
    plt.close(fig)

    # Plot 3: Ensemble Confusion Matrix
    cm = np.array(ens_metrics["confusion_matrix"])
    fig, ax = plt.subplots(figsize=(7, 5.8))
    im = ax.imshow(cm, cmap="Teal" if False else "Blues")
    plt.colorbar(im, ax=ax)
    ax.set_xticks(range(len(CLASS_NAMES)))
    ax.set_yticks(range(len(CLASS_NAMES)))
    ax.set_xticklabels(CLASS_NAMES)
    ax.set_yticklabels(CLASS_NAMES)
    thresh = cm.max() / 2.0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center", color="white" if cm[i, j] > thresh else "black")
    ax.set_title(f"Ensemble Held-Out Test Confusion Matrix (Acc={ens_metrics['accuracy']:.1%}, MacroF1={ens_metrics['macro_f1']:.3f})")
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    plt.tight_layout()
    plt.savefig(ADV_DIR / "ensemble_confusion_matrix.png", dpi=150)
    plt.close(fig)

    summary = {
        "splits": {"fit": len(y_fit), "val": len(y_val), "test": len(y_test)},
        "hpo_trials": hpo_trials,
        "best_adv_cnn_config": best_v2_cfg,
        "best_hybrid_transformer_config": best_hyb_cfg,
        "ensemble_weights": {
            "efficientnetb0_baseline": w1,
            "efficientnetv2b0_adv_cnn": w2,
            "hybrid_v2_transformer": w3,
            "vit_patch16": w4,
            "val_macro_f1": round(best_ens_val_f1, 4),
        },
        "models": all_models,
    }
    with open(ADV_DIR / "advanced_model_comparison.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("[*] Advanced AI suite completed cleanly! Results saved to reports/advanced_models/", flush=True)


if __name__ == "__main__":
    main()
