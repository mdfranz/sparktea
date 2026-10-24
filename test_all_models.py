#!/usr/bin/env python3
"""Run sparktea prompt tests across all available models, both OpenRouter and Pydantic Gateway, with and without Monty."""

import json
import os
import re
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from typing import Optional


@dataclass
class TestResult:
    model: str
    label: str
    provider: str
    route: str  # "openrouter" or "pydantic-gateway"
    mode: str  # "without_monty" or "with_monty"
    exit_code: int
    duration_s: float
    passed: bool
    gateway_banner_found: bool
    stdout: str
    stderr: str
    tool_called: bool
    tool_result: str
    requests: Optional[int] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    tool_calls: Optional[int] = None
    tool_errors: Optional[int] = None
    cost: Optional[str] = None
    error: Optional[str] = None


USAGE_RE = re.compile(
    r"usage:\s+requests=(\d+)\s+input_tokens=(\d+)\s+output_tokens=(\d+)\s+tool_calls=(\d+)\s+tool_errors=(\d+)\s+cost=(\$[\d.]+)"
)
TOOL_CALL_RE = re.compile(r"\[tool call\]\s+run_code\s+(.*)")
TOOL_RESULT_RE = re.compile(r"\[tool result\]\s+run_code\s+(.*)")


def parse_usage(stderr: str):
    m = USAGE_RE.search(stderr)
    if not m:
        return {}
    return {
        "requests": int(m.group(1)),
        "input_tokens": int(m.group(2)),
        "output_tokens": int(m.group(3)),
        "tool_calls": int(m.group(4)),
        "tool_errors": int(m.group(5)),
        "cost": m.group(6),
    }


def list_models():
    res = subprocess.run(
        ["./sparktea", "-list-models"],
        capture_output=True,
        text=True,
        check=True,
    )
    models = []
    for line in res.stdout.strip().split("\n"):
        if not line or "\t" not in line:
            continue
        model_id, label = line.split("\t", 1)
        provider = model_id.split(":", 1)[0]
        route = "pydantic-gateway" if provider in ("google", "anthropic", "openai") else "openrouter"
        models.append((model_id, label, provider, route))
    return models


def run_single_test(model_id: str, label: str, provider: str, route: str, with_monty: bool, timeout: int = 120) -> TestResult:
    mode = "with_monty" if with_monty else "without_monty"
    if with_monty:
        cmd = [
            "./sparktea",
            "-model",
            model_id,
            "-code",
            "-prompt",
            "Use run_code to compute 6 * 7. Reply with exactly the resulting number, nothing else.",
        ]
    else:
        cmd = [
            "./sparktea",
            "-model",
            model_id,
            "-prompt",
            "Reply with exactly one word: OK",
        ]

    start = time.time()
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        duration = round(time.time() - start, 2)
        stdout = proc.stdout.strip()
        stderr = proc.stderr.strip()
        exit_code = proc.returncode

        gateway_banner_found = "sparktea: routing" in stderr and "via pydantic gateway" in stderr
        tool_called = "[tool call] run_code" in stderr
        tool_res_match = TOOL_RESULT_RE.search(stderr)
        tool_result = tool_res_match.group(1).strip() if tool_res_match else ""

        usage = parse_usage(stderr)

        passed = exit_code == 0
        err_msg = None
        if not passed:
            err_msg = f"Non-zero exit code {exit_code}: {stderr[-200:] if stderr else stdout[-200:]}"
        elif route == "pydantic-gateway" and not gateway_banner_found:
            passed = False
            err_msg = "Expected Pydantic Gateway routing banner in stderr"
        elif with_monty:
            if not tool_called:
                passed = False
                err_msg = "run_code tool was not called"
            elif "42" not in tool_result and "42" not in stdout:
                passed = False
                err_msg = f"Expected 42, got tool_result={tool_result!r}, stdout={stdout!r}"
        else:
            if "OK" not in stdout.upper():
                passed = False
                err_msg = f"Expected 'OK' in response, got {stdout!r}"

        return TestResult(
            model=model_id,
            label=label,
            provider=provider,
            route=route,
            mode=mode,
            exit_code=exit_code,
            duration_s=duration,
            passed=passed,
            gateway_banner_found=gateway_banner_found,
            stdout=stdout,
            stderr=stderr,
            tool_called=tool_called,
            tool_result=tool_result,
            requests=usage.get("requests"),
            input_tokens=usage.get("input_tokens"),
            output_tokens=usage.get("output_tokens"),
            tool_calls=usage.get("tool_calls"),
            tool_errors=usage.get("tool_errors"),
            cost=usage.get("cost"),
            error=err_msg,
        )
    except subprocess.TimeoutExpired:
        duration = round(time.time() - start, 2)
        return TestResult(
            model=model_id,
            label=label,
            provider=provider,
            route=route,
            mode=mode,
            exit_code=-1,
            duration_s=duration,
            passed=False,
            gateway_banner_found=False,
            stdout="",
            stderr="",
            tool_called=False,
            tool_result="",
            error=f"Timeout expired after {timeout}s",
        )
    except Exception as e:
        duration = round(time.time() - start, 2)
        return TestResult(
            model=model_id,
            label=label,
            provider=provider,
            route=route,
            mode=mode,
            exit_code=-2,
            duration_s=duration,
            passed=False,
            gateway_banner_found=False,
            stdout="",
            stderr="",
            tool_called=False,
            tool_result="",
            error=str(e),
        )


def generate_markdown_report(models, model_map, output_file="results/model_test_results.md"):
    lines = [
        "# Model Test Results (OpenRouter & Pydantic Gateway)",
        "",
        f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S %Z')}",
        "",
        "This suite executes sparktea end-to-end against all catalog models across both",
        "**OpenRouter** (direct API) and **Pydantic AI Gateway** (Google Vertex, Anthropic, OpenAI routes).",
        "Each model is evaluated under two conditions:",
        "1. **Without Monty**: Single prompt (`Reply with exactly one word: OK`).",
        "2. **With Monty (Code Mode)**: Single prompt (`Use run_code to compute 6 * 7. Reply with exactly the resulting number, nothing else.`) verifying tool invocation in Monty sandbox and returned answer `42`.",
        "",
        "| Model ID | Label | Route | Gateway Confirmed | Without Monty | With Monty (Code Mode) | Total Cost |",
        "| :--- | :--- | :--- | :---: | :---: | :---: | :---: |",
    ]

    total_pass = 0
    total_tests = 0
    total_cost_usd = 0.0

    for m_id, label, provider, route in models:
        r_no = model_map[m_id].get("without_monty")
        r_m = model_map[m_id].get("with_monty")

        gw_confirmed = "Yes" if (r_no and r_no.gateway_banner_found) or (r_m and r_m.gateway_banner_found) else ("N/A (OpenRouter)" if route == "openrouter" else "No")

        st_no = f"{'✅ PASS' if r_no.passed else '❌ FAIL'} ({r_no.duration_s}s)" if r_no else "N/A"
        st_m = f"{'✅ PASS' if r_m.passed else '❌ FAIL'} ({r_m.duration_s}s)" if r_m else "N/A"

        cost_val = 0.0
        for r in (r_no, r_m):
            if r and r.cost:
                try:
                    cost_val += float(r.cost.replace("$", ""))
                except ValueError:
                    pass
            if r:
                total_tests += 1
                if r.passed:
                    total_pass += 1
        total_cost_usd += cost_val

        lines.append(f"| `{m_id}` | {label} | `{route}` | {gw_confirmed} | {st_no} | {st_m} | ${cost_val:.4f} |")

    lines.extend([
        "",
        f"**Overall Success Rate**: {total_pass}/{total_tests} passed ({total_pass/total_tests*100:.1f}%)" if total_tests else "",
        f"**Total Run Cost**: ${total_cost_usd:.4f}",
        "",
        "## Detailed Failure Notes",
        "",
    ])

    failures = []
    for m_id, label, provider, route in models:
        for mode in ("without_monty", "with_monty"):
            r = model_map[m_id].get(mode)
            if r and not r.passed:
                failures.append((m_id, mode, r.error, r.stderr))

    if not failures:
        lines.append("No failures recorded across all models.")
    else:
        for m_id, mode, err, stderr in failures:
            lines.append(f"### `{m_id}` ({mode})")
            lines.append(f"- **Error**: {err}")
            if stderr:
                lines.append(f"- **Stderr Output**:\n```\n{stderr[:400]}\n```")

    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    with open(output_file, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Markdown report written to {output_file}")


def main():
    target_filter = sys.argv[1] if len(sys.argv) > 1 else None
    models = list_models()
    if target_filter:
        models = [m for m in models if target_filter in m[0] or target_filter in m[1]]

    print(f"Loaded {len(models)} models to test.")
    all_results = []
    model_map = {}

    for idx, (model_id, label, provider, route) in enumerate(models, 1):
        print(f"\n[{idx}/{len(models)}] Testing {model_id} ({label})")
        print(f"  Route: {route}")
        model_map[model_id] = {}

        # 1. Without Monty
        print(f"  -> Without Monty (standard prompt)... ", end="", flush=True)
        res_no_monty = run_single_test(model_id, label, provider, route, with_monty=False)
        gw_status = " [Gateway: YES]" if res_no_monty.gateway_banner_found else ""
        status_no = "PASS" if res_no_monty.passed else "FAIL"
        print(f"[{status_no}]{gw_status} ({res_no_monty.duration_s}s, cost={res_no_monty.cost or '$0'})")
        if not res_no_monty.passed:
            print(f"     Error: {res_no_monty.error}")
        all_results.append(res_no_monty)
        model_map[model_id]["without_monty"] = res_no_monty

        # 2. With Monty
        print(f"  -> With Monty (Code Mode tool call)... ", end="", flush=True)
        res_monty = run_single_test(model_id, label, provider, route, with_monty=True)
        gw_status_m = " [Gateway: YES]" if res_monty.gateway_banner_found else ""
        status_m = "PASS" if res_monty.passed else "FAIL"
        print(f"[{status_m}]{gw_status_m} ({res_monty.duration_s}s, cost={res_monty.cost or '$0'})")
        if not res_monty.passed:
            print(f"     Error: {res_monty.error}")
        all_results.append(res_monty)
        model_map[model_id]["with_monty"] = res_monty

    # Save results to json
    results_json = "results/model_test_results.json"
    os.makedirs(os.path.dirname(results_json), exist_ok=True)
    with open(results_json, "w") as f:
        json.dump([asdict(r) for r in all_results], f, indent=2)
    print(f"\nRaw results saved to {results_json}")

    # Generate Markdown report
    generate_markdown_report(models, model_map, "results/model_test_results.md")

    # Summary table in console
    print("\n" + "=" * 90)
    print("ALL MODELS TEST SUMMARY")
    print("=" * 90)
    print(f"{'Model':<38} {'Route':<18} {'Without Monty':<16} {'With Monty':<16}")
    print("-" * 90)

    for (m_id, label, provider, route) in models:
        r_no = model_map[m_id].get("without_monty")
        r_m = model_map[m_id].get("with_monty")

        st_no = f"{'PASS' if r_no.passed else 'FAIL'} ({r_no.duration_s}s)" if r_no else "N/A"
        st_m = f"{'PASS' if r_m.passed else 'FAIL'} ({r_m.duration_s}s)" if r_m else "N/A"

        print(f"{m_id:<38} {route:<18} {st_no:<16} {st_m:<16}")


if __name__ == "__main__":
    main()
