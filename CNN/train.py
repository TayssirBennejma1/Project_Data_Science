import argparse
import json
import math
import os
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn as nn
from PIL import Image

from model import build_model, format_table, parameter_table

IMG_EXT = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff")


def str2bool(v):
    return str(v).lower() in ("1", "true", "yes", "y")


def load_config():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", default="config.json")
    p.add_argument("--data_dir"); p.add_argument("--output_dir")
    p.add_argument("--img_size", type=int); p.add_argument("--grayscale", type=str2bool)
    p.add_argument("--split_mode", choices=["holdout", "kfold"])
    p.add_argument("--train_ratio", type=float); p.add_argument("--k_folds", type=int); p.add_argument("--seed", type=int)
    p.add_argument("--conv_channels", type=int, nargs="+"); p.add_argument("--kernel_size", type=int)
    p.add_argument("--use_batchnorm", type=str2bool); p.add_argument("--pool_size", type=int)
    p.add_argument("--fc_units", type=int); p.add_argument("--dropout", type=float)
    p.add_argument("--activation", choices=["relu", "leaky_relu", "elu", "tanh"])
    p.add_argument("--epochs", type=int); p.add_argument("--batch_size", type=int)
    p.add_argument("--optimizer", choices=["adam", "sgd", "rmsprop"])
    p.add_argument("--learning_rate", type=float); p.add_argument("--momentum", type=float)
    p.add_argument("--weight_decay", type=float); p.add_argument("--augment", type=str2bool)
    p.add_argument("--device", choices=["auto", "cpu", "cuda"])
    args = vars(p.parse_args())
    with open(args.pop("config"), encoding="utf-8") as f:
        cfg = json.load(f)
    cfg.update({k: v for k, v in args.items() if v is not None})
    return cfg


def load_images(cfg):
    root = cfg["data_dir"]
    classes = sorted(d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d)))
    X, y = [], []
    mode = "L" if cfg["grayscale"] else "RGB"
    for label, cls in enumerate(classes):
        for f in sorted(os.listdir(os.path.join(root, cls))):
            if f.lower().endswith(IMG_EXT):
                img = Image.open(os.path.join(root, cls, f)).convert(mode).resize((cfg["img_size"],) * 2, Image.BILINEAR)
                a = np.asarray(img, dtype=np.float32) / 255.0
                X.append(a[None] if a.ndim == 2 else a.transpose(2, 0, 1))
                y.append(label)
    X = torch.tensor(np.stack(X))
    X = (X - X.mean()) / (X.std() + 1e-8)
    return X, torch.tensor(y), classes


def stratified_indices(y, cfg):
    rng = np.random.default_rng(cfg["seed"])
    y = y.numpy()
    per_class = [rng.permutation(np.where(y == c)[0]) for c in np.unique(y)]
    if cfg["split_mode"] == "holdout":
        tr, te = [], []
        for idx in per_class:
            n_tr = int(round(cfg["train_ratio"] * len(idx)))
            tr += list(idx[:n_tr]); te += list(idx[n_tr:])
        return [(np.array(tr), np.array(te))]
    k = cfg["k_folds"]
    folds = [np.concatenate([np.array_split(idx, k)[i] for idx in per_class]) for i in range(k)]
    return [(np.concatenate([folds[j] for j in range(k) if j != i]), folds[i]) for i in range(k)]


def augment(xb):
    if torch.rand(1) < 0.5:
        xb = xb.flip(3)
    if torch.rand(1) < 0.5:
        xb = xb.flip(2)
    return xb


def make_optimizer(model, cfg):
    lr, wd = cfg["learning_rate"], cfg["weight_decay"]
    if cfg["optimizer"] == "sgd":
        return torch.optim.SGD(model.parameters(), lr=lr, momentum=cfg["momentum"], weight_decay=wd)
    if cfg["optimizer"] == "rmsprop":
        return torch.optim.RMSprop(model.parameters(), lr=lr, momentum=cfg["momentum"], weight_decay=wd)
    return torch.optim.Adam(model.parameters(), lr=lr, weight_decay=wd)


@torch.no_grad()
def evaluate(model, X, y, device, bs=256):
    model.eval()
    loss_fn = nn.CrossEntropyLoss(reduction="sum")
    total_loss, correct, preds = 0.0, 0, []
    for i in range(0, len(X), bs):
        xb, yb = X[i:i + bs].to(device), y[i:i + bs].to(device)
        out = model(xb)
        total_loss += loss_fn(out, yb).item()
        p = out.argmax(1)
        correct += (p == yb).sum().item()
        preds.append(p.cpu())
    return total_loss / len(X), 1 - correct / len(X), torch.cat(preds)


def train_one(X, y, tr, te, classes, cfg, device, tag):
    torch.manual_seed(cfg["seed"])
    model = build_model(cfg, X.shape[1], len(classes)).to(device)
    opt = make_optimizer(model, cfg)
    loss_fn = nn.CrossEntropyLoss()
    Xtr, ytr, Xte, yte = X[tr], y[tr], X[te], y[te]
    iters_per_epoch = math.ceil(len(Xtr) / cfg["batch_size"])
    hist = {"iter_loss": [], "train_loss": [], "test_loss": [], "train_err": [], "test_err": []}

    for ep in range(1, cfg["epochs"] + 1):
        model.train()
        perm = torch.randperm(len(Xtr))
        for i in range(0, len(Xtr), cfg["batch_size"]):
            b = perm[i:i + cfg["batch_size"]]
            xb, yb = Xtr[b], ytr[b]
            if cfg["augment"]:
                xb = augment(xb)
            xb, yb = xb.to(device), yb.to(device)
            opt.zero_grad()
            loss = loss_fn(model(xb), yb)
            loss.backward()
            opt.step()
            hist["iter_loss"].append(loss.item())
        trl, tre, _ = evaluate(model, Xtr, ytr, device)
        tel, tee, _ = evaluate(model, Xte, yte, device)
        for k, v in zip(["train_loss", "train_err", "test_loss", "test_err"], [trl, tre, tel, tee]):
            hist[k].append(v)
        print(f"[{tag}] epoch {ep:3d}/{cfg['epochs']}  iter {ep * iters_per_epoch:5d}  "
              f"train loss {trl:.4f} err {tre:.3f} | test loss {tel:.4f} err {tee:.3f}")

    _, _, preds = evaluate(model, Xte, yte, device)
    cm = np.zeros((len(classes), len(classes)), dtype=int)
    for t, p in zip(yte.numpy(), preds.numpy()):
        cm[t, p] += 1
    return model, hist, cm, iters_per_epoch


def plot_curves(hist, cfg, n_train, n_test, iters_per_epoch, path, title_extra=""):
    E = cfg["epochs"]
    total_iters = E * iters_per_epoch
    epochs = np.arange(1, E + 1)
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8))

    ax[0].plot(epochs, hist["train_err"], "o-", label="Training error")
    ax[0].plot(epochs, hist["test_err"], "s-", label="Test error")
    ax[0].set_xlabel("Epoch"); ax[0].set_ylabel("Error rate (1 - accuracy)")
    ax[0].set_title("Error vs epochs"); ax[0].grid(alpha=.3); ax[0].legend()
    top = ax[0].secondary_xaxis("top", functions=(lambda e: e * iters_per_epoch, lambda i: i / iters_per_epoch))
    top.set_xlabel("Iterations (mini-batch updates)")

    ax[1].plot(np.arange(1, total_iters + 1), hist["iter_loss"], alpha=.35, label="Mini-batch training loss")
    ax[1].plot(epochs * iters_per_epoch, hist["train_loss"], "o-", label="Training loss (end of epoch)")
    ax[1].plot(epochs * iters_per_epoch, hist["test_loss"], "s-", label="Test loss (end of epoch)")
    ax[1].set_xlabel("Iteration"); ax[1].set_ylabel("Cross-entropy loss")
    ax[1].set_title("Loss vs iterations"); ax[1].grid(alpha=.3); ax[1].legend()

    fig.suptitle(f"{title_extra}Epochs = {E} | batch size = {cfg['batch_size']} | "
                 f"iterations/epoch = ceil({n_train}/{cfg['batch_size']}) = {iters_per_epoch} | "
                 f"total iterations = {total_iters} | train/test = {n_train}/{n_test}", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def plot_kfold_mean(hists, cfg, path):
    E = cfg["epochs"]
    epochs = np.arange(1, E + 1)
    fig, ax = plt.subplots(figsize=(7, 4.8))
    for k in ("train_err", "test_err"):
        arr = np.array([h[k] for h in hists])
        m, s = arr.mean(0), arr.std(0)
        ax.plot(epochs, m, "o-" if k == "train_err" else "s-", label=f"Mean {k.replace('_err', '')} error")
        ax.fill_between(epochs, m - s, m + s, alpha=.2)
    ax.set_xlabel("Epoch"); ax.set_ylabel("Error rate"); ax.grid(alpha=.3); ax.legend()
    ax.set_title(f"{len(hists)}-fold cross-validation: mean +/- std error")
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


def plot_confusion(cm, classes, path):
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(classes))); ax.set_xticklabels(classes, rotation=40, ha="right")
    ax.set_yticks(range(len(classes))); ax.set_yticklabels(classes)
    for i in range(len(classes)):
        for j in range(len(classes)):
            ax.text(j, i, cm[i, j], ha="center", va="center", color="white" if cm[i, j] > cm.max() / 2 else "black")
    ax.set_xlabel("Predicted"); ax.set_ylabel("True"); ax.set_title("Confusion matrix (test set)")
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


def main():
    cfg = load_config()
    device = "cuda" if cfg["device"] == "auto" and torch.cuda.is_available() else \
             ("cpu" if cfg["device"] == "auto" else cfg["device"])
    out = cfg["output_dir"]
    os.makedirs(out, exist_ok=True)
    print("Configuration:\n" + json.dumps(cfg, indent=2))

    X, y, classes = load_images(cfg)
    print(f"\nLoaded {len(X)} images, shape {tuple(X.shape[1:])}, classes: {classes}  (device: {device})")

    model = build_model(cfg, X.shape[1], len(classes))
    rows, total = parameter_table(model, X.shape[1], cfg["img_size"])
    table = format_table(rows, total)
    print("\n" + table + "\n")
    with open(os.path.join(out, "parameters.txt"), "w", encoding="utf-8") as f:
        f.write(table + "\n")

    splits = stratified_indices(y, cfg)
    results, hists = [], []
    t0 = time.time()
    for i, (tr, te) in enumerate(splits, 1):
        tag = "holdout" if len(splits) == 1 else f"fold {i}/{len(splits)}"
        model, hist, cm, ipe = train_one(X, y, tr, te, classes, cfg, device, tag)
        suffix = "" if len(splits) == 1 else f"_fold{i}"
        plot_curves(hist, cfg, len(tr), len(te), ipe, os.path.join(out, f"curves{suffix}.png"),
                    "" if len(splits) == 1 else f"Fold {i} | ")
        plot_confusion(cm, classes, os.path.join(out, f"confusion_matrix{suffix}.png"))
        torch.save({"state_dict": model.state_dict(), "config": cfg, "classes": classes},
                   os.path.join(out, f"model{suffix}.pt"))
        results.append({"fold": i, "n_train": len(tr), "n_test": len(te),
                        "final_train_error": hist["train_err"][-1], "final_test_error": hist["test_err"][-1],
                        "test_accuracy": 1 - hist["test_err"][-1], "confusion_matrix": cm.tolist()})
        hists.append(hist)

    if len(splits) > 1:
        plot_kfold_mean(hists, cfg, os.path.join(out, "curves_kfold_mean.png"))
    summary = {
        "config": cfg, "classes": classes, "total_parameters": total,
        "iterations_per_epoch": ipe, "total_iterations": ipe * cfg["epochs"],
        "runs": results,
        "mean_test_accuracy": float(np.mean([r["test_accuracy"] for r in results])),
        "std_test_accuracy": float(np.std([r["test_accuracy"] for r in results])),
        "training_time_s": round(time.time() - t0, 1),
    }
    with open(os.path.join(out, "results.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(f"\nTotal parameters: {total:,}")
    print(f"Iterations: {ipe}/epoch x {cfg['epochs']} epochs = {ipe * cfg['epochs']}")
    print(f"Test accuracy: {summary['mean_test_accuracy']:.4f}"
          + (f" +/- {summary['std_test_accuracy']:.4f} (mean over {len(splits)} folds)" if len(splits) > 1 else ""))
    print(f"Outputs written to {out}/  ({summary['training_time_s']} s)")


if __name__ == "__main__":
    main()
