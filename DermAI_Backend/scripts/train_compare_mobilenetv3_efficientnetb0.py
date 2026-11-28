"""
Reproducible Training & Controlled Experiment Script for DermAI
Supports:
  1. Model architecture comparison: MobileNetV3Large vs EfficientNetB0
  2. Controlled Learning-Rate experiments (e.g., 1e-3, 1e-4, 1e-5)
  3. Patient-level splits from reports/splits/{fit,val,test}_split.csv
  4. Preserves the production checkpoint (saves only under reports/experiments/)
"""

import argparse
import json
import random
import time
from pathlib import Path

import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.metrics import accuracy_score, balanced_accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.utils.class_weight import compute_class_weight

BACKEND_DIR = Path(__file__).resolve().parent.parent
SPLITS_DIR = BACKEND_DIR / "reports" / "splits"
EXP_DIR = BACKEND_DIR / "reports" / "experiments"
EXP_DIR.mkdir(parents=True, exist_ok=True)

IMG_SIZE = (224, 224)
CLASS_NAMES = ["ACK", "BCC", "MEL", "NEV", "SCC", "SEK"]
CLASS_TO_ID = {c: i for i, c in enumerate(CLASS_NAMES)}


def make_dataset(df: pd.DataFrame, batch_size: int, seed: int, training: bool = False):
    paths = df["image_path"].astype(str).values
    labels = df["diagnostic"].astype(str).map(CLASS_TO_ID).astype("int32").values

    def _load(path, label):
        raw = tf.io.read_file(path)
        img = tf.io.decode_image(raw, channels=3, expand_animations=False)
        img.set_shape([None, None, 3])
        img = tf.image.resize(img, IMG_SIZE)
        img = tf.cast(img, tf.float32)
        return img, tf.cast(label, tf.int32)

    ds = tf.data.Dataset.from_tensor_slices((paths, labels))
    if training:
        ds = ds.shuffle(min(len(df), 2000), seed=seed, reshuffle_each_iteration=True)
    ds = ds.map(_load, num_parallel_calls=tf.data.AUTOTUNE)
    return ds.batch(batch_size).prefetch(tf.data.AUTOTUNE)


def build_model(arch: str, lr: float):
    if arch == "mobilenetv3_large":
        base = tf.keras.applications.MobileNetV3Large(
            include_top=False, weights="imagenet", input_shape=(*IMG_SIZE, 3), include_preprocessing=True
        )
    elif arch == "efficientnetb0":
        base = tf.keras.applications.EfficientNetB0(
            include_top=False, weights="imagenet", input_shape=(*IMG_SIZE, 3)
        )
    else:
        raise ValueError(f"Unsupported architecture: {arch}")

    base.trainable = False
    inputs = tf.keras.Input(shape=(*IMG_SIZE, 3))
    x = tf.keras.layers.RandomFlip("horizontal")(inputs)
    x = tf.keras.layers.RandomRotation(0.05)(x)
    x = base(x, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dropout(0.30)(x)
    outputs = tf.keras.layers.Dense(len(CLASS_NAMES), activation="softmax")(x)
    model = tf.keras.Model(inputs, outputs)
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=lr),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model, base


def run_experiment(args):
    random.seed(args.seed)
    np.random.seed(args.seed)
    tf.random.set_seed(args.seed)

    fit_df = pd.read_csv(SPLITS_DIR / "fit_split.csv")
    val_df = pd.read_csv(SPLITS_DIR / "val_split.csv")
    test_df = pd.read_csv(SPLITS_DIR / "test_split.csv")

    train_ds = make_dataset(fit_df, args.batch_size, args.seed, training=True)
    val_ds = make_dataset(val_df, args.batch_size, args.seed, training=False)
    test_ds = make_dataset(test_df, args.batch_size, args.seed, training=False)

    y_fit = fit_df["diagnostic"].astype(str).map(CLASS_TO_ID).values
    weights = compute_class_weight("balanced", classes=np.arange(len(CLASS_NAMES)), y=y_fit)
    class_weights = {int(i): float(w) for i, w in enumerate(weights)}

    model, base = build_model(args.arch, args.lr_head)
    exp_tag = f"{args.arch}_lr{args.lr_head}_seed{args.seed}"
    ckpt_path = EXP_DIR / f"{exp_tag}.keras"

    callbacks = [
        tf.keras.callbacks.ModelCheckpoint(str(ckpt_path), monitor="val_loss", save_best_only=True, verbose=1),
        tf.keras.callbacks.EarlyStopping(monitor="val_loss", patience=3, restore_best_weights=True, verbose=1),
        tf.keras.callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.3, patience=2, verbose=1),
    ]

    t0 = time.perf_counter()
    hist_head = model.fit(train_ds, validation_data=val_ds, epochs=args.epochs_head, class_weight=class_weights, callbacks=callbacks)

    if args.epochs_fine > 0:
        base.trainable = True
        for layer in base.layers[:-30]:
            layer.trainable = False
        for layer in base.layers:
            if isinstance(layer, tf.keras.layers.BatchNormalization):
                layer.trainable = False
        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=args.lr_fine),
            loss="sparse_categorical_crossentropy",
            metrics=["accuracy"],
        )
        hist_fine = model.fit(train_ds, validation_data=val_ds, epochs=args.epochs_fine, class_weight=class_weights, callbacks=callbacks)
    else:
        hist_fine = None

    train_duration_s = round(time.perf_counter() - t0, 2)
    best_model = tf.keras.models.load_model(ckpt_path)

    t_inf0 = time.perf_counter()
    probs = best_model.predict(test_ds, verbose=0)
    inf_ms = round((time.perf_counter() - t_inf0) / len(test_df) * 1000.0, 2)

    y_true = test_df["diagnostic"].astype(str).map(CLASS_TO_ID).values
    y_pred = probs.argmax(axis=1)

    metrics = {
        "experiment_id": exp_tag,
        "architecture": args.arch,
        "seed": args.seed,
        "batch_size": args.batch_size,
        "lr_head": args.lr_head,
        "lr_fine": args.lr_fine,
        "epochs_head": args.epochs_head,
        "epochs_fine": args.epochs_fine,
        "train_duration_seconds": train_duration_s,
        "test_inference_ms_per_image": inf_ms,
        "test_accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "test_balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "test_macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "classification_report": classification_report(y_true, y_pred, target_names=CLASS_NAMES, output_dict=True, zero_division=0),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
        "head_history": {k: [float(v) for v in vals] for k, vals in hist_head.history.items()},
        "fine_history": {k: [float(v) for v in vals] for k, vals in hist_fine.history.items()} if hist_fine else None,
    }
    with open(EXP_DIR / f"{exp_tag}_results.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    print(f"[*] Experiment {exp_tag} complete -> Acc={metrics['test_accuracy']}, MacroF1={metrics['test_macro_f1']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--arch", choices=["mobilenetv3_large", "efficientnetb0"], default="mobilenetv3_large")
    parser.add_argument("--lr-head", type=float, default=1e-3)
    parser.add_argument("--lr-fine", type=float, default=1e-5)
    parser.add_argument("--epochs-head", type=int, default=8)
    parser.add_argument("--epochs-fine", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--seed", type=int, default=42)
    run_experiment(parser.parse_args())

