"""Pre-declared random search over LightGBM hyperparameters (fixed budget and seed)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np


def sample_configs(n: int, seed: int, ranges: dict[str, Any]) -> list[dict[str, Any]]:
    """Log-uniform for num_leaves, learning_rate and min_data_in_leaf; uniform otherwise."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        def logu(lo: float, hi: float) -> float:
            return float(math.exp(rng.uniform(math.log(lo), math.log(hi))))
        nl = ranges["num_leaves"]
        lr = ranges["learning_rate"]
        md = ranges["min_data_in_leaf"]
        ff = ranges["feature_fraction"]
        l2 = ranges["lambda_l2"]
        out.append({"config_id": f"g{i:02d}",
                    "num_leaves": int(round(logu(nl[0], nl[1]))),
                    "learning_rate": round(logu(lr[0], lr[1]), 6),
                    "min_data_in_leaf": int(round(logu(md[0], md[1]))),
                    "feature_fraction": round(float(rng.uniform(ff[0], ff[1])), 4),
                    "lambda_l2": round(float(rng.uniform(l2[0], l2[1])), 4)})
    return out


def strip_id(cfg: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in cfg.items() if k != "config_id"}
