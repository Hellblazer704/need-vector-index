"""Readable reports. Every one states the machine and the conditions."""

from __future__ import annotations

import math

from .recommend import Estimate, Recommendation
from .validate import Validation

_HEADLINE = {
    "not_needed": "No, you do not need a vector index.",
    "not_needed_but_cheaper": "No, you do not need a vector index, but one would be cheaper.",
    "needed": "Yes, you need a vector index for these targets.",
    "too_close": "Too close to call.",
    "impossible": "Nothing tested meets all of these targets.",
}
_OUTCOME = {
    "best": "The sample-based pick was the cheapest option at full size.",
    "costlier": "The sample-based pick met the targets, but was not the cheapest option.",
    "pick_misses_targets": "MISS: the sample-based pick fails the targets at full size.",
    "missed_a_fit": "MISS: the sample said nothing fits, but an option does at full size.",
    "undecided": "The sample was too close to call, and nothing clearly fitted.",
    "agreed_impossible": "The sample and the full run agree that nothing tested fits.",
}


def _cost(e: Estimate) -> float:
    return e.cost


def _num(x: float) -> str:
    if not math.isfinite(x):
        return "-"
    return f"{x:,.0f}" if abs(x) >= 100 else f"{x:.3g}"


def _line(e: Estimate) -> str:
    return (
        f"recall {e.recall:.3f}, p95 {_num(e.p95_ms)} ms, {_num(e.qps)} queries/s, "
        f"{_num(e.memory_mb)} MB, build {_num(e.build_s)} s"
    )


def _table(estimates: list[Estimate]) -> list[str]:
    out = [
        "| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |",
        "|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for e in sorted(estimates, key=lambda e: (not e.ok, e.cost)):
        answer = "yes" if e.ok else ("maybe: " if e.borderline else "no: ") + "; ".join(e.failures)
        out.append(
            f"| {e.name} | {'yes' if e.is_index else 'no'} | {e.recall:.3f} | {_num(e.p95_ms)} "
            f"| {_num(e.qps)} | {_num(e.memory_mb)} | {_num(e.build_s)} | {e.cost:.4g} "
            f"| {answer} |"
        )
    return out


def _conditions(c: dict) -> list[str]:
    t, m, cost = c["targets"], c["machine"], c["cost_model"]
    goals = [f"recall@{c['k']} of at least {t['recall']:g}"]
    if t["p95_ms"]:
        goals.append(f"p95 of at most {t['p95_ms']:g} ms")
    if t["qps"]:
        goals.append(f"at least {t['qps']:g} queries/s")
    if t["memory_mb"]:
        goals.append(f"at most {t['memory_mb']:g} MB")
    measured = ", ".join(f"{n:,}" for n in c["measured_rows"])
    how = f"predicted from samples of {measured}" if c["extrapolated"] else "all rows measured"
    load = cost["load_qps"] or t["qps"] or 1
    return [
        f"- Data: {c['rows']:,} rows x {c['dim']} dimensions, {c['metric']} ({how})",
        f"- Queries: {c['queries']:,}, of which {c['filtered_queries']:,} filtered",
        f"- Targets: {', '.join(goals)}",
        f"- Machine: {m['cpu']}, {m['system']}, {m['instruction_set']} kernels, "
        f"Python {m['python']}, NumPy {m['numpy']}",
        f"- Timing noise on this machine: about {c['timing_noise'] - 1:.0%} either way",
        f"- Latency: one query at a time on one thread, called from Python. "
        f"Throughput: {m['threads']} threads",
        f"- Cost: CPU cores busy at {load:g} queries/s with {cost['rebuilds_per_day']:g} rebuilds "
        f"a day, plus memory at {cost['gb_per_core']:g} GB per core. Relative, not money",
    ]


def recommendation_text(r: Recommendation) -> str:
    unsure_index = r.verdict == "needed" and not r.pick
    headline = "No plain scan will do, and an index may not either."
    out = [f"# {headline if unsure_index else _HEADLINE[r.verdict]}", ""]
    if r.pick:
        out += [f"**Use: {r.pick.name}**", "", _line(r.pick), ""]
    if unsure_index:
        out += [
            "Every plain scan clearly misses these targets. Some indexes come close, but none is "
            "predicted to meet them with enough margin.",
            "",
        ]
    near = r.near_misses
    if r.verdict == "too_close" and r.pick:  # it turns on the scans, whatever they cost
        near = sorted((e for e in r.estimates if e.borderline and not e.is_index), key=_cost)
    if near:
        cheaper = r.pick and near[0].cost < r.pick.cost
        out += [
            "These may meet the targets"
            + (f" and cost up to {1 - near[0].cost / r.pick.cost:.0%} less" if cheaper else "")
            + ", but the predicted margin is smaller than the known error:",
            "",
            *(f"- {e.name}: {_line(e)}" for e in near[:3]),
            "",
            "Measure more rows (`--sample-rows`) or run `validate` to settle it.",
            "",
        ]
    if r.verdict == "not_needed_but_cheaper":
        ratio = r.best_without_index.cost / r.pick.cost
        out += [
            f"Best without an index: {r.best_without_index.name}, at {ratio:.2g}x the cost.",
            "",
            _line(r.best_without_index),
            "",
        ]
    if r.verdict == "impossible" and r.estimates:
        near = min(r.estimates, key=lambda e: (len(e.failures), -e.recall))
        out += [f"Closest: {near.name}. It fails on: {'; '.join(near.failures)}.", ""]
    if r.warnings:
        out += ["## Warnings", "", *(f"- {w}" for w in r.warnings), ""]
    out += ["## Conditions", "", *_conditions(r.context), ""]
    out += ["## All options", "", *_table(r.estimates), ""]
    if r.skipped:
        out += ["Not measured:", "", *(f"- {s}" for s in r.skipped), ""]
    return "\n".join(out)


def validation_text(v: Validation) -> str:
    rec = v.recommendation
    out = [f"# {_OUTCOME[v.outcome]}", ""]
    verdict = {True: "right", False: "WRONG", None: "too close to call"}[v.verdict_correct]
    out += [f"- Index needed? The sample's answer was {verdict} ({rec.verdict} / {v.true_verdict})"]
    if rec.pick:
        out += [
            f"- Pick: {rec.pick.name}",
            f"  - predicted: {_line(rec.pick)}",
            f"  - measured: {_line(v.pick_at_full_size)}",
        ]
        if v.pick_at_full_size.failures:
            out += [f"  - fails: {'; '.join(v.pick_at_full_size.failures)}"]
    if v.true_best:
        out += [f"- True best: {v.true_best.name}", f"  - measured: {_line(v.true_best)}"]
    if v.regret is not None:
        out += [f"- Extra cost of the pick: {v.regret:.1%}"]
    out += ["", "## Conditions", "", *_conditions(rec.context), ""]
    out += ["## Every option at full size", "", *_table(v.measured), ""]
    predicted = {e.name: e for e in rec.estimates}
    out += [
        "## Prediction error",
        "",
        "| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |",
        "|---|---:|---:|---:|---:|",
    ]
    for e in v.measured:
        p = predicted[e.name]
        out.append(
            f"| {e.name} | {p.recall:.3f} | {e.recall:.3f} | {_num(p.p95_ms)} | {_num(e.p95_ms)} |"
        )
    return "\n".join([*out, ""])
