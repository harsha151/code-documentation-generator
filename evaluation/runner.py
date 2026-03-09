"""
Evaluation Runner
Runs all 10 scenarios, compares against baseline (no-tool), produces metrics report.
"""

import json
import time
from datetime import datetime
from typing import Optional, Callable

from evaluation.scenarios import SCENARIOS, get_scenario
from tools.code_parser import run_parse_code
from tools.doc_generator import run_generate_documentation


def run_baseline(scenario: dict) -> dict:
    """
    Baseline: directly call tools without agent (no LLM reasoning).
    Used for comparison against agent run.
    """
    start = time.time()
    try:
        parse_result = run_parse_code({
            "code": scenario["code"],
            "language": scenario["language"],
            "filename": scenario["filename"],
        })
        doc_result = run_generate_documentation({
            "parsed_code": parse_result["result"],
            "output_format": "markdown",
        })
        duration = (time.time() - start) * 1000
        parsed = parse_result["result"]
        doc = doc_result["result"]
        return {
            "success": parsed.get("parse_success", False),
            "parse_success": parsed.get("parse_success", False),
            "n_functions": len(parsed.get("functions", [])),
            "n_classes": len(parsed.get("classes", [])),
            "coverage_pct": doc.get("coverage_percent", 0),
            "doc_length": len(doc.get("rendered_content", "")),
            "duration_ms": round(duration, 2),
            "error": parsed.get("error_message"),
            "doc_content": doc.get("rendered_content", "")
        }
    except Exception as e:
        duration = (time.time() - start) * 1000
        return {"success": False, "error": str(e), "duration_ms": round(duration, 2)}


def run_all_baselines(on_progress: Optional[Callable] = None) -> dict:
    """Run baseline for all 10 scenarios."""
    results = {}
    for i, scenario in enumerate(SCENARIOS):
        if on_progress:
            on_progress(i + 1, len(SCENARIOS), scenario["name"])
        results[scenario["name"]] = run_baseline(scenario)
    return results


def validate_scenario_result(scenario: dict, result: dict) -> dict:
    """
    Validate agent or baseline result against scenario expectations.
    Returns pass/fail per expectation.
    """
    expected = scenario.get("expected", {})
    checks = {}

    if "parse_success" in expected:
        checks["parse_success"] = result.get("parse_success", False) == expected["parse_success"]

    if "min_functions" in expected:
        checks["min_functions"] = result.get("n_functions", 0) >= expected["min_functions"]

    if "min_classes" in expected:
        checks["min_classes"] = result.get("n_classes", 0) >= expected["min_classes"]

    if "coverage_min" in expected:
        checks["coverage_min"] = result.get("coverage_pct", 0) >= expected["coverage_min"]

    checks["overall"] = all(checks.values()) if checks else True
    return checks


def generate_report(baseline_results: dict, agent_results: Optional[dict] = None) -> str:
    """Generate a Markdown evaluation report."""
    lines = [
        "# Evaluation Report",
        f"Generated: {datetime.utcnow().isoformat()}",
        "",
        "## Baseline Results (Direct Tool Pipeline)\n",
        "| Scenario | Parse OK | Functions | Classes | Coverage | Duration |",
        "|----------|----------|-----------|---------|----------|----------|",
    ]
    for scenario in SCENARIOS:
        name = scenario["name"]
        r = baseline_results.get(name, {})
        parse_ok = "✅" if r.get("parse_success") else "❌"
        lines.append(
            f"| {name} | {parse_ok} | {r.get('n_functions', '?')} | "
            f"{r.get('n_classes', '?')} | {r.get('coverage_pct', '?')}% | "
            f"{r.get('duration_ms', '?')}ms |"
        )

    if agent_results:
        lines += [
            "",
            "## Agent Results\n",
            "| Scenario | Success | Steps | Coverage | Doc Length |",
            "|----------|---------|-------|----------|------------|",
        ]
        for scenario in SCENARIOS:
            name = scenario["name"]
            r = agent_results.get(name, {})
            ok = "✅" if r.get("success") else "❌"
            m = r.get("metrics", {})
            lines.append(
                f"| {name} | {ok} | {m.get('agent_steps', '?')} | "
                f"{m.get('documentation_coverage_pct', '?')}% | "
                f"{m.get('doc_length_chars', '?')} chars |"
            )

    # Summary stats
    successes = sum(1 for r in baseline_results.values() if r.get("parse_success"))
    lines += [
        "",
        "## Summary",
        f"- **Baseline parse success rate:** {successes}/{len(SCENARIOS)} "
        f"({round(successes/len(SCENARIOS)*100)}%)",
        f"- **Scenarios run:** {len(baseline_results)}",
        f"- **Error scenarios handled:** "
        f"{sum(1 for s in SCENARIOS if s.get('expected', {}).get('is_error_scenario'))}",
    ]

    return "\n".join(lines)
