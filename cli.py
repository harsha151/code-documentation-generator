"""
CLI Runner — Run the Code Documentation Agent from command line.
Usage:
  python cli.py --code myfile.py --language python --seed 42 --format markdown
  python cli.py --scenario python_simple_functions --seed 42
  python cli.py --eval   (run all 10 evaluation scenarios)
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Ensure terminal output can handle emojis/unicode on Windows
if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

import argparse
import json
from evaluation.scenarios import SCENARIOS, get_scenario_by_name
from evaluation.runner import run_all_baselines, generate_report, run_baseline
from tools.code_parser import run_parse_code
from tools.doc_generator import run_generate_documentation


def run_tools_only(code: str, language: str, filename: str, output_format: str) -> dict:
    """Run just the tools pipeline (no agent, no API key needed)."""
    print(f"\n[parse_code] Parsing {filename}...")
    parse_result = run_parse_code({
        "code": code, "language": language, "filename": filename
    })
    pr = parse_result["result"]
    print(f"  ✅ Parsed: {len(pr.get('functions', []))} functions, "
          f"{len(pr.get('classes', []))} classes in {parse_result['duration_ms']}ms")

    if not pr.get("parse_success"):
        print(f"  ❌ Parse error: {pr.get('error_message')}")
        return parse_result

    print(f"\n[generate_documentation] Generating {output_format} docs...")
    doc_result = run_generate_documentation({
        "parsed_code": pr,
        "output_format": output_format,
        "include_examples": True,
    })
    dr = doc_result["result"]
    print(f"  ✅ Generated: {len(dr.get('rendered_content', ''))} chars, "
          f"coverage {dr.get('coverage_percent', 0)}% in {doc_result['duration_ms']}ms")

    return {"parse": parse_result, "doc": doc_result}


def main():
    parser = argparse.ArgumentParser(description="Code Documentation Generator CLI")
    parser.add_argument("--code",     help="Path to source code file")
    parser.add_argument("--language", default="python",
                        choices=["python", "javascript", "java"])
    parser.add_argument("--format",   default="markdown",
                        choices=["markdown", "json", "html"], dest="output_format")
    parser.add_argument("--seed",     type=int, default=42)
    parser.add_argument("--scenario", help="Run a named evaluation scenario")
    parser.add_argument("--eval",     action="store_true",
                        help="Run all 10 evaluation scenarios")
    parser.add_argument("--output",   help="Write documentation to this file")
    args = parser.parse_args()

    if args.eval:
        print("Running all 10 evaluation scenarios (baseline — no agent)...\n")
        results = {}
        for i, scenario in enumerate(SCENARIOS):
            print(f"[{i+1}/10] {scenario['name']}...", end=" ", flush=True)
            r = run_baseline(scenario)
            results[scenario["name"]] = r
            status = "✅" if r.get("parse_success") else "❌"
            print(f"{status} ({r.get('duration_ms', '?')}ms)")
        report = generate_report(results)
        print("\n" + report)
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(report)
            print(f"\nReport saved to {args.output}")
        return

    if args.scenario:
        sc = get_scenario_by_name(args.scenario)
        if not sc:
            names = [s["name"] for s in SCENARIOS]
            print(f"Unknown scenario. Available: {', '.join(names)}")
            sys.exit(1)
        code = sc["code"]
        language = sc["language"]
        filename = sc["filename"]
    elif args.code:
        with open(args.code) as f:
            code = f.read()
        language = args.language
        filename = os.path.basename(args.code)
    else:
        # Demo with built-in example
        print("No code file specified. Using built-in example...\n")
        sc = get_scenario_by_name("python_simple_functions")
        code = sc["code"]
        language = "python"
        filename = "math_utils.py"

    result = run_tools_only(code, language, filename, args.output_format)

    doc_content = ""
    if "doc" in result:
        doc_content = result["doc"]["result"].get("rendered_content", "")
        print("\n" + "="*60)
        print("GENERATED DOCUMENTATION:")
        print("="*60)
        print(doc_content[:2000])
        if len(doc_content) > 2000:
            print(f"... ({len(doc_content)} total chars)")

    if args.output and doc_content:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(doc_content)
        print(f"\n✅ Documentation saved to {args.output}")


if __name__ == "__main__":
    main()
