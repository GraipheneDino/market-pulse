"""Normalisation and near-duplicate detection for news headlines.

Exact keys are deterministic strings. Near-duplicates use MinHash over word shingles with
LSH banding; candidate pairs are confirmed by exact Jaccard. The similarity threshold is a
PROPOSED value (D-030) until validated on a hand-labelled sample.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from collections import defaultdict
from itertools import combinations
from urllib.parse import urlsplit, urlunsplit

import numpy as np

_NON_ALNUM = re.compile(r"[^0-9a-z]+")
_MERSENNE = (1 << 61) - 1


def normalize_title(title: str | None) -> str:
    if not title:
        return ""
    t = unicodedata.normalize("NFKC", title).casefold()
    return _NON_ALNUM.sub(" ", t).strip()


def normalize_url(url: str | None) -> str:
    if not url:
        return ""
    parts = urlsplit(url.strip())
    host = parts.netloc.lower().removeprefix("www.")
    path = parts.path.rstrip("/").removesuffix("/amp")
    return urlunsplit(("https", host, path, "", ""))


def shingles(norm_title: str, k: int = 2) -> set[str]:
    words = norm_title.split()
    if len(words) < k:
        return {norm_title} if norm_title else set()
    return {" ".join(words[i : i + k]) for i in range(len(words) - k + 1)}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


def _h64(s: str) -> int:
    return int.from_bytes(hashlib.blake2b(s.encode(), digest_size=8).digest(), "little") % _MERSENNE


class MinHasher:
    def __init__(self, num_perm: int = 64, seed: int = 20261216) -> None:
        rng = np.random.default_rng(seed)
        self.a = rng.integers(1, _MERSENNE, size=num_perm, dtype=np.uint64).astype(object)
        self.b = rng.integers(0, _MERSENNE, size=num_perm, dtype=np.uint64).astype(object)
        self.num_perm = num_perm

    def signature(self, sh: set[str]) -> tuple[int, ...]:
        if not sh:
            return tuple([_MERSENNE] * self.num_perm)
        xs = [_h64(s) for s in sh]
        return tuple(min((int(a) * x + int(b)) % _MERSENNE for x in xs) for a, b in zip(self.a, self.b))


def near_duplicate_pairs(
    titles: list[str], threshold: float = 0.8, num_perm: int = 64, bands: int = 16, seed: int = 20261216
) -> list[tuple[int, int, float]]:
    """Return (i, j, jaccard) pairs with exact Jaccard >= threshold among LSH candidates.

    Exact-normalised duplicates are included (jaccard 1.0).
    """
    rows = num_perm // bands
    mh = MinHasher(num_perm, seed)
    shs = [shingles(normalize_title(t)) for t in titles]
    buckets: dict[tuple[int, tuple[int, ...]], list[int]] = defaultdict(list)
    for i, sh in enumerate(shs):
        if not sh:
            continue
        sig = mh.signature(sh)
        for b in range(bands):
            buckets[(b, sig[b * rows : (b + 1) * rows])].append(i)
    cand: set[tuple[int, int]] = set()
    for members in buckets.values():
        if 1 < len(members) <= 500:  # cap pathological buckets (boilerplate headlines)
            cand.update(combinations(sorted(members), 2))
    out = []
    for i, j in sorted(cand):
        s = jaccard(shs[i], shs[j])
        if s >= threshold:
            out.append((i, j, s))
    return out
