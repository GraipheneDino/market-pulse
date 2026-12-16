from marketpulse.audit.dedup import jaccard, near_duplicate_pairs, normalize_title, normalize_url, shingles


def test_normalize_title() -> None:
    assert normalize_title("  Apple's Q3: Beats!  ") == "apple s q3 beats"
    assert normalize_title(None) == ""


def test_normalize_url() -> None:
    assert normalize_url("HTTP://www.Nasdaq.com/articles/x/?utm=1#frag") == "https://nasdaq.com/articles/x"
    assert normalize_url("https://www.benzinga.com/a/b/amp") == "https://benzinga.com/a/b"


def test_jaccard_and_shingles() -> None:
    a, b = shingles("a b c d"), shingles("a b c e")
    assert jaccard(a, b) == 2 / 4


def test_near_duplicates_found_and_distinct_titles_not() -> None:
    titles = [
        "UBS Maintains Neutral on Agilent Technologies, Raises Price Target to $87",
        "UBS maintains neutral on Agilent Technologies raises price target to $87",   # exact after normalise
        "UBS Maintains Neutral on Agilent Technologies, Raises Price Target to $88",  # near
        "Tesla announces new factory in Texas",
    ]
    pairs = {(i, j) for i, j, _ in near_duplicate_pairs(titles, threshold=0.75)}
    assert (0, 1) in pairs
    assert (0, 2) in pairs
    assert not any(3 in p for p in pairs)


def test_minhash_is_deterministic() -> None:
    t = ["alpha beta gamma delta", "alpha beta gamma delta epsilon", "zeta eta theta"]
    assert near_duplicate_pairs(t, 0.5) == near_duplicate_pairs(t, 0.5)
