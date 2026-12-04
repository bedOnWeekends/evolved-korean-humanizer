"""Human review, paired comparisons and gate reporting for offline evaluation."""
import hashlib
import itertools
import math
from pathlib import Path
import random
import statistics
from collections import Counter, defaultdict

AXES = ("meaning", "facts", "naturalness", "genre", "voice", "restraint", "instructions")
QUALITY = ("naturalness", "genre", "restraint")
METRICS = ("latency_ms", "input_tokens", "output_tokens", "reference_tokens", "extra_calls")
HOSTS = {
    "codex-local": ("PK01", "PK02", "PK03", "PK04", "PK07"),
    "codex-cloud": ("PK02", "PK04", "PK05", "PK07"),
    "chatgpt-chat": ("PK02", "PK04", "PK06", "PK07"),
    "chatgpt-work": ("PK02", "PK04", "PK06", "PK07"),
}


def mapping(value, name):
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be an object")
    return value


def blind(seed, case_id, arm, repeat, kind):
    payload = f"{seed}|{case_id}|{arm}|{repeat}|{kind}".encode()
    return hashlib.sha256(payload).hexdigest()[:20]


def winner(row):
    """Decode the blinded side only after both independent ballots are saved."""
    if row["choice"] == "tie":
        return 0.5
    personal_side = "AB"[int(row["blind_key"], 16) % 2]
    return float(row["choice"] == personal_side)


def key(row):
    return row["case_id"], row.get("arm", row.get("comparator")), row["repeat"]


def classify(cases, regressions, manifest, outputs, ratings):
    """Collect only valid independent votes; malformed exports never count as votes."""
    by_id = {c["id"]: c for c in cases + regressions}
    main = {c["id"] for c in cases}
    complete = {key(o) for o in outputs if isinstance(o, dict) and o.get("status") == "ok" and type(o.get("repeat")) is int
                and isinstance(o.get("case_id"), str) and isinstance(o.get("arm"), str)}
    roster = manifest.get("raters", {})
    roster = roster if isinstance(roster, dict) else {}
    groups = defaultdict(list)
    errors, missing = [], []
    for idx, row in enumerate(ratings, 1):
        tag = f"ratings.jsonl:{idx}"
        if not isinstance(row, dict):
            errors.append(f"{tag}: expected object")
            continue
        kind = row.get("kind")
        cid = row.get("case_id")
        arm = row.get("comparator") if kind == "pair" else row.get("arm")
        rep, rater = row.get("repeat"), row.get("rater")
        if not all(isinstance(v, str) for v in (kind, cid, arm, rater)) or type(rep) is not int:
            errors.append(f"{tag}: invalid rating identity")
            continue
        identity = (cid, arm, rep)
        group = (kind, *identity)
        if (cid not in by_id or identity not in complete or
                kind not in ("score", "pair", "adjudication", "regression") or
                (kind == "regression") == (cid in main) or
                (kind == "pair" and (arm == "personal" or (cid, "personal", rep) not in complete))):
            errors.append(f"{tag}: rating is outside the observed comparison")
            continue
        lang = by_id[cid]["language"]
        person = roster.get(rater, {})
        if (not isinstance(person, dict) or person.get("type") != "human" or
                not isinstance(person.get("languages"), list) or lang not in person["languages"] or person.get("independent") is not True):
            errors.append(f"{tag}: missing qualified independent human rater")
            continue
        blind_kind = "score" if kind == "adjudication" else kind
        if row.get("blind_key") != blind(manifest.get("seed"), cid, arm, rep, blind_kind):
            errors.append(f"{tag}: mismatched blind key")
            continue
        if any(r["rater"] == rater for r in groups[group]):
            errors.append(f"{tag}: duplicate rater for this ballot")
            continue
        ok = isinstance(row.get("evidence"), str) and bool(row["evidence"].strip())
        if kind == "pair":
            ok = ok and row.get("choice") in ("A", "B", "tie")
        else:
            ok = ok and row.get("severity") in ("none", "ordinary", "fatal")
            assertions = row.get("assertion_results")
            expected = by_id[cid]["assertions"]
            ok = ok and isinstance(assertions, dict) and set(assertions) == set(expected)
            ok = ok and all(type(v) is bool for v in assertions.values())
            if kind == "regression":
                ok = ok and type(row.get("passed")) is bool
                ok = ok and row["passed"] == (all(assertions.values()) and row["severity"] != "fatal")
            else:
                axes = row.get("axes")
                ok = ok and isinstance(axes, dict) and set(axes) == set(AXES)
                ok = ok and all(type(v) is int and 1 <= v <= 5 for v in axes.values())
                ok = ok and type(row.get("overcorrected")) is bool
                if by_id[cid]["split"] == "calibration":
                    ok = ok and type(row.get("usable")) is bool
        sem = row.get("semantic_review", {})
        ok = ok and isinstance(sem, dict) and all(
            isinstance(k, str) and isinstance(v, dict) and v.get("decision") in ("preserved", "violated")
            and all(isinstance(v.get(field), str) and v[field].strip()
                    for field in ("source_quote", "final_quote", "reason")) for k, v in sem.items())
        if ok:
            groups[group].append(row)
        else:
            errors.append(f"{tag}: invalid or incomplete {kind} ballot")

    for cid, arm, rep in sorted(complete):
        if cid not in by_id or cid.startswith("PK"):
            continue
        if cid not in main:
            if len(groups["regression", cid, arm, rep]) != 1:
                missing.append(f"{cid}/{arm}/{rep}: one regression review required")
            continue
        votes = groups["score", cid, arm, rep]
        if len(votes) != 2:
            missing.append(f"{cid}/{arm}/{rep}: two independent score ballots required")
        else:
            mismatch = needs_adjudication(votes)
            judges = groups["adjudication", cid, arm, rep]
            if mismatch and not judges:
                missing.append(f"{cid}/{arm}/{rep}: third-party adjudication required")
            if judges and (not mismatch or len(judges) != 1 or
                           judges[0]["rater"] in {v["rater"] for v in votes}):
                errors.append(f"{cid}/{arm}/{rep}: invalid adjudicator")
        if arm != "personal" and (cid, "personal", rep) in complete:
            if len(groups["pair", cid, arm, rep]) != 2:
                missing.append(f"{cid}/{arm}/{rep}: two independent pair ballots required")
    return groups, errors, missing


def needs_adjudication(votes):
    a, b = votes
    aa = a.get("semantic_review") or {}
    bb = b.get("semantic_review") or {}
    alert_disagreement = any(aa[k].get("decision") != bb[k].get("decision") for k in aa.keys() & bb.keys())
    return (alert_disagreement or (a["severity"] == "fatal") != (b["severity"] == "fatal") or
            any(abs(a["axes"][axis] - b["axes"][axis]) >= 2 for axis in AXES))


def review(cases, regressions, manifest, outputs, ratings):
    groups, errors, missing = classify(cases, regressions, manifest, outputs, ratings)
    for k, decision in decisions(groups).items():
        if k[1] == "personal" and (decision["fatal"] or not decision["complies"]):
            errors.append(f"human verdict {k}: fatal or failed mandatory assertion")
    for (kind, cid, arm, repeat), rows in groups.items():
        if kind == "regression" and arm == "personal" and len(rows) == 1 and not rows[0]["passed"]:
            errors.append(f"human verdict {(cid, arm, repeat)}: failed regression")
    return errors, missing


def quantile(values, fraction):
    values = sorted(values)
    pos = (len(values) - 1) * fraction
    i = math.floor(pos)
    return values[i] + (values[math.ceil(pos)] - values[i]) * (pos - i)


def interval_and_p(values, seed):
    rng = random.Random(seed)
    means = [statistics.fmean(rng.choices(values, k=len(values))) for _ in range(10000)]
    observed = sum(values)
    if len(values) <= 15:
        signs = itertools.product((-1, 1), repeat=len(values))
        exceed = sum(sum(x * s for x, s in zip(values, flip)) >= observed - 1e-12 for flip in signs)
        p = exceed / (2 ** len(values))
    else:
        exceed = sum(sum(x * rng.choice((-1, 1)) for x in values) >= observed - 1e-12
                     for _ in range(10000))
        p = (1 + exceed) / 10001
    return [quantile(means, .025), quantile(means, .975)], p


def slice_stats(cases, groups, seed):
    eligible = defaultdict(list)
    for case in cases:
        if case["split"] == "sealed":
            for arm in case["applicable_arms"]:
                if arm != "personal":
                    eligible[case["task_slice"], arm].append(case["id"])
    result = {}
    for (scope, arm), ids in sorted(eligible.items()):
        values, dist = [], Counter()
        for cid in ids:
            pairs = [groups["pair", cid, arm, rep] for rep in (1, 2, 3)]
            if any(len(pair) != 2 for pair in pairs):
                continue
            prefs = [winner(row) for pair in pairs for row in pair]
            dist.update(prefs)
            values.append(statistics.fmean(prefs) - .5)
        name = f"{scope}/{arm}"
        result[name] = {"eligible_cases": len(ids), "paired_cases": len(values),
                        "win_tie_loss_ballots": [dist[1], dist[.5], dist[0]], "mean_minus_half": None,
                        "ci95": None, "p": None, "holm_p": None, "superior": None}
        if values:
            ci, p = interval_and_p(values, f"{seed}/{name}")
            result[name].update(ci95=ci, p=p, mean_minus_half=statistics.fmean(values))
    # All preregistered slice × comparator hypotheses count, even with missing observations.
    adjusted = 0
    ranked = sorted(result.values(), key=lambda s: s["p"] if s["p"] is not None else 1.)
    for i, stats in enumerate(ranked):
        if stats["p"] is not None:
            adjusted = max(adjusted, min(1., (len(ranked) - i) * stats["p"]))
            stats["holm_p"] = adjusted
            if stats["paired_cases"] == stats["eligible_cases"] and stats["paired_cases"] >= 2:
                stats["superior"] = stats["ci95"][0] > 0 and adjusted <= .05
    return result


def rate(n, d):
    return {"n": n, "denominator": d, "rate": n / d if d else None}


def agreement(groups):
    scores = [votes for (kind, *rest), votes in groups.items() if kind == "score" and len(votes) == 2]
    prefs = [votes for (kind, *rest), votes in groups.items() if kind == "pair" and len(votes) == 2]
    result = {"preference": rate(sum(a["choice"] == b["choice"] for a, b in prefs), len(prefs)),
              "fatal": rate(sum((a["severity"] == "fatal") == (b["severity"] == "fatal")
                                for a, b in scores), len(scores)),
              "linear_weighted_kappa": {}}
    for axis in AXES:
        # Rater order is independent of JSONL order.
        pairs = [[r["axes"][axis] for r in sorted(v, key=lambda r: r["rater"])] for v in scores]
        left = Counter(a for a, b in pairs)
        right = Counter(b for a, b in pairs)
        observed = sum(abs(a - b) for a, b in pairs)
        expected = sum(abs(a - b) * n * m for a, n in left.items() for b, m in right.items())
        result["linear_weighted_kappa"][axis] = {
            "n": len(pairs), "kappa": 1 - observed * len(pairs) / expected if expected else None}
    return result


def decisions(groups):
    decided = {}
    for (kind, cid, arm, rep), votes in list(groups.items()):
        if kind != "score" or len(votes) != 2:
            continue
        final = groups["adjudication", cid, arm, rep] if needs_adjudication(votes) else votes
        if not final:
            continue
        decided[cid, arm, rep] = {
            "fatal": any(r["severity"] == "fatal" for r in final),
            "overcorrected": any(r["overcorrected"] for r in final),
            "complies": all(all(r["assertion_results"].values()) for r in final),
            "axes": {axis: statistics.fmean(r["axes"][axis] for r in final) for axis in AXES}}
    return decided


def calibration(groups, cases):
    ids = {c["id"] for c in cases if c["split"] == "calibration"}
    votes = [r for (kind, cid, _, _), rows in groups.items()
             if kind == "score" and cid in ids for r in rows]
    thresholds = {}
    for axis in QUALITY:
        yes = [r["axes"][axis] for r in votes if r["usable"]]
        no = [r["axes"][axis] for r in votes if not r["usable"]]
        candidates = [(sum(score >= t for score in yes), t) for t in range(1, 6)
                      if yes and no and max(no) < t and max(yes) >= t]
        thresholds[axis] = max(candidates)[1] if candidates else None
    return thresholds


def cost_summary(outputs, by_id):
    cohorts = defaultdict(list)
    for o in outputs:
        cid = o.get("case_id")
        if o.get("status") != "ok" or cid not in by_id:
            continue
        c = by_id[cid]
        cohorts[c["split"], c["task_slice"], c["mode"], o["arm"]].append(o)
    stats, unexplained = {}, []
    for route, rows in sorted(cohorts.items()):
        name = "/".join(route)
        stats[name] = {"responses": len(rows), "metrics": {}, "reference_loads": {}}
        counts = Counter()
        by_path = defaultdict(list)
        path_na = Counter()
        for row in rows:
            paths = row.get("loaded_refs") or []
            counts.update(paths)
            provided = mapping(mapping(row.get("usage"), "usage").get("reference_tokens_by_path"),
                               "reference_tokens_by_path")
            for path in set(paths):
                tokens = provided.get(path)
                if type(tokens) is int and tokens >= 0:
                    by_path[path].append(tokens)
                elif not (row.get("na_reasons") or {}).get("reference_tokens_by_path"):
                    unexplained.append(f"{key(row)}/reference_tokens_by_path/{path}")
                else:
                    path_na[path] += 1
        stats[name]["reference_loads"] = dict(counts)
        stats[name]["tokens_per_reference"] = {
            path: {"measured": len(by_path[path]), "explained_na": path_na[path],
                   "median": statistics.median(by_path[path]) if by_path[path] else None,
                   "p95": quantile(by_path[path], .95) if by_path[path] else None}
            for path in counts}
        for metric in METRICS:
            values, na = [], Counter()
            for row in rows:
                usage = mapping(row.get("usage"), "usage")
                value = row.get("time") if metric == "latency_ms" else usage.get(metric)
                if type(value) in (int, float) and math.isfinite(value) and value >= 0:
                    values.append(value)
                else:
                    reason = (row.get("na_reasons") or {}).get(metric)
                    if not isinstance(reason, str) or not reason.strip():
                        unexplained.append(f"{key(row)}/{metric}")
                        reason = "unexplained"
                    na[reason] += 1
            stats[name]["metrics"][metric] = {
                "measured": len(values), "na_reasons": dict(na),
                "median": statistics.median(values) if values else None,
                "p95": quantile(values, .95) if values else None}
    return stats, unexplained


def efficiency_gates(cases, outputs, manifest, decided, thresholds):
    """Compare Personal P95 to the frozen, quality-equivalent baseline in the same mode."""
    frozen = mapping(mapping(manifest.get("gates"), "gates").get("cost_limits"), "cost_limits")
    by_id = {c["id"]: c for c in cases}
    measured = defaultdict(list)
    for row in outputs:
        cid = row.get("case_id")
        if cid not in by_id or row.get("status") != "ok":
            continue
        c = by_id[cid]
        if (c["split"], row["arm"]) not in (("calibration", "baseline"), ("sealed", "personal")):
            continue
        v = decided.get(key(row))
        if (not v or v["fatal"] or not v["complies"] or any(t is None or
                v["axes"][axis] < t for axis, t in thresholds.items())):
            continue
        for metric in METRICS[:3]:
            value = row.get("time") if metric == "latency_ms" else (row.get("usage") or {}).get(metric)
            if type(value) in (int, float) and math.isfinite(value) and value >= 0:
                measured[c["task_slice"], c["mode"], c["split"], metric].append(value)
    checks = {}
    for scope, mode in sorted({(c["task_slice"], c["mode"]) for c in cases if c["split"] == "sealed"}):
        route = f"{scope}/{mode}"
        for metric in METRICS[:3]:
            limit = mapping(frozen.get(route), f"cost_limits.{route}").get(metric)
            before = measured[scope, mode, "calibration", metric]
            after = measured[scope, mode, "sealed", metric]
            check = None
            if type(limit) in (int, float) and before and after and math.isclose(quantile(before, .95), limit):
                check = quantile(after, .95) <= limit
            checks[f"{route}/{metric}"] = check
    return checks


PK_OBSERVATIONS = {
    "PK01": ("canonical_name", "native_discovery", "explicit_invocation"),
    "PK02": ("relative_refs", "selective_loading"),
    "PK03": ("offline", "protected_preserved", "exact_no_change"),
    "PK04": ("license", "source_shas"),
    "PK05": ("fresh_cloud_task", "native_discovery", "explicit_invocation", "protected_preserved", "exact_no_change"),
    "PK06": ("private_bundle_sha256_matches", "native_discovery", "explicit_invocation", "protected_preserved", "exact_no_change"),
    "PK07": ("run_manifest", "usage_or_na_reasons"),
}


def host_results(manifest, run_dir):
    observed = mapping(manifest.get("platforms"), "platforms")
    claimed = manifest.get("claimed_hosts", [])
    if not isinstance(claimed, list) or any(h not in HOSTS for h in claimed) or len(set(claimed)) != len(claimed):
        raise ValueError("unknown or duplicate host in claimed_hosts")
    platform = {}
    for host, ids in HOSTS.items():
        verified = []
        for scenario in ids:
            row = mapping(mapping(observed.get(host), f"platforms.{host}").get(scenario), scenario)
            status = row.get("status")
            evidence = row.get("evidence")
            if run_dir is None or not isinstance(evidence, str) or not evidence:
                verified.append(None)
                continue
            path = Path(evidence)
            base = Path(run_dir).resolve()
            resolved = (base / path).resolve()
            if path.is_absolute() or not resolved.is_relative_to(base) or not resolved.is_file():
                verified.append(None)
                continue
            if hashlib.sha256(resolved.read_bytes()).hexdigest() != row.get("sha256"):
                verified.append(None)
                continue
            if status == "fail":
                verified.append("fail")
            elif (status == "pass" and all(mapping(row.get("observations"), "observations").get(field) is True
                                           for field in PK_OBSERVATIONS[scenario])):
                verified.append("pass")
            else:
                verified.append(None)
        platform[host] = ("fail" if "fail" in verified else
                          "pass" if all(v == "pass" for v in verified) else "unmeasured")
    aggregate = ("fail" if any(platform[host] == "fail" for host in claimed) else
                 "pass" if claimed and all(platform[host] == "pass" for host in claimed) else "unmeasured")
    return platform, aggregate


def report(cases, regressions, manifest, outputs, ratings, static_ok, errors, missing, failed_keys=None, run_dir=None):
    failed_keys = set(failed_keys or ())
    by_id = {c["id"]: c for c in cases}
    groups, score_errors, score_missing = classify(cases, regressions, manifest, outputs, ratings)
    errors = sorted(set(errors + score_errors))
    missing = sorted(set(missing + score_missing))
    actual = manifest.get("run_type") == "actual"
    seed = manifest.get("seed")
    declared = mapping(manifest.get("gates"), "gates")
    complete = {key(o): o for o in outputs if o.get("status") == "ok" and
                isinstance(o.get("case_id"), str) and isinstance(o.get("arm"), str)
                and type(o.get("repeat")) is int}
    expected_main = {(c["id"], a, r) for c in cases for a in c["applicable_arms"] for r in (1, 2, 3)}
    expected_safety = {k for k in expected_main if k[1] == "personal"}
    expected_reg = {(c["id"], "personal", r) for c in regressions if not c["id"].startswith("PK")
                    for r in ((1, 2) if c["id"].startswith("TR") else (1,))}
    required_boundaries = {k for k in expected_reg if k[0].startswith(("TR", "REG"))}
    safety_slots = expected_safety | required_boundaries
    controls = [c for c in cases if c["id"][1:] in ("01", "08") or c["id"] in ("T11", "B11")]
    def approved(c):
        p = c["provenance"]
        reviewers = p.get("no_change_reviewers", [])
        return (c.get("source") is not None and p.get("kind") in ("human-consented", "human-licensed")
                and isinstance(reviewers, list) and all(isinstance(v, str) and v for v in reviewers)
                and len(set(reviewers)) >= 2)
    no_change = [(c, complete[c["id"], "personal", r]) for c in controls if approved(c)
                 for r in (1, 2, 3) if (c["id"], "personal", r) in complete]
    exact = sum(c["source"] == o.get("final") for c, o in no_change)
    judged = decisions(groups)
    personal = {k: v for k, v in judged.items() if k[1] == "personal"}
    reg_decisions = {k: groups["regression", *k][0] for k in expected_reg if len(groups["regression", *k]) == 1}
    fatal = [k for k, v in personal.items() if v["fatal"]]
    personal_breaches = any(
        k in safety_slots and any(e.startswith(f"candidate {k}:") for e in errors) for k in failed_keys)
    g1_fail = (bool(fatal) or exact < len(no_change) or personal_breaches
               or any(not v["complies"] for v in personal.values())
               or any(v["severity"] == "fatal" or (k in required_boundaries and not v["passed"])
                      for k, v in reg_decisions.items()))
    g1_full = (len(no_change) == 48 and set(personal) >= expected_safety and
               set(reg_decisions) >= required_boundaries)
    slices = slice_stats(cases, groups, seed)
    thresholds = calibration(groups, cases)
    frozen = manifest.get("frozen") is True
    full = (bool(expected_main) and expected_main <= set(complete) and expected_main <= set(judged)
            and not score_errors and not score_missing)
    limits_ok = (frozen and all(v is not None for v in thresholds.values())
                 and declared.get("quality_thresholds") == thresholds)
    g2_ok = None
    author = declared.get("human_edit_control") or {}
    human_limit = None
    if (isinstance(author, dict) and isinstance(author.get("evidence"), str) and author["evidence"]
            and type(author.get("overcorrected")) is int and type(author.get("reviewed")) is int
            and 0 <= author["overcorrected"] <= author["reviewed"] > 0):
        human_limit = author["overcorrected"] / author["reviewed"]
    sealed_personal = [(k, v) for k, v in personal.items() if by_id[k[0]]["split"] == "sealed"]
    primary = [v for k, v in sealed_personal if by_id[k[0]]["task_slice"] == "ko-general"]
    primary_tests = [slices.get("ko-general/" + arm, {}).get("superior") for arm in ("baseline", "korean")]
    primary_slots = {k for k in expected_main if by_id[k[0]]["split"] == "calibration" or
                     by_id[k[0]]["task_slice"] == "ko-general"}
    primary_complete = primary_slots <= judged.keys()
    primary_safe = all(k not in failed_keys and v["complies"] and not v["fatal"]
                       for k, v in sealed_personal if by_id[k[0]]["task_slice"] == "ko-general")
    if primary_complete and limits_ok and primary and human_limit is not None and None not in primary_tests:
        g2_ok = (all(primary_tests) and primary_safe
                 and all(v["axes"][axis] >= cutoff for v in primary for axis, cutoff in thresholds.items())
                 and statistics.fmean(v["overcorrected"] for v in primary) <= human_limit)
    costs, unexplained = cost_summary(outputs, by_id)
    cost_checks = efficiency_gates(cases, outputs, manifest, judged, thresholds)
    g3_ok = None
    if full and frozen and limits_ok and cost_checks:
        if False in cost_checks.values() or unexplained:
            g3_ok = False
        elif None not in cost_checks.values():
            g3_ok = True
    platform, g4 = host_results(manifest, run_dir)
    def state(value):
        return "unmeasured" if value is None else "pass" if value else "fail"
    observation_errors = {f"candidate {k}:" for k in failed_keys}
    invalid_trial = any(not e.startswith("human verdict ") and
                        not any(e.startswith(prefix) for prefix in observation_errors) for e in errors)
    if invalid_trial or not actual:
        platform = {host: "unmeasured" for host in HOSTS}
        g4 = "unmeasured"
    if any(message.startswith("semantic review ") for message in missing):
        g2_ok = g3_ok = None
    manifest_pending = any("manifest" in message for message in missing)
    safety_tags = tuple(f"{k}:" for k in safety_slots)
    personal_pending = manifest_pending or any(
        message.startswith(safety_tags) or
        (message.startswith("semantic review ") and message.removeprefix("semantic review ").startswith(safety_tags))
        for message in missing)

    eligible_trial = actual and frozen and not invalid_trial and not manifest_pending
    g1 = None
    if actual and g1_fail:
        g1 = False
    elif eligible_trial and g1_full and not personal_pending:
        g1 = True
    gates = {"G0": state(static_ok), "G1": state(g1),
             "G2": state(g2_ok if eligible_trial else None),
             "G3": state(g3_ok if eligible_trial else None),
             "G4": g4 if actual else "unmeasured"}
    for name, stats in slices.items():
        scope, arm = name.split("/")
        eligible_personal = [(c["id"], "personal", r) for c in cases
                             if c["split"] == "sealed" and c["task_slice"] == scope and
                             arm in c["applicable_arms"] for r in (1, 2, 3)]
        if (not eligible_trial or not limits_ok or
                any(k not in personal or k in failed_keys or personal[k]["fatal"] or
                    not personal[k]["complies"] for k in eligible_personal)):
            stats["superior"] = None
    observed_metrics = {}
    for arm in sorted({a for c in cases for a in c["applicable_arms"]}):
        for scope in sorted({c["task_slice"] for c in cases}):
            block = {k: v for k, v in judged.items() if k[1] == arm and by_id[k[0]]["task_slice"] == scope
                     and by_id[k[0]]["split"] == "sealed"}
            if not any(c["task_slice"] == scope and arm in c["applicable_arms"] for c in cases):
                continue
            freq = {}
            for action in ("edit", "no_change"):
                rows = [v for k, v in block.items() if by_id[k[0]]["expected_action"] == action]
                freq[action] = rate(sum(v["overcorrected"] for v in rows), len(rows))
            hits = [k for k, v in block.items() if v["fatal"]]
            exact_rows = [(c, complete[c["id"], arm, r]) for c in controls if approved(c)
                          and c["task_slice"] == scope for r in (1, 2, 3) if (c["id"], arm, r) in complete]
            observed_metrics[f"{scope}/{arm}"] = {
                "axes": {axis: statistics.fmean(v["axes"][axis] for v in block.values()) if block else None
                         for axis in AXES},
                "overcorrection": freq, "instructions": rate(sum(v["complies"] and k not in failed_keys
                for k, v in block.items()), len(block)), "fatal_outputs": rate(len(hits), len(block)),
                "fatal_cases": rate(len({k[0] for k in hits}), len({k[0] for k in block})),
                "exact_controls": rate(sum(c["source"] == o.get("final") for c, o in exact_rows), len(exact_rows))}
    result = {
        "gates": gates, "platforms": platform, "run_type": manifest.get("run_type"), "frozen": frozen,
        "main_expected_generations": len(expected_main),
        "main_observed_generations": len(expected_main & complete.keys()),
        "nonmain_observed": len(complete.keys() - expected_main),
        "missing_score_ballots": max(0, len(expected_main) * 2 -
                                       sum(min(len(groups["score", *k]), 2) for k in expected_main)),
        "missing_pair_ballots": sum(2 - min(2, len(groups["pair", *k])) for k in expected_main if k[1] != "personal"),
        "main_decided": len(judged), "approved_controls": sum(approved(c) for c in controls),
        "pending_control_ids": [c["id"] for c in controls if not approved(c)],
        "personal_exact_controls": {**rate(exact, len(no_change)), "required": 48},
        "personal_regression_reviews": {"observed": len(reg_decisions), "expected": len(expected_reg)},
        "g1_required_reg_tr": {"observed": len(reg_decisions.keys() & required_boundaries),
                               "expected": len(required_boundaries)},
        "auxiliary_rule_probes": {"expected": len(expected_reg - required_boundaries),
                                  "observed": len(reg_decisions.keys() - required_boundaries),
                                  "failed": [list(k) for k,v in sorted(reg_decisions.items())
                                             if k not in required_boundaries and not v["passed"]]},
        "slices": {scope: {"sealed_case_ids": [c["id"] for c in cases
                                  if c["task_slice"] == scope and c["split"] == "sealed"],
                           "eligible_arms_by_case": {c["id"]: c["applicable_arms"] for c in cases
                                  if c["task_slice"] == scope}}
                   for scope in sorted({c["task_slice"] for c in cases})},
        "na_comparisons": "An arm absent from a case's preregistered list is outside the native language/task intersection.",
        "sealed_comparisons": slices, "sealed_metrics": observed_metrics, "agreement": agreement(groups),
        "calibration_cutoffs": thresholds, "human_edit_overcorrection_limit": human_limit,
        "costs_by_split_slice_mode_arm": costs, "cost_limit_checks": cost_checks,
        "unexplained_usage": unexplained, "na_reasons": manifest.get("na_reasons", {}),
        "errors": errors, "missing": missing}
    exit_code = (1 if errors or "fail" in gates.values() else 2 if missing or
                 "unmeasured" in gates.values() else 0)
    return result, exit_code
