"""Reproduce Phase 0 document checks and synthetic counterexamples; no provider access."""
from __future__ import annotations

import copy
import hashlib
import json
import re
import sqlite3
import unittest
from datetime import date, datetime, timedelta, timezone
from fractions import Fraction
from pathlib import Path
from statistics import mean
from zoneinfo import ZoneInfo

from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "docs" / "phase-0"
NY = ZoneInfo("America/New_York")


def market(local):
    return datetime.fromisoformat(local).replace(tzinfo=NY).astimezone(timezone.utc)


def fixture_range(high, low):
    if high is None or low is None:
        return None
    high, low = Fraction(high), Fraction(low)
    return (high - low) / low if 0 < low <= high else None


def fixture_range_as_of(versions, read):
    eligible = [(revision, high, low) for revision, usable, high, low in versions if usable <= read]
    if not eligible:
        return None
    latest = max(revision for revision, _, _ in eligible)
    prices = {(high, low) for revision, high, low in eligible if revision == latest}
    return fixture_range(*prices.pop()) if len(prices) == 1 else None


def threshold(history, target, cutoff):
    """Fixture dates are consecutive venue-session ordinals, including missing slots."""
    values = [fixture_range_as_of(history.get(session, []), cutoff) for session in range(target - 60, target)]
    return None if None in values else sorted(values)[53]


def bound_session(known_opens, cutoff):
    return min((instant for instant in known_opens if instant > cutoff), default=None)


def horizon_status(cutoff, actual_target_open, actual_opens, *, cancelled=False, complete=True):
    if cancelled:
        return "cancelled"
    if actual_target_open is None:
        return "unverified_target_open"
    if actual_target_open <= cutoff:
        return "target_open_not_after_cutoff"
    if not complete or actual_target_open not in actual_opens:
        return "unverified_next_session"
    if any(cutoff < instant < actual_target_open for instant in actual_opens):
        return "intervening_session"
    return "confirmed"


def expected_decisions():
    counts = dict(PROD=7, UNIV=4, TIME=4, LABEL=5, DATA=1, EVAL=6, OUT=1, CONS=2)
    return {f"{group}-{i:02}" for group, count in counts.items() for i in range(1, count + 1)}


def heading_anchors(content):
    anchors = set()
    for heading in re.findall(r"^#{1,6} (.+)$", content, re.M):
        anchors.add(re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-"))
    return anchors


class PhaseZeroAudit(unittest.TestCase):
    def test_document_links_tables_and_decisions(self):
        links = 0
        tables = 0
        files = sorted(PHASE.glob("*.md"))
        sources = files + [ROOT / name for name in (
            "README.md", "MarketPulse_Phase_Checklist_and_Assurance_Plan.md", "CONTEXT.md",
            "MarketPulse_Project_Guide.md")]
        for path in sources:
            content = path.read_text(encoding="utf-8")
            width = None
            fenced = False
            for line in content.splitlines():
                if line.startswith("~~~") or line.startswith(chr(96) * 3):
                    fenced = not fenced
                if fenced:
                    continue
                if path in files:
                    if line.startswith("|"):
                        columns = len(re.split(r"(?<!\\)\|", line)) - 2
                        if width is None:
                            tables += 1
                            width = columns
                        self.assertEqual(columns, width, f"{path.name}: {line[:65]}")
                    else:
                        width = None
                for link in re.findall(r"\[[^]\n]+\]\(([^)\s]+)\)", line):
                    if "://" in link or link.startswith("mailto:"):
                        continue
                    name, _, anchor = link.partition("#")
                    target = path.parent / name if name else path
                    self.assertTrue(target.is_file(), f"{path.name}: {link}")
                    if anchor:
                        self.assertIn(anchor, heading_anchors(target.read_text(encoding="utf-8")), link)
                    links += 1
        log = (PHASE / "DECISION_LOG.md").read_text(encoding="utf-8")
        decisions = re.findall(r"^\| ([A-Z]+-\d\d) · (?:ACCEPTED|PROPOSED|PROVISIONAL|UNRESOLVED)", log, re.M)
        self.assertCountEqual(decisions, expected_decisions())
        audit = (PHASE / "PHASE_0_AUDIT.md").read_text(encoding="utf-8")
        findings = set(re.findall(r"^\| ([PUTLEO]-\d\d) (?:MEDIUM|HIGH|BLOCKER) \|", audit, re.M))
        self.assertEqual(findings, set("P-01 U-01 T-01 T-02 L-01 L-02 E-01 E-02 E-03 E-04 O-01 O-02".split()))
        self.assertEqual(set(re.findall(r"^\| (A-0[1-8]) \|", audit, re.M)), {f"A-{i:02}" for i in range(1, 9)})
        self.assertCountEqual(re.findall(r"^\| G(\d\d) · .+? \| (?:PASS|FAIL|NOT VERIFIED) \|", audit, re.M),
                              [f"{i:02}" for i in range(1, 16)])
        print(f"\n{links} local links/anchors, {tables} Phase 0 tables, {len(decisions)} decisions, {len(findings)} findings, 15 gates")

    def test_calendar_news_and_vintage(self):
        for cutoff, opening, utc_hours in [
            ("2026-03-06T18:00", "2026-03-09T09:30", (23, 13)),
            ("2026-10-30T18:00", "2026-11-02T09:30", (22, 14)),
            ("2026-11-25T18:00", "2026-11-27T09:30", (23, 14)),
        ]:
            origin, target = market(cutoff), market(opening)
            self.assertEqual((origin.hour, target.hour), utc_hours)
            schedule = [origin - timedelta(hours=8), target, target + timedelta(days=3)]
            self.assertEqual(bound_session(schedule, origin), target)
        close = market("2026-11-27T13:00")
        self.assertEqual((close + timedelta(minutes=15)).isoformat(), "2026-11-27T18:15:00+00:00")
        self.assertEqual(close + timedelta(hours=24), market("2026-11-28T13:00"))
        cutoff = market("2026-11-25T18:00")
        tick = timedelta(microseconds=1)
        def eligible(publication, receipt, durable, release):
            return max(publication, receipt, durable, release) <= cutoff
        self.assertTrue(eligible(cutoff, cutoff, cutoff, cutoff))
        for late_field in range(4):
            times = [cutoff] * 4
            times[late_field] += tick
            self.assertFalse(eligible(*times))
        versions = [(1, cutoff - tick), (2, cutoff + tick)]
        self.assertEqual(max(version for version, usable in versions if usable <= cutoff), 1)
        self.assertGreater(market("2026-11-30T08:00"), market("2026-11-27T18:00"))
        story = market("2026-11-25T17:30")
        self.assertTrue(market("2026-11-25T16:15") < story <= cutoff)

    def test_reinstated_cancelled_and_unverified_horizons(self):
        fri, mon = market("2026-11-20T18:00"), market("2026-11-23T18:00")
        monday, tuesday = market("2026-11-23T09:30"), market("2026-11-24T09:30")
        issued = {fri: bound_session([tuesday], fri), mon: bound_session([monday, tuesday], mon)}
        actual = [monday, tuesday]
        self.assertEqual(list(issued.values()), [tuesday, tuesday])
        self.assertEqual([horizon_status(t, s, actual) for t, s in issued.items()],
                         ["intervening_session", "confirmed"])
        self.assertEqual(horizon_status(fri, tuesday, [], cancelled=True), "cancelled")
        self.assertEqual(horizon_status(fri, tuesday, [], complete=False), "unverified_next_session")
        self.assertEqual(horizon_status(fri, tuesday, [monday]), "unverified_next_session")
        self.assertEqual(horizon_status(fri, None, []), "unverified_target_open")
        self.assertEqual(horizon_status(fri, fri, []), "target_open_not_after_cutoff")

    def test_universe_as_known(self):
        # Issue, entry, exclusive exit (if known), approval knowledge.
        entries = [("old", 1, 1), ("new", 4, 3), ("late", 2, 5)]
        exits = {"old": (4, 3)}
        def members(session, cutoff):
            included = {issue for issue, entry, known in entries if known <= cutoff and entry <= session}
            return included - {issue for issue, (end, known) in exits.items() if known <= cutoff and end <= session}
        self.assertEqual(members(3, 2), {"old"})
        self.assertEqual(members(4, 3), {"new"})
        self.assertNotIn("late", members(4, 3))
        self.assertIn("late", members(6, 5))

    def test_target_and_revision_fixtures(self):
        price_range = fixture_range
        highs = [102] * 53 + [104] + [106] * 6
        history = {i: [(1, 0, high, 100)] for i, high in enumerate(highs)}
        history[60] = history[61] = [(1, 0, 300, 100)]
        b = threshold(history, 60, 5)
        self.assertEqual(b, Fraction(1, 25))
        self.assertEqual([int(price_range(h, 100) > b) for h in (105, 104, 103, 300)], [1, 0, 0, 1])
        self.assertEqual(price_range("52.50", 50), price_range(105, 100))
        self.assertEqual(price_range(26, 25), b)
        self.assertEqual(price_range(100, 100), 0)
        self.assertIsNone(price_range(100, 0))
        self.assertIsNone(price_range(99, 100))
        history[53].append((2, 6, 110, 100))
        self.assertEqual(threshold(history, 60, 5), b)
        self.assertEqual(threshold(history, 60, 6), Fraction(3, 50))
        history[53].append((3, 6, None, None))
        self.assertIsNone(threshold(history, 60, 6))
        history.pop(53)
        history[-1] = [(1, 0, 104, 100)]
        self.assertIsNone(threshold(history, 60, 6))
        trades = [(100, True), (105, True), (130, False)]
        valid = [price for price, eligible in trades if eligible]
        self.assertEqual(price_range(max(valid), min(valid)), Fraction(1, 20))
        self.assertEqual(price_range(130, 100), Fraction(3, 10))
        # Two target vintages share the original, frozen threshold.
        end = market("2026-11-27T13:00") + timedelta(hours=24)
        revisions = [(end, 105), (end + timedelta(microseconds=1), 104)]
        for read, expected_event in zip((when for when, _ in revisions), (1, 0)):
            latest_high = max((when, high) for when, high in revisions if when <= read)[1]
            self.assertEqual(int(price_range(latest_high, 100) > b), expected_event)

    def test_independent_normalized_label_replay(self):
        # Synthetic normalized aggregate revisions only. Sessions and instants are
        # ordered fixture keys. Prices in each row share an exact integer scale.
        # The SQL oracle uses integer cross-products and counts, independent of
        # Fraction sorting. All fixture products fit SQLite's signed integers.
        oracle = """
            WITH eligible AS (
                SELECT *, max(revision) OVER (PARTITION BY session) AS latest
                FROM prices
                WHERE issue = 'A' AND venue = 'XNYS' AND session BETWEEN 0 AND 60
                    AND usable <= CASE WHEN session < 60 THEN :cutoff ELSE :vintage END
            ), versions AS (
                SELECT DISTINCT session, high, low FROM eligible WHERE revision = latest
            ), observed AS (
                SELECT session, max(high) - max(low) AS num, max(low) AS den
                FROM versions GROUP BY session
                HAVING count(*) = 1 AND max(low) > 0 AND max(high) >= max(low)
            ), history AS (
                SELECT * FROM observed WHERE session < 60
            ), threshold_at_origin AS (
                SELECT num, den FROM history AS h
                WHERE (SELECT count(*) FROM history) = 60
                    AND (SELECT count(*) FROM history WHERE num*h.den < h.num*den) < 54
                    AND (SELECT count(*) FROM history WHERE num*h.den <= h.num*den) >= 54
                ORDER BY session LIMIT 1
            )
            SELECT t.num, t.den, b.num, b.den, t.num*b.den > b.num*t.den
            FROM (SELECT 1)
            LEFT JOIN observed AS t ON t.session = 60
            LEFT JOIN threshold_at_origin AS b ON 1
        """
        prices = {i: [(1, 1, h, 100)] for i, h in enumerate([102] * 53 + [104] + [106] * 6)}
        prices[53].append((2, 6, 110, 100))
        prices[60] = [(1, 8, 105, 100), (1, 8, 105, 100), (2, 9, 26, 25)]
        prices[-1] = prices[61] = [(1, 1, 999, 1)]
        four_pct, five_pct, six_pct = Fraction(4, 100), Fraction(5, 100), Fraction(6, 100)
        # Expected order is target range, frozen threshold, then event. Each
        # case starts with the same tape; additions represent later evidence.
        cases = [
            ("first", 5, 8, {}, (five_pct, four_pct, 1)),
            ("revised target ties exactly", 5, 9, {}, (four_pct, four_pct, 0)),
            ("history correction at cutoff", 6, 8, {}, (five_pct, six_pct, 0)),
            ("target unavailable at vintage", 5, 7, {}, (None, four_pct, None)),
            ("retracted history", 5, 8, {1: (2, 5, None, None)}, (five_pct, None, None)),
            ("conflicting latest history", 5, 8, {1: (1, 4, 109, 100)}, (five_pct, None, None)),
            ("conflicting extrema with equal range", 5, 8, {1: (1, 4, 51, 50)}, (five_pct, None, None)),
            ("invalid target", 5, 8, {60: (2, 8, 100, 0)}, (None, four_pct, None)),
            ("ambiguous target", 5, 8, {60: (1, 8, 106, 100)}, (None, four_pct, None)),
            ("target extreme", 5, 8, {60: (2, 8, 300, 100)}, (Fraction(2), four_pct, 1)),
        ]
        for name, cutoff, vintage, additions, expected in cases:
            with self.subTest(case=name), sqlite3.connect(":memory:") as conn:
                rows = {key: versions.copy() for key, versions in prices.items()}
                for session, change in additions.items():
                    rows[session].append(change)
                tape = [("A", "XNYS", s, *r) for s, versions in rows.items() for r in versions]
                tape.extend([("B", "XNYS", 60, 99, 1, 999, 1), ("A", "XNAS", 53, 99, 1, 999, 1)])
                history = {}
                for issue, venue, session, revision, when, high, low in tape:
                    if (issue, venue) == ("A", "XNYS"):
                        history.setdefault(session, []).append((revision, when, high, low))
                b = threshold(history, 60, cutoff)
                y = fixture_range_as_of(history[60], vintage)
                event = int(y > b) if y is not None and b is not None else None
                self.assertEqual((y, b, event), expected)

                conn.execute("CREATE TABLE prices(issue, venue, session, revision, usable, high, low)")
                conn.executemany("INSERT INTO prices VALUES (?, ?, ?, ?, ?, ?, ?)", tape)
                num, den, b_num, b_den, z = conn.execute(oracle, {"cutoff": cutoff, "vintage": vintage}).fetchone()
                self.assertEqual((Fraction(num, den) if den else None,
                                  Fraction(b_num, b_den) if b_den else None, z), expected)

    def test_output_schema_and_example(self):
        def read(name):
            return json.loads((ROOT / "docs" / name).read_text(encoding="utf-8"))
        schema = read("forecast-output.schema.json")
        example = read("forecast-output.example.json")
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema, format_checker=FormatChecker())
        validator.validate(example)
        self.assertEqual(market("2026-11-25T18:00"), datetime.fromisoformat(example["cutoff_utc"]))
        self.assertEqual(example["target_session_date"], "2026-11-27")
        self.assertEqual(example["target_session_type"], "early_close")
        for field, value in [("market_timezone", "EST"), ("target_session_type", "holiday"),
                             ("target_session_date", "2026-02-30"), ("model_version", "pre-model")]:
            self.assertFalse(validator.is_valid({**example, field: value}), field)
        for change in [dict(probability=1.2), dict(observed_label=0),
                       dict(status="unavailable", probability=0, reason="missing_input"),
                       dict(status="unavailable", probability=None, reason="missing_input", calibration_version="v1")]:
            self.assertFalse(validator.is_valid({**example, "event": {**example["event"], **change}}))
        partial = copy.deepcopy(example)
        partial["event"].update(status="unavailable", probability=None, reason="insufficient_history")
        validator.validate(partial)
        self.assertIsNotNone(partial["continuous"]["value"])
        # Independent synthetic calendar and clock bindings for this example.
        def timing_matches(row):
            cutoff = datetime.fromisoformat(row["cutoff_utc"])
            return (cutoff == market("2026-11-25T18:00")
                    and cutoff <= datetime.fromisoformat(row["created_at_utc"])
                    and datetime.fromisoformat(row["feature_as_of_utc"]) <= cutoff
                    and row["target_session_date"] == "2026-11-27")
        self.assertTrue(timing_matches(example))
        for field, value in [("created_at_utc", "2026-11-25T22:59:00Z"),
                             ("feature_as_of_utc", "2026-11-25T23:00:01Z"),
                             ("target_session_date", "2026-11-26")]:
            changed = {**example, field: value}
            validator.validate(changed)
            self.assertFalse(timing_matches(changed))

    def test_market_only_dependencies_and_reason_precedence(self):
        # Synthetic range-persistence and historical-prevalence profiles.
        close = market("2026-11-25T16:00")
        cutoff = market("2026-11-25T18:00")
        def assess(profile, through, usable, sessions, training_labels):
            failures = []
            if profile is None or through is None or usable is None or usable > cutoff:
                failures.append("availability_unverified")
            if through is not None and through < close:
                failures.append("stale_input")
            if profile is not None and (sessions < profile["sessions"]
                                        or training_labels < profile["labels"]):
                failures.append("insufficient_history")
            return failures
        persistence = {"sessions": 1, "labels": 0}
        prevalence = {"sessions": 60, "labels": 1}
        for profile in (persistence, prevalence):
            self.assertEqual(assess(profile, close, cutoff, 60, 1), [])
        self.assertEqual(assess(persistence, close, cutoff, 59, 1), [])
        self.assertEqual(assess(prevalence, close, cutoff, 59, 1), ["insufficient_history"])
        self.assertEqual(assess(prevalence, close, cutoff, 60, 0), ["insufficient_history"])
        early = close - timedelta(minutes=5)
        self.assertEqual(assess(prevalence, early, cutoff, 59, 1),
                         ["stale_input", "insufficient_history"])
        self.assertEqual(assess(None, close, cutoff, 60, 1), ["availability_unverified"])
        self.assertEqual(assess(persistence, close, cutoff + timedelta(seconds=1), 1, 0),
                         ["availability_unverified"])

    def test_outcome_join(self):
        with sqlite3.connect(":memory:") as conn:
            conn.execute("CREATE TABLE forecast(series, issue, policy, cutoff, version, vintage, venue, session, manifest)")
            conn.execute("CREATE TABLE outcome(series, issue, policy, cutoff, version, vintage, venue, session, manifest, z)")
            forecasts = [("live", "X", "A", 1615, "v1", "first", "XNYS", 3, "a"),
                         ("live", "X", "B", 1800, "v1", "first", "XNYS", 3, "b")]
            outcomes = [(*row, z) for row, z in zip(forecasts, (1, 0))]
            conn.executemany("INSERT INTO forecast VALUES (?,?,?,?,?,?,?,?,?)", forecasts)
            conn.executemany("INSERT INTO outcome VALUES (?,?,?,?,?,?,?,?,?,?)", outcomes)
            short = "SELECT COUNT(*) FROM forecast JOIN outcome USING (issue,venue,session,version)"
            self.assertEqual(conn.execute(short).fetchone(), (4,))
            full = """SELECT f.policy, o.series, o.z, o.manifest, f.manifest, o.venue, f.venue, o.session, f.session
                      FROM forecast f LEFT JOIN outcome o USING (series,issue,policy,cutoff,version,vintage)
                      ORDER BY f.policy"""
            conn.execute("INSERT INTO outcome SELECT 'replay',issue,policy,cutoff,version,vintage,venue,session,manifest,1-z FROM outcome WHERE series='live'")
            conn.execute("INSERT INTO outcome SELECT series,issue,policy,cutoff,version,'revised',venue,session,manifest,1-z FROM outcome WHERE series='live' AND vintage='first'")
            def score():
                result = {}
                for key, series, z, actual, expected, venue, bound_venue, date, bound_date in conn.execute(full):
                    binding_matches = (actual, venue, date) == (expected, bound_venue, bound_date)
                    if key in result or (series is not None and not binding_matches):
                        raise ValueError("ambiguous or incompatible outcome")
                    result[key] = z
                return result
            self.assertEqual(score(), {"A": 1, "B": 0})
            conn.execute("UPDATE outcome SET manifest=NULL WHERE series='live' AND vintage='first' AND policy='A'")
            with self.assertRaises(ValueError):
                score()
            conn.execute("UPDATE outcome SET manifest='wrong' WHERE series='live' AND vintage='first' AND policy='A'")
            with self.assertRaises(ValueError):
                score()
            conn.execute("DELETE FROM outcome WHERE series='live' AND vintage='first' AND policy='A'")
            self.assertEqual(score(), {"A": None, "B": 0})
            conn.execute("INSERT INTO outcome SELECT * FROM outcome WHERE series='live' AND vintage='first'")
            with self.assertRaises(ValueError):
                score()

    def test_approved_pilot_and_manifest_bindings(self):
        config_dir = ROOT / "configs"
        policy = json.loads((config_dir / "forecast.yaml").read_bytes())
        roster_bytes = (config_dir / "universe.yaml").read_bytes()
        roster = json.loads(roster_bytes)
        trial_bytes = (PHASE / "prospective-split-2027-v1.json").read_bytes()
        self.assertEqual(hashlib.sha256(roster_bytes).hexdigest(), policy["universe_sha256"])
        self.assertEqual(hashlib.sha256(trial_bytes).hexdigest(), policy["split_sha256"])
        self.assertEqual(json.loads(trial_bytes)["id"], policy["split"])
        self.assertEqual(roster["id"], policy["universe"])
        self.assertEqual(roster["listing_venue"], "XNYS")
        self.assertEqual(policy["origin"], "18:00:00")
        self.assertEqual(policy["timezone"], "America/New_York")
        self.assertIsNone(policy["market_source"])
        cutoff = market(f"{roster['first_origin_date']}T{policy['origin']}")
        self.assertLess(datetime.fromisoformat(roster["decision_known_by_utc"]), cutoff)
        self.assertEqual(cutoff.isoformat(), "2026-11-20T23:00:00+00:00")
        self.assertEqual(roster["entry_target_inclusive"], "2026-11-23")
        self.assertEqual({row["ticker"] for row in roster["issues"]}, {"CAT", "KO"})
        for field in ("issue_id", "issuer_cik", "identity_source"):
            self.assertEqual(len({row[field] for row in roster["issues"]}), 2)
        self.assertTrue(all(row["reason"] for row in roster["issues"]))
        self.assertEqual(policy["schema_version"], "0.1.0")

    def test_reserved_prospective_dates(self):
        trial = json.loads((PHASE / "prospective-split-2027-v1.json").read_text(encoding="utf-8"))
        closures = set(trial["calendar"]["scheduled_closures_in_span"])
        periods = [trial["warmup"], *trial["blocks"]]
        all_sessions = []
        for period in periods:
            first, last = (date.fromisoformat(period[field]) for field in ("start", "end"))
            days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
            sessions = [d for d in days if d.weekday() < 5 and d.isoformat() not in closures]
            self.assertEqual((sessions[0], sessions[-1]), (first, last))
            self.assertEqual(len(sessions), period["scheduled_sessions"])
            all_sessions.extend(sessions)
        self.assertEqual(all_sessions, sorted(set(all_sessions)))
        self.assertEqual(len(all_sessions), 260)
        for fold in trial["folds"]:
            block = fold["evaluate"]
            self.assertEqual(fold["prefix"], list(range(1, block)))
            target = date.fromisoformat(trial["blocks"][block - 1]["start"])
            origin = all_sessions[all_sessions.index(target) - 1]
            fit = datetime.fromisoformat(fold["fit_as_of_utc"])
            self.assertEqual(fit.astimezone(NY).date(), origin)
            for clock in ("16:15", "18:00"):
                self.assertLess(fit, market(f"{origin}T{clock}"))
        self.assertEqual(trial["blocks"][-1]["start"], "2027-10-18")
        self.assertEqual(trial["blocks"][-1]["end"], "2027-12-13")

    def test_evaluation_fixtures(self):
        def blocks(dates):
            return [dates[j*len(dates)//5:(j+1)*len(dates)//5] for j in range(5)]
        for length, start in [(100, 81), (125, 101), (103, 83)]:
            dates = list(range(1, length + 1))
            folds = blocks(dates)
            self.assertEqual(sum(folds, []), dates)
            self.assertEqual(folds[-1][0], start)
        inner = market("2026-11-16T18:00")
        maturity = market("2026-11-16T16:00") + timedelta(hours=24)
        outer = market("2026-12-01T18:00")
        prior_labels = {"Friday": market("2026-11-14T16:00"), "Monday": maturity}
        self.assertEqual([key for key, ready in prior_labels.items() if ready <= inner], ["Friday"])
        self.assertEqual([key for key, ready in prior_labels.items() if ready <= outer], ["Friday", "Monday"])
        # The available shortlist includes unknown outcomes.
        rows = [("B", 0.8, 1), ("A", 0.9, None)]
        ranked = sorted(rows, key=lambda row: (-row[1], row[0]))
        self.assertEqual(ranked[0][0], "A")
        self.assertEqual([r for r in ranked if r[2] is not None][0][0], "B")
        self.assertEqual((Fraction(9,90), Fraction(90,100), Fraction(9,100)),
                         (Fraction(1,10), Fraction(9,10), Fraction(9,100)))
        rates = [Fraction(1,1), Fraction(0,99)]
        pooled = Fraction(1+1, 100+2)
        self.assertEqual(mean(rates), Fraction(1,2))
        def brier(p):
            return mean([(p - z)**2 for z in rates])
        self.assertGreater(brier(pooled), brier(mean(rates)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
