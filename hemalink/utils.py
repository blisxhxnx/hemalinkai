"""Shared utilities: seeding, JSON IO, hardware info, small helpers."""
from __future__ import annotations

import json
import os
import platform
import random
from pathlib import Path

import numpy as np


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)
    try:
        import torch
        torch.manual_seed(seed)
    except ImportError:
        pass


def hardware_info() -> dict:
    info = {"platform": platform.platform(), "python": platform.python_version(),
            "cpu_count": os.cpu_count()}
    try:
        import torch
        info["torch"] = torch.__version__
        info["cuda"] = torch.cuda.is_available()
    except ImportError:
        info["torch"] = None
    return info


def _default(o):
    if isinstance(o, np.floating):
        return float(o)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(str(type(o)))


def save_json(obj, path):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=_default), encoding="utf-8")


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def df_to_md(df, floatfmt=".4f") -> str:
    cols = list(df.columns)
    def fmt(v):
        return format(v, floatfmt) if isinstance(v, float) else ("" if v is None else str(v))
    head = "| " + " | ".join(map(str, cols)) + " |"
    sep = "| " + " | ".join("---" for _ in cols) + " |"
    rows = ["| " + " | ".join(fmt(v) for v in r) + " |"
            for r in df.itertuples(index=False, name=None)]
    return "\n".join([head, sep] + rows)


def jains_fairness_index(x) -> float:
    """Jain's fairness index in [1/n, 1]; 1 = perfectly equal utilisation."""
    x = np.asarray(x, dtype=float)
    if x.sum() == 0:
        return 1.0
    return float((x.sum() ** 2) / (len(x) * np.sum(x ** 2) + 1e-12))
