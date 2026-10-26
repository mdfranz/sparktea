#!/usr/bin/env python3
"""Run a standardized Monty benchmark task (basic_arith) across all 22 catalog models."""

import json
import os
import re
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from typing import Optional


@dataclass
class BenchmarkResult:
    model: str
    label: str
    provider: str
    route: str  # "openrouter" or "pydantic-gateway"
    gateway_banner_found: bool
    exit_code: int
    duration_s: float
    passed: bool
    answer_correct: bool
    extracted_answer: str
    code_executed: str
    tool_calls: int
    tool_errors: int
    requests: Optional[int] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    cost: Optional[str] = None
    error: Optional[str] = None
    stdout: str = ""
    stderr: str = ""


USAGE_RE = re.compile(
    r"usage:\s+requests=(\d+)\s+input_tokens=(\d+)\s+output_tokens=(\d+)\s+tool_calls=(\d+)\s+tool_errors=(\d+)\s+cost=(\$[\d.]+)"
)
TOOL_CALL_RE = re.compile(r"\[tool call\]\s+run_code\s+(.*)")
ANSWER_RE = re.compile(r"ANSWER:\s*([^\r\n]+)", re.IGNORECASE)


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


def extract_code(stderr: str) -> str:
    matches = TOOL_CALL_RE.findall(stderr)
    if not matches:
        return ""
    codes = []
    for m in matches:
        try:
            parsed = json.loads(m.strip())
            if isinstance(parsed, dict) and "code" in parsed:
                codes.append(parsed["code"])
            else:
                codes.append(m.strip())
        except Exception:
            codes.append(m.strip())
    return "\n---\n".join(codes)


def run_benchmark_for_model(model_id: str, label: str, provider: str, route: str, timeout: int = 120) -> BenchmarkResult:
    prompt = (
        "What is the sum of the squares of the integers 1 through 100? "
        "Use the run_code tool to compute it. End your reply with one line of the form \"ANSWER: <value>\", "
        "writing numbers without thousands separators unless asked otherwise."
    )
    cmd = [
        "./sparktea",
        "-model",
        model_id,
        "-code",
        "-prompt",
        prompt,
    ]

    start = time.time()
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        duration = round(time.time() - start, 2)
        stdout = proc.stdout.strip()
        stderr = proc.stderr.strip()
        exit_code = proc.returncode

        gateway_banner_found = "sparktea: routing" in stderr and "via pydantic gateway" in stderr
        usage = parse_usage(stderr)
        code_executed = extract_code(stderr)
        tool_calls = usage.get("tool_calls", stderr.count("[tool call] run_code"))
        tool_errors = usage.get("tool_errors", stderr.count("[tool error] run_code"))

        ans_match = ANSWER_RE.search(stdout)
        extracted_ans = ans_match.group(1).strip() if ans_match else ""
        clean_ans = extracted_ans.replace(",", "").replace(" ", "").rstrip(".")
        clean_stdout = stdout.replace(",", "").replace(" ", "")

        expected = "338350"
        answer_correct = (clean_ans == expected) or (expected in clean_stdout)
        passed = (exit_code == 0) and (tool_calls > 0) and answer_correct

        err_msg = None
        if exit_code != 0:
            err_msg = f"Non-zero exit code: {exit_code}"
        elif tool_calls == 0:
            err_msg = "run_code was never called"
        elif not answer_correct:
            err_msg = f"Expected 338350, extracted '{extracted_ans}'"

        return BenchmarkResult(
            model=model_id,
            label=label,
            provider=provider,
            route=route,
            gateway_banner_found=gateway_banner_found,
            exit_code=exit_code,
            duration_s=duration,
            passed=passed,
            answer_correct=answer_correct,
            extracted_answer=extracted_ans,
            code_executed=code_executed,
            tool_calls=tool_calls,
            tool_errors=tool_errors,
            requests=usage.get("requests"),
            input_tokens=usage.get("input_tokens"),
            output_tokens=usage.get("output_tokens"),
            cost=usage.get("cost"),
            error=err_msg,
            stdout=stdout,
            stderr=stderr,
        )
    except subprocess.TimeoutExpired:
        duration = round(time.time() - start, 2)
        return BenchmarkResult(
            model=model_id,
            label=label,
            provider=provider,
            route=route,
            gateway_banner_found=False,
            exit_code=-1,
            duration_s=duration,
            passed=False,
            answer_correct=False,
            extracted_answer="",
            code_executed="",
            tool_calls=0,
            tool_errors=0,
            error=f"Timed out after {timeout}s",
        )
    except Exception as e:
        duration = round(time.time() - start, 2)
        return BenchmarkResult(
            model=model_id,
            label=label,
            provider=provider,
            route=route,
            gateway_banner_found=False,
            exit_code=-2,
            duration_s=duration,
            passed=False,
            answer_correct=False,
            extracted_answer="",
            code_executed="",
            tool_calls=0,
            tool_errors=0,
            error=str(e),
        )


def generate_markdown_report(results, output_file="results/monty_basic_arith_results.md"):
    lines = [
        "# Monty Benchmark: `basic_arith` Across All Models",
        "",
        f"**Task**: Compute the sum of squares of integers 1..100 using Monty Code Mode (`expected: 338350`).",
        f"**Generated**: {time.strftime('%Y-%m-%d %H:%M:%S %Z')}",
        "",
        "| Model ID | Provider | Route | Status | Answer | Calls (Errors) | Time (s) | In / Out Tokens | Cost |",
        "| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]

    total_pass = 0
    total_cost = 0.0
    for r in results:
        status_icon = "✅ PASS" if r.passed else "❌ FAIL"
        if r.passed:
            total_pass += 1
        cost_f = float(r.cost.replace("$", "")) if r.cost else 0.0
        total_cost += cost_f
        tokens = f"{r.input_tokens or 0} / {r.output_tokens or 0}"
        calls = f"{r.tool_calls} ({r.tool_errors})"
        ans = r.extracted_answer or ("338350" if r.answer_correct else "None")
        lines.append(
            f"| `{r.model}` | {r.provider} | `{r.route}` | {status_icon} | `{ans}` | {calls} | {r.duration_s}s | {tokens} | {r.cost or '$0'} |"
        )

    lines.extend([
        "",
        f"**Summary**: {total_pass}/{len(results)} passed ({total_pass/len(results)*100:.1f}%) | **Total Cost**: ${total_cost:.4f}",
        "",
        "## Generated Python Code Samples",
        "",
    ])

    for r in results:
        lines.append(f"### `{r.model}` ({r.label})")
        if r.code_executed:
            lines.append("```python")
            lines.append(r.code_executed)
            lines.append("```")
        else:
            lines.append("_No code executed._")
        if r.error:
            lines.append(f"> **Error**: {r.error}")
        lines.append("")

    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    with open(output_file, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Markdown report written to {output_file}")


def main():
    target_filter = sys.argv[1] if len(sys.argv) > 1 else None
    models = list_models()
    if target_filter:
        models = [m for m in models if target_filter in m[0] or target_filter in m[1]]

    print(f"Running Monty basic_arith benchmark across {len(models)} models...")
    results = []

    for idx, (model_id, label, provider, route) in enumerate(models, 1):
        print(f"[{idx:02d}/{len(models)}] {model_id} ({label}) [{route}]... ", end="", flush=True)
        res = run_benchmark_for_model(model_id, label, provider, route)
        results.append(res)
        status = "PASS" if res.passed else "FAIL"
        print(f"[{status}] answer={res.extracted_answer or ('338350' if res.answer_correct else 'MISSING')} time={res.duration_s}s cost={res.cost or '$0'}")
        if not res.passed:
            print(f"     -> Error: {res.error}")

    # Write JSON and Markdown reports
    json_path = "results/monty_basic_arith_results.json"
    with open(json_path, "w") as f:
        json.dump([asdict(r) for r in results], f, indent=2)
    print(f"\nRaw results saved to {json_path}")

    generate_markdown_report(results, "results/monty_basic_arith_results.md")


if __name__ == "__main__":
    main()
