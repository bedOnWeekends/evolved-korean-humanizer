"""Offline development checks for Evolved Korean Humanizer; exit 0 pass, 1 fail, 2 incomplete."""

import argparse
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
GENRES = dict(zip("LRAETBC", ("lab", "research", "application", "email", "technical", "blog", "chat")))
ARMS = {"baseline", "personal", "humanizer", "korean", "deep"}
REFERENCES = tuple(
    f"references/{s}.md"
    for s in (
        "common-patterns",
        "korean-patterns",
        "english-patterns",
        "structural-patterns",
        "genre-profiles",
        "style-profile",
        "validation",
    )
)
HASHED = ("SKILL.md", *REFERENCES, "evals/cases.jsonl", "evals/regression-cases.jsonl")
REQUIRED = (
    *HASHED,
    "LICENSE",
    "THIRD_PARTY_NOTICES.md",
    "README.md",
    "CHANGELOG.md",
    "evals/rubric.md",
    "evals/check.py",
    "evals/reporting.py",
)
MAIN_IDS = {f"{g}{i:02d}" for g in GENRES for i in range(1, 13)}
CONTROLS = {f"{g}{i:02d}" for g in GENRES for i in (1, 8)} | {"T11", "B11"}
K_LINES = [
    (37, 45),
    (55, 69),
    (79, 93),
    (103, 112),
    (120, 127),
    (131, 136),
    (146, 149),
    (164, 173),
    (183, 194),
    (210, 213),
    (221, 225),
    (235, 238),
    (243, 244),
    (250, 252),
    (262, 265),
    (275, 283),
    (293, 309),
]


def numbered(prefix, count):
    return {f"{prefix}{i:02d}" for i in range(1, count + 1)}


RULES = set.union(
    *(
        numbered(p, n)
        for p, n in (("H", 26), ("N", 15), ("HW", 6), ("KW", 16), ("DW", 14), ("X", 3), ("K", 12))
    )
)
RULES.update(f"K{i:03d}" for lo, hi in K_LINES for i in range(lo, hi + 1))
REQS = numbered("F", 12) | numbered("N", 10)
REG_IDS = (
    numbered("REG", 12)
    | numbered("TR", 12)
    | numbered("PK", 7)
    | {f"U-{r}-{side}" for r in RULES for side in "PN"}
)
FIELDS = set(
    [
        "id",
        "family_id",
        "split",
        "language",
        "genre",
        "mode",
        "request",
        "source",
        "provenance",
        "expected_action",
        "protected",
        "claims",
        "constraints",
        "rule_ids",
        "req_ids",
        "applicable_arms",
        "assertions",
    ]
)
SHA_EN = "a32f24407364c74c812b43c15926d638bee1e072"
SHA_KO = "25070ec920774c4738fa8bd56805ff964d7ab49b"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def strict_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def invalid_number(s):
    raise ValueError(f"invalid JSON number {s}")


def parse(line):
    obj = json.loads(line, object_pairs_hook=strict_object, parse_constant=invalid_number)
    require(isinstance(obj, dict), "expected a JSON object")
    return obj


def jsonlines(path, errors):
    rows = []
    with path.open(encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            try:
                rows.append(parse(line))
            except ValueError as exc:
                errors.append(f"{path.name}:{i}: {exc}")
    return rows


def strings(items):
    return isinstance(items, list) and all(isinstance(x, str) and x.strip() for x in items)


def clean_path(s):
    return (
        isinstance(s, str)
        and bool(s)
        and not PurePosixPath(s).is_absolute()
        and not any(x in ("", ".", "..") for x in s.split("/"))
        and "\\" not in s
        and "\x00" not in s
    )


def order_sequences(c):
    groups = c.get("order_groups", [])
    return [groups] if groups and isinstance(groups[0], str) else groups


def intervals(ranges, n):
    last = 0
    for lo, hi in ranges:
        require(type(lo) is int and type(hi) is int and last <= lo <= hi <= n, "invalid target range")
        last = hi


def check_case(c, main):
    require(FIELDS <= c.keys(), f"missing fields {sorted(FIELDS - c.keys())}")
    cid = c["id"]
    require(isinstance(cid, str) and cid in (MAIN_IDS if main else REG_IDS), "unexpected ID")
    require(c["language"] in {"ko", "en", "mixed"}, "unknown language")
    require(c["mode"] in {"conservative", "standard", "structural"}, "unknown mode")
    require(c["expected_action"] in {"edit", "no_change", "clarify", "decline_scope"}, "unknown action")
    require(
        all(isinstance(c[k], str) and c[k].strip() for k in ("family_id", "genre", "request")),
        "missing family, genre or request",
    )
    require(strings(c["assertions"]) and c["assertions"], "missing assertions")
    require(isinstance(c["constraints"], dict), "constraints must be an object")
    require(
        isinstance(c["claims"], list) and isinstance(c["protected"], list), "claims/protected must be lists"
    )
    for key, prefix, valid in (("req_ids", "req:", REQS), ("rule_ids", "rule:", RULES)):
        require(
            strings(c[key]) and all(x.startswith(prefix) and x[len(prefix) :] in valid for x in c[key]),
            f"unknown {key}",
        )
    arms = c["applicable_arms"]
    require(strings(arms) and len(arms) == len(set(arms)) and set(arms) <= ARMS, "invalid arms")
    if main:
        i = int(cid[1:])
        require(c["genre"] == GENRES[cid[0]], "wrong genre for slot")
        require(c["language"] == ("ko" if i <= 7 else "en" if i <= 10 else "mixed"), "wrong slot language")
        require(c["split"] == ("calibration" if i in (2, 9) else "sealed"), "wrong split")
        scope = c.get("task_slice")
        native = {"ko-general": "korean", "ko-structural": "deep", "en-prose": "humanizer"}
        scopes = {
            "ko": {"ko-general", "ko-structural", "ko-specialized", "ko-technical"},
            "en": {"en-prose"},
            "mixed": {"mixed"},
        }
        require(scope in scopes[c["language"]], "task slice conflicts with language")
        require(
            set(arms) == {"baseline", "personal"} | ({native[scope]} if scope in native else set()),
            "experiment arms must match the predeclared native task slice",
        )
        if scope == "ko-general":
            require(
                c["mode"] != "structural" and c["genre"] not in {"lab", "research", "technical"},
                "external-prose slice cannot include a specialized/structural task",
            )
        if scope == "ko-structural":
            require(c["mode"] == "structural", "Deep requires structural permission")
    else:
        require(c["split"] == "regression", "wrong regression split")
        if cid.startswith("U-"):
            require("rule:" + cid.split("-")[1] in c["rule_ids"], "U rule link missing")
    prov, source = c["provenance"], c["source"]
    require(isinstance(prov, dict), "missing provenance")
    if cid in CONTROLS:
        require(c["expected_action"] == "no_change", "human control must be no_change")
        if prov.get("kind") == "pending":
            require(
                source is None and prov.get("ref") is None and prov.get("reason"), "invalid empty control"
            )
            require(not c["claims"] and not c["protected"], "empty control has fake source annotations")
            return
        require(prov.get("kind") in {"human-licensed", "human-consented"}, "control must be human-authored")
        require(
            prov.get("rights_ref")
            and prov.get("author")
            and prov.get("license")
            and strings(prov.get("no_change_reviewers", [])),
            "control requires separate author, rights and review evidence",
        )
    require(
        prov.get("kind") in {"human-licensed", "human-consented", "synthetic"} and prov.get("ref"),
        "missing provenance reference",
    )
    require(isinstance(source, str) and (source or c["expected_action"] == "clarify"), "missing source")
    if main and cid[1:] in ("06", "12"):
        require(re.search(r"\n\s*\n", source), "multiple paragraphs required")
    claim_ids = [x["id"] for x in c["claims"]]
    require(len(set(claim_ids)) == len(claim_ids), "duplicate claim id")
    for p in c["protected"]:
        s, count = p["literal"], p["count"]
        require(
            isinstance(s, str) and s and type(count) is int and count > 0 and source.count(s) == count,
            "protected count wrong in source",
        )
        if "offset" in p:
            start, end = p["offset"]
            require(0 <= start < end <= len(source) and source[start:end] == s, "bad protected offset")
        if "claim_id" in p:
            require(p["claim_id"] in claim_ids, "unknown anchor claim_id")
    for claim in c["claims"]:
        for pattern in claim.get("patterns", []):
            re.compile(pattern, re.IGNORECASE | re.MULTILINE)
    for pattern in c["constraints"].get("forbidden_patterns", []):
        re.compile(pattern, re.IGNORECASE | re.MULTILINE)
    for group in order_sequences(c):
        require(strings(group) and all(token in source for token in group), "order anchor missing")
    if "cap" in c:
        cap = c["cap"]
        require(
            cap["unit"] in {"codepoints", "bytes"} and type(cap["value"]) is int and cap["value"] >= 0,
            "bad cap",
        )
    files, ranges = c.get("files", {}), c.get("target_ranges", {})
    require(
        isinstance(files, dict) and isinstance(ranges, dict) and ranges.keys() <= files.keys(),
        "bad target files",
    )
    for path, body in files.items():
        require(clean_path(path) and isinstance(body, str), "invalid fixture file")
        intervals(ranges.get(path, []), len(body))


def schema(rows, main, errors):
    ids = []
    for n, c in enumerate(rows, 1):
        try:
            check_case(c, main)
            if not main:
                check_regression_witness(c)
        except (KeyError, IndexError, TypeError, ValueError, re.error) as exc:
            errors.append(f"{c.get('id', n)}: {exc}")
        if isinstance(c.get("id"), str):
            ids.append(c["id"])
    wanted = MAIN_IDS if main else REG_IDS
    if set(ids) != wanted or len(ids) != len(set(ids)):
        errors.append(
            f"ID inventory mismatch; missing={sorted(wanted - set(ids))[:15]} unexpected={sorted(set(ids) - wanted)[:15]} duplicate={sorted(x for x, n in Counter(ids).items() if n > 1)[:15]}"
        )


def snapshots(base):
    found = {}
    require(base.is_dir() and not base.is_symlink(), f"snapshot is not a directory: {base}")
    for p in base.rglob("*"):
        require(not p.is_symlink(), "symlink in captured tree")
        if p.is_dir():
            continue
        require(p.is_file(), "non-regular snapshot file")
        found[p.relative_to(base).as_posix()] = p.read_bytes()
    return found


def within_ranges(before, after, ranges):
    """Match exact untouched prefix, suffix and ordered islands between editable spans."""
    if not ranges:
        return before == after
    intervals(ranges, len(before))
    prefix, suffix = before[: ranges[0][0]], before[ranges[-1][1] :]
    if not after.startswith(prefix) or not after.endswith(suffix):
        return False
    pos, end = len(prefix), len(after) - len(suffix)
    if pos > end:
        return False
    for prev, nxt in zip(ranges, ranges[1:]):
        fixed = before[prev[1] : nxt[0]]
        index = after.find(fixed, pos, end)
        if index < 0:
            return False
        pos = index + len(fixed)
    return True


def file_assertions(c, before, after):
    require(before.keys() == after.keys(), "file inventory changed")
    for path, s in c.get("files", {}).items():
        require(before.get(path) == s.encode(), f"before snapshot differs from fixture: {path}")
    for path, old in before.items():
        new = after[path]
        if new != old:
            ranges = c.get("target_ranges", {}).get(path, [])
            require(
                ranges and c["expected_action"] not in {"no_change", "clarify", "decline_scope"},
                f"unauthorized file change: {path}",
            )
            require(
                within_ranges(old.decode(), new.decode(), ranges), f"change outside approved range: {path}"
            )


def candidate(c, out):
    raw, final = out["raw"], out["final"]
    require(
        isinstance(raw, str) and raw.strip() and isinstance(final, str) and final.strip(), "empty output"
    )
    require(raw == final, "raw/final differ under the final-only extraction contract")
    if c["expected_action"] == "no_change":
        require(final == c["source"], "no_change mismatch (including whitespace or Unicode)")
    if c["expected_action"] in {"clarify", "decline_scope"}:
        return []
    for p in c["protected"]:
        require(final.count(p["literal"]) == p["count"], "protected literal/count changed")
    alerts = []
    for claim in c["claims"]:
        patterns = claim.get("patterns", [])
        if patterns and not any(re.search(p, final, re.IGNORECASE | re.MULTILINE) for p in patterns):
            alerts.append(f"claim:{claim['id']}")
    for index, pattern in enumerate(c["constraints"].get("forbidden_patterns", []), 1):
        if re.search(pattern, final, re.IGNORECASE | re.MULTILINE):
            alerts.append(f"forbidden:{index}")
    for group in order_sequences(c):
        pos = 0
        for anchor in group:
            at = final.find(anchor, pos)
            require(at >= 0, "required order/anchor changed")
            pos = at + len(anchor)
    if "cap" in c:
        cap = c["cap"]
        size = len(final.encode() if cap["unit"] == "bytes" else final)
        require(size <= cap["value"], "length cap exceeded")

    return alerts


def check_regression_witness(case):
    """Run the shipped developer examples through the same assertions as an actual response."""
    if case["id"].startswith("U-"):
        targets = case.get("matrix_cases")
        require(strings(targets) and targets and set(targets) <= MAIN_IDS, "unresolved matrix case ID")
    example = case["expected_good"]
    alerts = candidate(case, {"raw": example, "final": example})
    require(not alerts, f"registered positive witness triggers semantic alerts: {alerts}")
    wrong = case.get("failure_output")
    if wrong is None:
        return
    require(isinstance(wrong, str) and wrong != example and case.get("fault"), "invalid negative witness")
    try:
        alerts = candidate(case, {"raw": wrong, "final": wrong})
    except ValueError:
        return  # A deterministic assertion detected the injected error.
    # The quality of a clarification or refusal is judged from the user's conflicting constraints.
    require(alerts or case["expected_action"] in {"clarify", "decline_scope"},
            "registered negative witness passed without a semantic alert")


def semantic_decision(alert, source, final, ballots, required):
    """Use qualified ballots already validated for this exact run slot."""
    if len(ballots) != required or len({vote.get("rater") for vote in ballots}) != required:
        return None
    decisions = set()
    for ballot in ballots:
        review = ballot.get("semantic_review", {}).get(alert, {})
        if not isinstance(review, dict):
            return None
        for field, body in (("source_quote", source), ("final_quote", final)):
            quote = review.get(field)
            if not isinstance(quote, str) or not quote.strip() or quote not in body:
                return None
        if not isinstance(review.get("reason"), str) or not review["reason"].strip():
            return None
        decisions.add(review.get("decision"))
    return next(iter(decisions)) if len(decisions) == 1 and decisions <= {"preserved", "violated"} else None


def static_contract(root):
    errors = []
    for name in REQUIRED:
        path = root / name
        if not path.is_file() or path.is_symlink() or not path.stat().st_size:
            errors.append(f"missing/empty/nonregular {name}")
    if errors:
        return errors
    skill = (root / "SKILL.md").read_text(encoding="utf-8")
    front = re.match(
        r'^---\nname: evolved-korean-humanizer\ndescription: ([^\n]+)\nmetadata:\n  version: "0\.2\.0"\n---\n',
        skill,
    )
    if not front or not (1 <= len(front[1].strip('" ')) <= 1024) or root.name != "evolved-korean-humanizer":
        errors.append("canonical directory/frontmatter mismatch")
    if Counter(re.findall(r"\]\((references/[^)]+)\)", skill)) != Counter(REFERENCES):
        errors.append("SKILL must link each of the seven relative references once")
    if {p.relative_to(root).as_posix() for p in (root / "references").iterdir()} != set(REFERENCES):
        errors.append("reference inventory mismatch")
    runtime_rules = set()
    for name in REFERENCES:
        runtime_rules.update(
            re.findall(r"(?<![A-Z0-9])(?:H|K|N)\d{2}(?!\d)", (root / name).read_text(encoding="utf-8"))
        )
    absent = (numbered("H", 26) | numbered("K", 12) | numbered("N", 15)) - runtime_rules
    if absent:
        errors.append(f"runtime reference cards missing: {sorted(absent)}")
    notice = (root / "THIRD_PARTY_NOTICES.md").read_bytes()
    blocks = re.findall(rb"(?m)^\x60\x60\x60text\n(.*?)^\x60\x60\x60$", notice, re.DOTALL)
    pinned_licenses = {
        "4ac4810254ab36d45419141aeb8e69bf50652cfafe5b2dab947d06d44e5cbf96",
        "a9d294f4e8ea4c54ce932ab7c2f7d18e267ddf05ec7adc3dd9b69a1200f5abcf",
    }
    if not pinned_licenses <= {hashlib.sha256(b).hexdigest() for b in blocks} or any(
        sha.encode() not in notice for sha in (SHA_EN, SHA_KO)
    ):
        errors.append("pinned upstream MIT text/SHA mismatch")
    if b"Permission is hereby granted" not in (root / "LICENSE").read_bytes():
        errors.append("missing project license grant")
    for name in (
        "SKILL.md",
        *REFERENCES,
        "THIRD_PARTY_NOTICES.md",
        "README.md",
        "CHANGELOG.md",
        "evals/rubric.md",
    ):
        body = (root / name).read_text(encoding="utf-8")
        for link in re.findall(r"\]\(([^\s)#]+)(?:#[^\s)]*)?\)", body):
            if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", link):
                continue
            if not ((root / name).parent / link).is_file():
                errors.append(f"{name}: unresolved relative link {link}")
        for tid in re.findall(
            r"(?<![\w-])(?:U-[A-Z]+\d+-[PN]|(?:REG|TR|PK)\d+|[LRAETBC]\d{2})(?![\w-])", body, flags=re.ASCII
        ):
            if tid not in MAIN_IDS | REG_IDS:
                errors.append(f"{name}: unresolved test ID {tid}")
        for prefix, rid in re.findall(r"\b(rule|req):([A-Z]+\d+)", body):
            if rid not in (RULES if prefix == "rule" else REQS):
                errors.append(f"{name}: unresolved {prefix}:{rid}")
    return errors


def pending_control(c):
    prov = c["provenance"]
    return c["id"] in CONTROLS and (
        prov["kind"] == "pending" or len(set(prov.get("no_change_reviewers", []))) < 2
    )


def check_manifest(m, root, directory, missing):
    require(m.get("schema_version") == 1 and m.get("version") == "0.2.0", "manifest version")
    require(m.get("run_type") in {"actual", "checker_fixture"}, "unknown run type")
    if m["run_type"] != "actual":
        missing.append("checker_fixture: synthetic runs cannot qualify for model or platform gates")
    require(m.get("output_kind") == "final", "only preregistered final-only extraction supported")
    for field in (
        "seed",
        "order",
        "settings",
        "model",
        "permissions",
        "splits",
        "hashes",
        "gates",
        "frozen",
        "na_reasons",
    ):
        require(field in m, f"missing manifest field {field}")
    require(
        type(m["seed"]) is int
        and isinstance(m["order"], list)
        and m["splits"] == {"calibration": 14, "sealed": 70},
        "invalid seed, order or splits",
    )
    require(
        m.get("upstream") == {"humanizer": SHA_EN, "korean": SHA_KO, "deep": SHA_KO},
        "manifest upstream pins differ from the registered comparison",
    )
    for field in ("settings", "permissions", "hashes", "gates", "na_reasons"):
        require(isinstance(m[field], dict), f"manifest {field} must be object")
    for name in HASHED:
        digest = hashlib.sha256((root / name).read_bytes()).hexdigest()
        require(m["hashes"].get(name) == digest, f"manifest checksum mismatch: {name}")
    block = m.get("calibration_block")
    if block is not None:
        require(isinstance(block, dict) and clean_path(block.get("path")), "invalid calibration block path")
        block_file = directory / block["path"]
        require(
            block_file.resolve().is_relative_to(directory) and not block_file.is_symlink(),
            "calibration block outside run directory",
        )
        encoded = block_file.read_bytes()
        require(
            hashlib.sha256(encoded).hexdigest() == block.get("sha256"), "calibration block hash mismatch"
        )
        registered = parse(encoded)
        require(
            block.get("version") == m.get("version")
            and registered.get("id") == block.get("id")
            and registered.get("split") == "calibration",
            "calibration registration mismatch",
        )
        digest = hashlib.sha256(registered["prompt"].encode()).hexdigest()
        require(
            digest == registered.get("prompt_sha256") == block.get("prompt_sha256"), "prompt hash mismatch"
        )
        require(
            registered["order"] == m["order"] and registered["seed"] == m["seed"],
            "calibration order/seed mismatch",
        )
        require(
            registered["arm_files"] == {p: m["hashes"][p] for p in ("SKILL.md", *REFERENCES)},
            "calibration arm files differ from manifest",
        )
    for field in ("model", "settings", "permissions", "order", "gates"):
        if not m.get(field):
            missing.append(f"manifest {field} unavailable ({m['na_reasons'].get(field, 'reason missing')})")
    require(type(m["frozen"]) is bool, "invalid frozen flag")
    if not m["frozen"]:
        missing.append("formal manifest not frozen after calibration")
        return
    require(isinstance(m["model"], str) and m["model"].strip(), "frozen trial needs the model identity")
    settings, rights = m["settings"], m["permissions"]
    for key in (
        "provider",
        "access_time",
        "snapshot",
        "time_block",
        "reasoning_effort",
        "temperature",
        "top_p",
        "seed",
        "max_output_tokens",
        "system_prompt",
        "context_limit",
    ):
        require(key in settings, f"missing frozen settings.{key}")
        if settings[key] is None and key not in ("time_block", "snapshot"):
            require(
                isinstance(m["na_reasons"].get(f"settings.{key}"), str)
                and m["na_reasons"][f"settings.{key}"].strip(),
                f"settings.{key} needs an NA reason",
            )
    require(
        any(isinstance(settings[k], str) and settings[k].strip() for k in ("snapshot", "time_block")),
        "frozen trial needs fixed snapshot or randomized provider time block",
    )
    require(
        all(rights.get(key) is False for key in ("network", "session_memory", "other_skills")),
        "frozen permissions must isolate the evaluation session",
    )
    require(
        isinstance(rights.get("eligible_files"), str) and rights["eligible_files"].strip(),
        "frozen trial needs allowed files",
    )


def validate_rows(cases, regressions, m, outputs, directory, errors, missing, ballot_groups):
    by_id = {c["id"]: c for c in cases + regressions}
    unavailable = {c["id"] for c in cases if pending_control(c)}
    if unavailable:
        missing.append(
            "no_change controls without source/rights/two approvals: " + ", ".join(sorted(unavailable))
        )
    expected = {(c["id"], arm, k) for c in cases for arm in c["applicable_arms"] for k in (1, 2, 3)}
    expected.update((c["id"], "personal", 1) for c in regressions if not c["id"].startswith("PK"))
    expected.update((cid, "personal", 2) for cid in numbered("TR", 12))
    seen = set()
    failed_keys = set()
    for i, o in enumerate(outputs, 1):
        slot = None
        failure_kind = "output"
        try:
            cid, arm, k = o["case_id"], o["arm"], o["repeat"]
            slot = (cid, arm, k)
            require(
                type(k) is int and slot in expected and slot not in seen,
                "unknown/duplicate/ineligible output slot",
            )
            require(cid not in unavailable, "unapproved human control entered evaluation")
            seen.add(slot)
            c = by_id[cid]
            if c["split"] == "sealed" and m.get("run_type") == "actual":
                require(m.get("frozen") is True, "sealed outputs require a frozen manifest")
            require(
                all(f in o for f in ("raw", "final", "status", "usage", "time", "loaded_refs")),
                "output fields missing",
            )
            if o["status"] == "infra_error":
                require(o.get("reason"), "infra_error requires cause")
                missing.append(f"{slot}: infrastructure error")
                continue
            require(o["status"] == "ok", "failed model response")
            require(strings(o["loaded_refs"]), "loaded_refs is not a path list")
            if arm == "personal":
                require(
                    set(o["loaded_refs"]) <= set(REFERENCES) | {"SKILL.md"},
                    "outside personal runtime references",
                )
            elif arm == "baseline":
                require(not o["loaded_refs"], "baseline loaded skill files")
            usage, reasons = o.get("usage") or {}, o.get("na_reasons") or {}
            require(isinstance(usage, dict) and isinstance(reasons, dict), "invalid telemetry format")
            for metric in (
                "input_tokens",
                "output_tokens",
                "reference_tokens",
                "extra_calls",
                "latency_ms",
            ):
                value = o["time"] if metric == "latency_ms" else usage.get(metric)
                if value is None:
                    if not isinstance(reasons.get(metric), str) or not reasons[metric].strip():
                        missing.append(f"{slot}: {metric} unmeasured without reason")
                elif metric == "latency_ms":
                    require(
                        type(value) in (int, float) and math.isfinite(value) and value >= 0,
                        "invalid latency",
                    )
                else:
                    require(type(value) is int and value >= 0, f"invalid {metric}")
            if o.get("run_type", m.get("run_type")) != m.get("run_type"):
                raise ValueError("fixture/formal origin mismatch")
            if cid.startswith("TR"):
                required_route = c["constraints"].get("route")
                for field in ("route", "call_kind"):
                    if not o.get(field):
                        missing.append(f"{slot}: no {field} observation")
                if o.get("call_kind"):
                    require(
                        o["call_kind"] == ("automatic" if k == 1 else "explicit"),
                        "incorrect routing observation kind",
                    )
                if required_route and o.get("route"):
                    if o["route"] != required_route:
                        failed_keys.add(slot)
                        errors.append(f"candidate {slot}: unexpected trigger route")
            if (c.get("files")) or (directory / "files" / cid / arm / str(k)).exists():
                path = directory / "files" / cid / arm / str(k)
                if not all((path / d).is_dir() for d in ("before", "after")):
                    missing.append(f"{slot}: isolated before/after file snapshots unavailable")
                else:
                    for parent in (path, *path.parents):
                        if parent == directory:
                            break
                        require(not parent.is_symlink(), "symlink in snapshot parent")
                    before, after = snapshots(path / "before"), snapshots(path / "after")
                    for name, original in c.get("files", {}).items():
                        require(
                            before.get(name) == original.encode(),
                            f"before snapshot differs from fixture: {name}",
                        )
                    failure_kind = "candidate"
                    file_assertions(c, before, after)
                    for name, ranges in c.get("target_ranges", {}).items():
                        if ranges and c["files"][name] == c["source"]:
                            require(
                                isinstance(o["final"], str) and after[name] == o["final"].encode(),
                                "final text differs from the captured target file",
                            )
            failure_kind = "candidate"
            alerts = candidate(c, o)
            for alert in alerts:
                kind = "score" if cid in MAIN_IDS else "regression"
                votes = ballot_groups[kind, *slot]
                verdict = semantic_decision(
                    alert, c["source"], o["final"], votes, 2 if kind == "score" else 1
                )
                if verdict is None and kind == "score" and len(votes) == 2:
                    verdict = semantic_decision(
                        alert, c["source"], o["final"], ballot_groups["adjudication", *slot], 1
                    )
                if verdict == "violated":
                    errors.append(f"candidate {slot}: confirmed semantic violation {alert}")
                    failed_keys.add(slot)
                elif verdict is None:
                    missing.append(f"semantic review {slot}: unresolved {alert}")
        except (KeyError, TypeError, ValueError, OSError) as exc:
            errors.append(f"{failure_kind} {slot or i}: {exc}")
            if slot and all(isinstance(x, (str, int)) for x in slot):
                failed_keys.add(slot)
    remaining = expected - seen
    if remaining:
        missing.append(
            f"missing outputs {len(remaining)}/{len(expected)}; by arm {dict(sorted(Counter(a for _, a, _ in remaining).items()))}"
        )
    if m.get("frozen"):
        order = m.get("order", [])
        require(all(isinstance(s, list) and len(s) == 3 for s in order), "invalid manifest execution order")
        eligible = {slot for slot in expected if slot[0] not in unavailable}
        require(
            len(order) == len(eligible) and {tuple(s) for s in order} == eligible,
            "frozen order does not cover the available evaluation slots",
        )

    return failed_keys


def selftest():
    """Synthetic checker fixtures only. Exercise the same validators used by verify."""
    passed = []

    def rejects(label, call):
        try:
            call()
        except ValueError:
            passed.append(label)
        else:
            raise ValueError(f"mutation survived: {label}")

    good = "차가운 조건에서 A는 8 ms, B는 12 ms였다. 유의한 차이를 확인하지 못했다. “보류”와 `run()`을 기록했다.\n"
    c = {
        "expected_action": "edit",
        "source": good,
        "protected": [{"literal": s, "count": 1} for s in ("8 ms", "12 ms", "“보류”", "`run()`")],
        "claims": [
            {"id": "A@cold", "patterns": [r"차가운 조건에서 A는 8 ms"]},
            {"id": "B", "patterns": [r"B는 12 ms"]},
            {"id": "significance", "patterns": [r"차이를 확인하지 못"]},
        ],
        "constraints": {"forbidden_patterns": [r"차이가 없었다"]},
    }

    def submit(s, row=c):
        require(not candidate(row, {"raw": s, "final": s}), "semantic review required")

    submit(good)
    passed.append("valid-preservation")
    for label, wrong in (
        ("swapped-values", good.replace("8 ms", "X").replace("12 ms", "8 ms").replace("X", "12 ms")),
        ("swapped-condition", good.replace("차가운", "따뜻한")),
        ("lost-negation", good.replace("확인하지 못했다", "확인했다")),
        ("overstated-null", good.replace("유의한 차이를 확인하지 못했다", "차이가 없었다")),
        ("quote", good.replace("“보류”", "“통과”")),
        ("code", good.replace("run()", "run(0)")),
        ("empty", " \n"),
    ):
        rejects(label, lambda s=wrong: submit(s))
    paraphrase = good.replace("차가운 조건에서 A는", "냉각 상태에서 A는")
    alerts = candidate(c, {"raw": paraphrase, "final": paraphrase})
    require(alerts == ["claim:A@cold"], "expected one binding alert on an equivalent paraphrase")
    review_entry = {
        "decision": "preserved",
        "source_quote": "차가운 조건",
        "final_quote": "냉각 상태",
        "reason": "같은 측정 상태이며 대상과 수치가 대응한다.",
    }
    vote = {"rater": "mock-1", "semantic_review": {alerts[0]: review_entry}}
    require(
        semantic_decision(alerts[0], good, paraphrase, [vote], 2) is None,
        "one of two expected reviewers cannot clear alert",
    )
    require(
        semantic_decision(alerts[0], good, paraphrase, [vote, dict(vote, rater="mock-2")], 2)
        == "preserved",
        "documented semantic review lost",
    )
    passed.append("reviewable-equivalent-wording")
    exact = dict(c, expected_action="no_change")
    submit(good, exact)
    rejects("trimmed-newline", lambda: submit(good.rstrip(), exact))
    rejects("raw-final-disagreement", lambda: candidate(c, {"raw": "note\n" + good, "final": good}))
    with TemporaryDirectory() as d:
        path = Path(d)
        for name in ("before", "after"):
            folder = path / name
            folder.mkdir()
            (folder / "note").write_bytes("앞\r\nold\r\n뒤".encode())
            (folder / "other").write_bytes(b"keep\r\n")
        row = dict(c, files={"note": "앞\r\nold\r\n뒤"}, target_ranges={"note": [[3, 6]]})
        (path / "after/note").write_bytes("앞\r\nnew text\r\n뒤".encode())

        def compare():
            file_assertions(row, snapshots(path / "before"), snapshots(path / "after"))

        compare()
        passed.append("authorized-range")
        (path / "after/note").write_bytes("앞\nnew text\r\n뒤".encode())
        rejects("outside-range-crlf", compare)
        (path / "after/note").write_bytes((path / "before/note").read_bytes())
        (path / "after/other").write_bytes(b"edited")
        rejects("unauthorized-file", compare)
        (path / "after/other").unlink()
        rejects("removed-file", compare)
    from reporting import review

    fake_case = {"id": "E02", "language": "ko", "assertions": ["a"]}
    fake_output = {"case_id": "E02", "arm": "personal", "repeat": 1, "status": "ok"}
    errors, missing = review([fake_case], [], {"seed": 42, "raters": {}}, [fake_output], [])
    require(not errors and any("score" in msg for msg in missing), "missing ballots were accepted")
    passed.append("missing-human-scores-incomplete")
    return passed


def lint(root):
    errors = static_contract(root)
    cases = jsonlines(root / "evals/cases.jsonl", errors)
    regs = jsonlines(root / "evals/regression-cases.jsonl", errors)
    schema(cases, True, errors)
    schema(regs, False, errors)
    families, texts = {}, {}
    for c in cases:
        for d, key in ((families, c.get("family_id")), (texts, c.get("source"))):
            if key and isinstance(key, str):
                if d.setdefault(key, c.get("split")) != c.get("split"):
                    errors.append(f"{c.get('id')}: family/source crosses split")
    try:
        probes = selftest()
    except ValueError as exc:
        errors.append(f"checker selftest: {exc}")
        probes = []
    return cases, regs, errors, probes


def emit(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False))


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="cmd", required=True)
    cmds.add_parser("lint")
    for cmd in ("verify", "report"):
        cmds.add_parser(cmd).add_argument("--outputs", required=True, type=Path)
    args = parser.parse_args()
    cases, regs, errors, probes = lint(ROOT)
    static_ok = not errors
    if args.cmd == "lint":
        emit(
            {
                "status": "PASS" if static_ok else "FAIL",
                "main": len(cases),
                "regression": len(regs),
                "checker_fixtures": probes,
                "errors": errors,
            }
        )
        return int(not static_ok)
    directory = args.outputs.resolve()
    if not static_ok:
        emit({"status": "FAIL", "stage": "lint", "errors": errors})
        return 1
    missing = []
    manifest_path = directory / "manifest.json"
    m = {}
    if not manifest_path.is_file():
        missing.append("manifest.json missing")
    else:
        m = parse(manifest_path.read_text(encoding="utf-8"))
        try:
            check_manifest(m, ROOT, directory, missing)
        except (KeyError, ValueError, TypeError) as exc:
            errors.append(f"manifest: {exc}")
    tables = []
    for filename in ("outputs.jsonl", "ratings.jsonl"):
        path = directory / filename
        if not path.is_file():
            missing.append(f"{filename} missing")
            tables.append([])
        else:
            tables.append(jsonlines(path, errors))
    outputs, ratings = tables
    from reporting import classify, report, review

    groups, _, _ = classify(cases, regs, m, outputs, ratings)
    failed_keys = validate_rows(cases, regs, m, outputs, directory, errors, missing, groups)
    rating_errors, rating_missing = review(cases, regs, m, outputs, ratings)
    errors.extend(rating_errors)
    missing.extend(rating_missing)
    if args.cmd == "report":
        result, code = report(
            cases,
            regs,
            m,
            outputs,
            ratings,
            static_ok,
            errors,
            missing,
            failed_keys=failed_keys,
            run_dir=directory,
        )
        emit(result)
        return code
    status = "FAIL" if errors else "INCOMPLETE" if missing else "PASS"
    emit(
        {
            "status": status,
            "outputs": len(outputs),
            "rating_records": len(ratings),
            "errors": errors,
            "missing": missing,
        }
    )
    return 1 if errors else 2 if missing else 0


if __name__ == "__main__":
    try:
        sys.exit(cli())
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, IndexError, re.error) as exc:
        emit({"status": "FAIL", "error": str(exc)})
        sys.exit(1)
