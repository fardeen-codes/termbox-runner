"""Export formats for run manifests including SARIF v2.1.0 and JSONL."""

import json
from typing import Any, Dict, List
from termbox_runner.models import FailureMode, RunManifest, RunStatus


def to_sarif(manifest: RunManifest) -> Dict[str, Any]:
    """Convert a RunManifest into standard SARIF v2.1.0 report format."""
    results = []

    if manifest.failure_mode and manifest.failure_mode != FailureMode.PASSED:
        level = "error" if manifest.failure_mode in (FailureMode.ASSERTION_FAILED, FailureMode.OOM_KILLED) else "warning"
        results.append(
            {
                "ruleId": manifest.failure_mode.value,
                "level": level,
                "message": {
                    "text": manifest.failure_reason or f"Execution failed with mode {manifest.failure_mode.value}"
                },
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": manifest.task.main_cmd},
                            "region": {"startLine": 1},
                        }
                    }
                ],
            }
        )

    return {
        "$schema": "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "Termbox-Runner",
                        "version": "0.1.0",
                        "informationUri": "https://github.com/fardeen-codes/termbox-runner",
                    }
                },
                "invocations": [
                    {
                        "executionSuccessful": manifest.failure_mode == FailureMode.PASSED,
                        "exitCode": manifest.exit_code or 0,
                    }
                ],
                "results": results,
            }
        ],
    }


def runs_to_jsonl(runs: List[RunManifest]) -> str:
    """Serialize a list of RunManifest instances into newline-delimited JSON (JSONL)."""
    return "\n".join(r.model_dump_json() for r in runs)

def build_junit_xml(manifest: RunManifest) -> str:
    """Format run execution result as standard JUnit XML report."""
    time_s = manifest.duration_ms / 1000.0
    failures = 1 if manifest.failure_mode and manifest.failure_mode != FailureMode.PASSED else 0
    failure_tag = ""
    if failures:
        msg = manifest.failure_reason or manifest.failure_mode.value
        failure_tag = f'<failure message="{msg}" type="{manifest.failure_mode.value}"/>'
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="termbox" tests="1" failures="{failures}" errors="0" time="{time_s:.3f}">
  <testcase classname="termbox.runner" name="{manifest.run_id}" time="{time_s:.3f}">
    {failure_tag}
  </testcase>
</testsuite>'''

def export_runs_to_csv(runs: list) -> str:
    """Export list of run summaries into CSV format."""
    import csv, io
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["run_id", "status", "failure_mode", "exit_code", "duration_ms", "image", "main_cmd"])
    for r in runs:
        writer.writerow([r.run_id, r.status.value, r.failure_mode.value if r.failure_mode else "", r.exit_code, r.duration_ms, r.image, r.main_cmd])
    return out.getvalue()

def export_run_to_markdown(manifest: RunManifest) -> str:
    """Format run execution manifest as GitHub-flavored Markdown."""
    mode = manifest.failure_mode.value if manifest.failure_mode else manifest.status.value
    lines = [
        f"# Run Execution Report: `{manifest.run_id}`",
        f"- **Status**: {manifest.status.value}",
        f"- **Failure Mode**: {mode}",
        f"- **Exit Code**: {manifest.exit_code}",
        f"- **Duration**: {manifest.duration_ms:.2f}ms",
        f"- **Command**: `{manifest.task.main_cmd}`",
        "",
        "## Standard Output",
        "```",
        manifest.combined_stdout or "(empty)",
        "```",
    ]
    return "\n".join(lines)

def export_github_step_summary(manifest: RunManifest) -> str:
    """Generate concise summary suitable for $GITHUB_STEP_SUMMARY."""
    status_icon = "✅" if manifest.failure_mode == FailureMode.PASSED else "❌"
    return f"### {status_icon} Termbox Run: `{manifest.run_id}` ({manifest.duration_ms / 1000:.2f}s)"

def export_runs_to_ndjson(runs: list) -> str:
    """Serialize list of runs as newline-delimited JSON."""
    return "\n".join(r.model_dump_json() for r in runs)

def xml_escape(text: str) -> str:
    """Escape string for safe inclusion in XML attributes and elements."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

def export_sonarqube_generic_xml(manifest: RunManifest) -> str:
    """Export test results in SonarQube generic test execution XML format."""
    dur_ms = int(manifest.duration_ms)
    status_tag = "" if manifest.failure_mode == FailureMode.PASSED else f'<skipped message="{manifest.failure_mode.value}"/>'
    return f'''<testExecutions version="1">
  <file path="{manifest.task.main_cmd}">
    <testCase name="{manifest.run_id}" duration="{dur_ms}">
      {status_tag}
    </testCase>
  </file>
</testExecutions>'''

def export_tap_v13(manifest: RunManifest) -> str:
    """Export results conforming to Test Anything Protocol v13."""
    ok_str = "ok" if manifest.failure_mode == FailureMode.PASSED else "not ok"
    return f'''TAP version 13
1..1
{ok_str} 1 - {manifest.run_id} ({manifest.duration_ms:.1f}ms)
'''

def format_github_action_annotation(manifest: RunManifest) -> str:
    """Produce GitHub Actions ::error or ::notice command string."""
    level = "notice" if manifest.failure_mode == FailureMode.PASSED else "error"
    msg = manifest.failure_reason or (manifest.failure_mode.value if manifest.failure_mode else "Passed")
    return f"::{level} title=Termbox Run {manifest.run_id}::{msg}"

def format_slack_blocks_payload(manifest: RunManifest) -> dict:
    """Build rich Slack Block Kit notification message."""
    icon = ":white_check_mark:" if manifest.failure_mode == FailureMode.PASSED else ":x:"
    return {
        "blocks": [
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"{icon} *Termbox Run {manifest.run_id}* finished with *{manifest.status.value}* ({manifest.duration_ms:.1f}ms)"}
            }
        ]
    }

def format_discord_embed(manifest: RunManifest) -> dict:
    """Build Discord webhook embed notification payload."""
    color = 0x10B981 if manifest.failure_mode == FailureMode.PASSED else 0xEF4444
    return {
        "embeds": [
            {
                "title": f"Run {manifest.run_id}",
                "description": f"Status: {manifest.status.value} | Mode: {manifest.failure_mode.value if manifest.failure_mode else 'PASSED'}",
                "color": color
            }
        ]
    }

def sanitize_slack_mrkdwn(text: str) -> str:
    """Sanitize text to prevent Slack markdown injection."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def generate_github_step_summary(manifest: RunManifest) -> str:
    """Generate GitHub Actions $GITHUB_STEP_SUMMARY Markdown format."""
    status_icon = "✅" if manifest.status == RunStatus.COMPLETED and manifest.failure_mode == FailureMode.PASSED else "❌"
    lines = [
        f"### {status_icon} Termbox Execution Summary ({manifest.run_id})",
        "",
        "| Attribute | Value |",
        "| :--- | :--- |",
        f"| **Status** | `{manifest.status.value}` |",
        f"| **Failure Mode** | `{manifest.failure_mode.value if manifest.failure_mode else 'PASSED'}` |",
        f"| **Exit Code** | `{manifest.exit_code if manifest.exit_code is not None else '-'}` |",
        f"| **Duration** | `{manifest.duration_ms:.1f}ms` |",
        "",
        "#### Command",
        f"```bash\n{manifest.task.main_cmd}\n```",
    ]
    return "\n".join(lines)

def generate_gitlab_junit_xml(manifest: RunManifest) -> str:
    """Generate GitLab CI compliant JUnit XML format."""
    return f'<?xml version="1.0" encoding="UTF-8"?><testsuites><testsuite name="termbox" tests="1" failures="{1 if manifest.failure_mode and manifest.failure_mode != FailureMode.PASSED else 0}"><testcase name="{manifest.run_id}" classname="termbox.runner" time="{manifest.duration_ms / 1000.0:.3f}"/></testsuite></testsuites>'

def generate_teamcity_messages(manifest: RunManifest) -> list[str]:
    """Format execution events as TeamCity service messages."""
    name = f"TermboxTask_{manifest.run_id}"
    messages = [f"##teamcity[testStarted name='{name}']"]
    if manifest.failure_mode and manifest.failure_mode != FailureMode.PASSED:
        messages.append(f"##teamcity[testFailed name='{name}' message='{manifest.failure_mode.value}']")
    messages.append(f"##teamcity[testFinished name='{name}' duration='{int(manifest.duration_ms)}']")
    return messages

def generate_cobertura_xml(coverage_pct: float = 100.0, packages: list = None) -> str:
    """Generate Cobertura code coverage XML report."""
    line_rate = coverage_pct / 100.0
    return f'<?xml version="1.0"?><coverage line-rate="{line_rate:.2f}" branch-rate="{line_rate:.2f}" version="2.0.3"><packages/></coverage>'

def generate_sarif_report(manifest: RunManifest) -> dict:
    """Construct OASIS SARIF v2.1.0 diagnostic output structure."""
    results = []
    if manifest.failure_mode and manifest.failure_mode != FailureMode.PASSED:
        results.append({
            "ruleId": manifest.failure_mode.value,
            "level": "error",
            "message": {"text": manifest.failure_reason or f"Execution failed with {manifest.failure_mode.value}"},
            "locations": [{"physicalLocation": {"artifactLocation": {"uri": "sandbox://task"}}}]
        })
    return {
        "$schema": "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json",
        "version": "2.1.0",
        "runs": [{"tool": {"driver": {"name": "Termbox Runner", "version": "0.1.0"}}, "results": results}]
    }

def generate_lcov_coverage(source_file: str = "main.py", hit_lines: list = None) -> str:
    """Generate standard LCOV tracefile output."""
    hits = hit_lines or [1, 2, 3]
    lines = [f"TN:", f"SF:{source_file}"]
    for l in hits:
        lines.append(f"DA:{l},1")
    lines.append(f"LH:{len(hits)}")
    lines.append(f"LF:{len(hits)}")
    lines.append("end_of_record")
    return "\n".join(lines)

def format_run_csv_row(manifest: RunManifest) -> str:
    """Format run manifest into CSV record line."""
    mode = manifest.failure_mode.value if manifest.failure_mode else "PASSED"
    exit_c = manifest.exit_code if manifest.exit_code is not None else ""
    cmd_clean = manifest.task.main_cmd.replace('"', '""')
    return f'"{manifest.run_id}","{manifest.status.value}","{mode}","{exit_c}","{manifest.duration_ms:.1f}","{cmd_clean}"'

def serialize_jsonl_events(events: list) -> str:
    """Serialize list of telemetry or execution events into JSONL string."""
    import json
    return "\n".join(json.dumps(ev) for ev in events)

def generate_bazel_test_xml(manifest: RunManifest) -> str:
    """Format task execution results in Bazel test.xml convention."""
    status = "failed" if manifest.failure_mode and manifest.failure_mode != FailureMode.PASSED else "passed"
    return f'<?xml version="1.0" encoding="UTF-8"?><testsuites><testsuite name="bazel.test" tests="1" errors="0" failures="{1 if status == "failed" else 0}"><testcase name="{manifest.run_id}" status="{status}" time="{manifest.duration_ms / 1000.0:.3f}"/></testsuite></testsuites>'

def generate_ctrf_report(manifest: RunManifest) -> dict:
    """Generate CTRF standard JSON report for modern CI/CD dashboards."""
    passed = manifest.status == RunStatus.COMPLETED and (not manifest.failure_mode or manifest.failure_mode == FailureMode.PASSED)
    return {
        "reportFormat": "CTRF",
        "specVersion": "0.0.1",
        "results": {
            "tool": {"name": "termbox-runner"},
            "summary": {"tests": 1, "passed": 1 if passed else 0, "failed": 0 if passed else 1, "start": 0, "stop": int(manifest.duration_ms)},
            "tests": [{"name": manifest.run_id, "status": "passed" if passed else "failed", "duration": int(manifest.duration_ms)}]
        }
    }

def generate_allure_result_json(manifest: RunManifest) -> dict:
    """Generate standard Allure 2.x JSON test result structure."""
    status = "passed" if not manifest.failure_mode or manifest.failure_mode == FailureMode.PASSED else "failed"
    return {
        "name": f"TaskExecution_{manifest.run_id}",
        "status": status,
        "statusDetails": {"message": manifest.failure_reason or "Completed clean"},
        "stage": "finished",
        "start": int(manifest.duration_ms),
        "stop": int(manifest.duration_ms),
        "parameters": [{"name": "command", "value": manifest.task.main_cmd}],
        "labels": [{"name": "suite", "value": "termbox-runner"}, {"name": "framework", "value": "termbox"}]
    }

def generate_circleci_test_xml(manifest: RunManifest) -> str:
    """Format task execution results in CircleCI test results XML convention."""
    failures = 1 if manifest.failure_mode and manifest.failure_mode != FailureMode.PASSED else 0
    return f'<?xml version="1.0" encoding="UTF-8"?><testsuite name="circleci.task" tests="1" failures="{failures}" time="{manifest.duration_ms / 1000.0:.3f}"><testcase name="{manifest.run_id}" classname="termbox.runner"/></testsuite>'

def generate_azure_devops_test_json(manifest: RunManifest) -> dict:
    """Format task execution results in Azure DevOps Test Runs JSON schema."""
    outcome = "Passed" if not manifest.failure_mode or manifest.failure_mode == FailureMode.PASSED else "Failed"
    return {
        "title": f"Termbox Task {manifest.run_id}",
        "outcome": outcome,
        "durationInMs": int(manifest.duration_ms),
        "errorMessage": manifest.failure_reason if outcome == "Failed" else None,
        "runId": manifest.run_id
    }

def generate_bitbucket_report_xml(manifest: RunManifest) -> str:
    """Format results for Bitbucket Pipelines Test Reports."""
    passed = not manifest.failure_mode or manifest.failure_mode == FailureMode.PASSED
    return f'<?xml version="1.0" encoding="UTF-8"?><testcase name="{manifest.run_id}" status="{"SUCCESS" if passed else "FAILED"}" duration="{int(manifest.duration_ms)}"/>'

def generate_sonarqube_generic_xml(manifest: RunManifest) -> str:
    """Format results in SonarQube generic test execution XML schema."""
    passed = not manifest.failure_mode or manifest.failure_mode == FailureMode.PASSED
    inner = f'<testCase name="{manifest.run_id}" duration="{int(manifest.duration_ms)}"/>' if passed else f'<testCase name="{manifest.run_id}" duration="{int(manifest.duration_ms)}"><failure message="{manifest.failure_mode.value}"/></testCase>'
    return f'<testExecutions version="1"><file path="sandbox://task">{inner}</file></testExecutions>'

def generate_testrail_result_json(manifest: RunManifest, test_id: int = 1) -> dict:
    """Format task results for TestRail API add_result endpoint."""
    status_id = 1 if not manifest.failure_mode or manifest.failure_mode == FailureMode.PASSED else 5
    return {
        "test_id": test_id,
        "status_id": status_id,
        "comment": manifest.failure_reason or "Execution clean",
        "elapsed": f"{max(1, int(manifest.duration_ms / 1000))}s"
    }

def generate_status_badge_svg(status: str, label: str = "termbox") -> str:
    """Generate SVG status badge for GitHub READMEs or PR comments."""
    color = "#22c55e" if status.upper() in ("PASSED", "COMPLETED") else "#ef4444"
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="100" height="20"><rect width="50" height="20" fill="#1e293b"/><rect x="50" width="50" height="20" fill="{color}"/><text x="25" y="14" fill="#fff" font-size="11" text-anchor="middle">{label}</text><text x="75" y="14" fill="#fff" font-size="11" text-anchor="middle">{status}</text></svg>'

def format_multi_run_markdown_matrix(manifests: list[RunManifest]) -> str:
    """Generate Markdown evaluation summary comparison table."""
    lines = ["| Run ID | Status | Mode | Duration | Command |", "| :--- | :--- | :--- | :--- | :--- |"]
    for m in manifests:
        mode = m.failure_mode.value if m.failure_mode else "PASSED"
        lines.append(f"| `{m.run_id}` | `{m.status.value}` | `{mode}` | {m.duration_ms:.1f}ms | `{m.task.main_cmd[:25]}` |")
    return "\n".join(lines)

def encode_ndjson_event(event_type: str, payload: dict) -> str:
    """Encode single NDJSON event line."""
    import json
    return json.dumps({"event": event_type, "data": payload}) + "\n"

def generate_tap14_report(manifest: RunManifest) -> str:
    """Generate Test Anything Protocol (TAP) version 14 string."""
    passed = not manifest.failure_mode or manifest.failure_mode == FailureMode.PASSED
    ok_str = "ok" if passed else "not ok"
    lines = [
        "TAP version 14",
        "1..1",
        f"{ok_str} 1 - {manifest.run_id}",
        f"  ---",
        f"  duration_ms: {manifest.duration_ms:.1f}",
        f"  mode: {manifest.failure_mode.value if manifest.failure_mode else 'PASSED'}",
        f"  ..."
    ]
    return "\n".join(lines)

def sanitize_cdata_text(text: str) -> str:
    """Escape CDATA termination sequence in XML output."""
    return text.replace("]]>", "]]]]><![CDATA[>")

def format_teamcity_inspection(type_id: str, message: str, file_path: str = "main.py") -> str:
    """Generate TeamCity inspection message."""
    return f"##teamcity[inspectionType id='{type_id}' name='{type_id}' category='Security' description='Termbox finding']\n##teamcity[inspection typeId='{type_id}' message='{message}' file='{file_path}']"

def sign_webhook_payload(payload_bytes: bytes, secret: str) -> str:
    """Generate HMAC-SHA256 signature string for webhook security."""
    import hmac
    import hashlib
    return hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()

def generate_jenkins_test_xml(manifest: RunManifest) -> str:
    """Generate Jenkins JUnit plugin compliant XML report."""
    failed = manifest.failure_mode and manifest.failure_mode != FailureMode.PASSED
    return f'<?xml version="1.0" encoding="UTF-8"?><testsuite name="jenkins.runner" tests="1" failures="{1 if failed else 0}"><testcase classname="termbox.task" name="{manifest.run_id}" time="{manifest.duration_ms / 1000.0:.3f}"/></testsuite>'

def format_travis_log_section(section_name: str, content: str) -> str:
    """Format log with Travis CI fold markers (travis_fold:start/end)."""
    return f"travis_fold:start:{section_name}\ntravis_time:start:{section_name}\n{content}\ntravis_time:end:{section_name}\ntravis_fold:end:{section_name}"

def format_github_action_error(title: str, message: str, file: str = "main.py", line: int = 1) -> str:
    """Generate GitHub Actions workflow command error annotation string."""
    return f"::error file={file},line={line},title={title}::{message}"

def format_github_action_warning(title: str, message: str, file: str = "main.py", line: int = 1) -> str:
    """Generate GitHub Actions workflow command warning annotation string."""
    return f"::warning file={file},line={line},title={title}::{message}"

def generate_codecov_report(manifest: RunManifest, coverage_pct: float = 100.0) -> dict:
    """Construct Codecov custom upload payload."""
    return {
        "version": "1.0",
        "run_id": manifest.run_id,
        "coverage": coverage_pct,
        "status": "passed" if manifest.exit_code == 0 else "failed",
    }

def generate_github_check_run_payload(manifest: RunManifest, app_name: str = "Termbox Runner") -> dict:
    """Construct GitHub Checks API check-run payload."""
    conclusion = "success" if manifest.exit_code == 0 else "failure"
    return {
        "name": app_name,
        "head_sha": getattr(manifest.task, "git_commit", "main") or "main",
        "status": "completed",
        "conclusion": conclusion,
        "output": {
            "title": f"Run {manifest.run_id}: {conclusion.upper()}",
            "summary": f"Duration: {manifest.duration_ms:.1f}ms with exit code {manifest.exit_code}",
        },
    }

def generate_slack_block_notification(manifest: RunManifest) -> dict:
    """Construct Slack Block Kit message structure for run completion."""
    status_emoji = ":white_check_mark:" if manifest.exit_code == 0 else ":x:"
    return {
        "blocks": [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"{status_emoji} *Termbox Task Finished*: `{manifest.run_id}`",
                },
            },
            {
                "type": "context",
                "elements": [
                    {"type": "mrkdwn", "text": f"*Duration*: {manifest.duration_ms:.1f}ms | *Exit*: {manifest.exit_code}"}
                ],
            },
        ]
    }

def generate_discord_embed_notification(manifest: RunManifest) -> dict:
    """Construct Discord webhook embed payload."""
    color = 3066993 if manifest.exit_code == 0 else 15158332
    return {
        "embeds": [
            {
                "title": f"Termbox Run: {manifest.run_id}",
                "description": f"Main command: `{manifest.task.main_cmd}`",
                "color": color,
                "fields": [
                    {"name": "Exit Code", "value": str(manifest.exit_code), "inline": True},
                    {"name": "Duration", "value": f"{manifest.duration_ms:.1f}ms", "inline": True},
                ],
            }
        ]
    }

def generate_pagerduty_event(manifest: RunManifest, routing_key: str) -> dict:
    """Construct PagerDuty Events API v2 trigger alert for failures."""
    severity = "error" if manifest.exit_code != 0 else "info"
    return {
        "routing_key": routing_key,
        "event_action": "trigger" if manifest.exit_code != 0 else "resolve",
        "dedup_key": f"termbox-{manifest.run_id}",
        "payload": {
            "summary": f"Termbox run failure: {manifest.run_id}",
            "severity": severity,
            "source": "termbox-runner",
        },
    }

def generate_datadog_metric_series(manifest: RunManifest) -> dict:
    """Construct Datadog v2 metric series data point."""
    import time
    now = int(time.time())
    return {
        "series": [
            {
                "metric": "termbox.run.duration_ms",
                "type": 3,
                "points": [{"timestamp": now, "value": manifest.duration_ms}],
                "tags": [f"status:{'success' if manifest.exit_code == 0 else 'failure'}"],
            }
        ]
    }

def format_prometheus_push_metrics(manifest: RunManifest) -> str:
    """Format metrics for Prometheus Pushgateway text format."""
    lines = [
        f'termbox_task_duration_seconds{{run_id="{manifest.run_id}"}} {manifest.duration_ms / 1000.0:.4f}',
        f'termbox_task_exit_code{{run_id="{manifest.run_id}"}} {manifest.exit_code}',
    ]
    return "\n".join(lines) + "\n"

def calculate_total_junit_duration(durations: list[float]) -> float:
    """Calculate total suite runtime in seconds from millisecond list."""
    return sum(durations) / 1000.0

def is_valid_cobertura_xml(xml_content: str) -> bool:
    """Validate whether XML payload contains standard Cobertura structure."""
    return "<coverage" in xml_content and "</coverage>" in xml_content

def format_json_run_summary(manifest: RunManifest) -> str:
    """Format minimal JSON execution summary string."""
    import json
    return json.dumps({
        "run_id": manifest.run_id,
        "status": "passed" if manifest.exit_code == 0 else "failed",
        "duration_ms": manifest.duration_ms,
    })

def format_markdown_table_row(manifest: RunManifest) -> str:
    """Generate GitHub Flavored Markdown table row for execution manifest."""
    status = "PASSED" if manifest.exit_code == 0 else "FAILED"
    return f"| `{manifest.run_id[:8]}` | {status} | `{manifest.exit_code}` | {manifest.duration_ms:.1f}ms |"

def format_csv_run_row(manifest: RunManifest) -> str:
    """Format CSV row for run record."""
    return f"{manifest.run_id},{manifest.exit_code},{manifest.duration_ms:.2f}"

def calculate_webhook_backoff(attempt: int, base_delay: float = 1.0, max_delay: float = 60.0) -> float:
    """Compute exponential backoff delay for failed webhook retries."""
    return min(max_delay, base_delay * (2 ** max(0, attempt - 1)))

def get_webhook_signature_header() -> str:
    """Return standardized HTTP header for HMAC webhook signatures."""
    return "X-Termbox-Signature-256"

def format_buildkite_annotation(manifest: RunManifest) -> str:
    """Format markdown annotation for Buildkite agent annotate."""
    status = "PASSED" if manifest.exit_code == 0 else "FAILED"
    return f"### Termbox Run `{manifest.run_id}`: **{status}**\n- Exit Code: `{manifest.exit_code}`\n- Duration: `{manifest.duration_ms:.1f}ms`"

def generate_gitlab_code_quality_json(manifest: RunManifest) -> list[dict]:
    """Generate GitLab Code Quality report JSON list for failed runs."""
    if manifest.exit_code == 0:
        return []
    return [{
        "description": manifest.failure_reason or f"Run {manifest.run_id} failed with exit code {manifest.exit_code}",
        "check_name": "termbox-runner",
        "fingerprint": manifest.run_id,
        "severity": "major",
        "location": {"path": "main.py", "lines": {"begin": 1}},
    }]

def strip_ansi_escape_codes(text: str) -> str:
    """Strip ANSI color and control escape sequences from terminal output."""
    import re
    return re.sub(r"\x1b\[[0-9;]*[a-zA-Z]", "", text)

def truncate_log_preview(text: str, max_chars: int = 500) -> str:
    """Truncate log text to max_chars with ellipsis indicator."""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "... [truncated]"

def format_plain_text_report(manifest: RunManifest) -> str:
    """Format human-readable plain text execution report."""
    status = "PASSED" if manifest.exit_code == 0 else "FAILED"
    return (
        f"Run ID: {manifest.run_id}\n"
        f"Status: {status}\n"
        f"Exit Code: {manifest.exit_code}\n"
        f"Duration: {manifest.duration_ms:.2f}ms\n"
    )

def format_woodpecker_summary(manifest: RunManifest) -> str:
    """Format concise Woodpecker CI step summary line."""
    status = "PASS" if manifest.exit_code == 0 else "FAIL"
    return f"[woodpecker] run={manifest.run_id} status={status} exit={manifest.exit_code} duration_ms={manifest.duration_ms:.1f}"

def format_drone_badge_url(repo_slug: str, branch: str = "main") -> str:
    """Construct Drone CI status badge markdown URL."""
    return f"https://cloud.drone.io/api/badges/{repo_slug}/status.svg?ref=refs/heads/{branch}"

def escape_xml_text(text: str) -> str:
    """Escape XML special characters in report fields."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )

def wrap_markdown_code_block(content: str, lang: str = "text") -> str:
    """Wrap log or code snippet in fenced markdown block."""
    return f"```{lang}\n{content}\n```"

def format_circleci_badge_url(vcs: str, org: str, repo: str, branch: str = "main") -> str:
    """Construct CircleCI status badge SVG URL."""
    return f"https://circleci.com/{vcs}/{org}/{repo}.svg?style=shield&branch={branch}"

def format_github_badge_url(owner: str, repo: str, workflow: str = "ci.yml") -> str:
    """Construct GitHub Actions workflow status badge URL."""
    return f"https://github.com/{owner}/{repo}/actions/workflows/{workflow}/badge.svg"

def format_yaml_frontmatter(manifest: RunManifest) -> str:
    """Format YAML frontmatter block for markdown run reports."""
    return (
        "---\n"
        f"run_id: {manifest.run_id}\n"
        f"exit_code: {manifest.exit_code}\n"
        f"duration_ms: {manifest.duration_ms:.2f}\n"
        "---\n"
    )

def wrap_html_pre_block(text: str) -> str:
    """Escape HTML characters and wrap log output in a <pre> block."""
    escaped = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f"<pre>{escaped}</pre>"

def serialize_single_jsonl(manifest: RunManifest) -> str:
    """Serialize a single RunManifest to a compact JSONL line."""
    import json
    return json.dumps({
        "run_id": manifest.run_id,
        "exit_code": manifest.exit_code,
        "duration_ms": manifest.duration_ms,
    }, separators=(",", ":"))

def format_iso_duration(duration_ms: float) -> str:
    """Format millisecond duration as ISO-8601 duration string (e.g. PT1.250S)."""
    return f"PT{duration_ms / 1000.0:.3f}S"

def format_gitlab_badge_url(namespace: str, project: str, branch: str = "main") -> str:
    """Construct GitLab pipeline status badge SVG URL."""
    return f"https://gitlab.com/{namespace}/{project}/badges/{branch}/pipeline.svg"

def format_bitbucket_badge_url(workspace: str, repo: str, branch: str = "main") -> str:
    """Construct Bitbucket Pipelines status badge URL."""
    return f"https://img.shields.io/bitbucket/pipelines/{workspace}/{repo}/{branch}"

def format_shields_io_badge(label: str, message: str, color: str = "brightgreen") -> str:
    """Construct shields.io static badge URL."""
    return f"https://img.shields.io/badge/{label}-{message}-{color}"

def format_markdown_link(label: str, url: str) -> str:
    """Format standard Markdown hyperlink."""
    return f"[{label}]({url})"

def format_markdown_callout(kind: str, body: str) -> str:
    """Format GitHub Flavored Markdown alert callout block."""
    return f"> [!{kind.upper()}]\n> {body}"

def format_tsv_run_row(manifest: RunManifest) -> str:
    """Format tab-separated values (TSV) row for run manifest."""
    return f"{manifest.run_id}\t{manifest.exit_code}\t{manifest.duration_ms:.2f}"

def format_logfmt_line(manifest: RunManifest) -> str:
    """Format structured logfmt line for log aggregators."""
    return f"run_id={manifest.run_id} exit_code={manifest.exit_code} duration_ms={manifest.duration_ms:.2f}"

def generate_mattermost_attachment(manifest: RunManifest) -> dict:
    """Construct Mattermost webhook attachment payload."""
    color = "#2eb886" if manifest.exit_code == 0 else "#a30200"
    return {
        "attachments": [{
            "fallback": f"Termbox Run {manifest.run_id}",
            "color": color,
            "title": f"Run {manifest.run_id}",
            "text": f"Exit Code: {manifest.exit_code} | Duration: {manifest.duration_ms:.1f}ms",
        }]
    }

def generate_msteams_card_payload(manifest: RunManifest) -> dict:
    """Construct Microsoft Teams MessageCard payload."""
    theme = "00FF00" if manifest.exit_code == 0 else "FF0000"
    return {
        "@type": "MessageCard",
        "@context": "http://schema.org/extensions",
        "themeColor": theme,
        "summary": f"Termbox Run {manifest.run_id}",
        "sections": [{
            "activityTitle": f"Termbox Run `{manifest.run_id}`",
            "facts": [
                {"name": "Exit Code", "value": str(manifest.exit_code)},
                {"name": "Duration", "value": f"{manifest.duration_ms:.1f}ms"},
            ],
        }],
    }

def generate_opsgenie_alert(manifest: RunManifest) -> dict:
    """Construct Opsgenie Alert API payload for failed executions."""
    return {
        "message": f"Termbox run {manifest.run_id} exited with {manifest.exit_code}",
        "alias": f"termbox-{manifest.run_id}",
        "priority": "P2" if manifest.exit_code != 0 else "P5",
    }

def format_github_notice_command(message: str, file: str = "main.py", line: int = 1) -> str:
    """Generate GitHub Actions ::notice workflow command."""
    return f"::notice file={file},line={line}::{message}"

def format_github_group_block(title: str, body: str) -> str:
    """Wrap log output in GitHub Actions collapsible ::group:: markers."""
    return f"::group::{title}\n{body}\n::endgroup::"

def format_azure_logging_issue(message: str, kind: str = "error") -> str:
    """Format Azure Pipelines ##vso[task.logissue] command."""
    return f"##vso[task.logissue type={kind}]{message}"

def format_gitlab_section_block(section_id: str, header: str, body: str) -> str:
    """Wrap log output in GitLab CI collapsible section markers."""
    return f"section_start:0:{section_id}\r\x1b[0K{header}\n{body}\nsection_end:0:{section_id}\r\x1b[0K"

def sanitize_csv_cell(value: str) -> str:
    """Prevent CSV formula injection by prefixing leading =, +, -, @."""
    if value and value[0] in ("=", "+", "-", "@"):
        return "'" + value
    return value

def format_render_deploy_payload(manifest: RunManifest) -> dict:
    """Format webhook payload for Render deploy notifications."""
    return {
        "run_id": manifest.run_id,
        "status": "succeeded" if manifest.exit_code == 0 else "failed",
        "duration_ms": manifest.duration_ms,
    }

def format_linear_issue_markdown(manifest: RunManifest) -> str:
    """Format Linear issue markdown body for a failed run."""
    return f"## Termbox Failure: `{manifest.run_id}`\n\n- **Exit Code:** `{manifest.exit_code}`\n- **Duration:** `{manifest.duration_ms:.1f}ms`"

def format_jira_wiki_summary(manifest: RunManifest) -> str:
    """Format Jira wiki markup summary block for a run."""
    return f"h3. Termbox Run {manifest.run_id}\n* Exit Code: {{{{ {manifest.exit_code} }}}}\n* Duration: {manifest.duration_ms:.1f}ms"

def wrap_ansi_bold(text: str) -> str:
    """Wrap string in ANSI bold escape codes."""
    return f"\033[1m{text}\033[0m"

def format_github_pr_comment(manifest: RunManifest) -> str:
    """Format GitHub Pull Request comment body summarizing a run."""
    badge = "✅ PASSED" if manifest.exit_code == 0 else "❌ FAILED"
    return f"### Termbox Evaluation: {badge}\n\n- **Run ID:** `{manifest.run_id}`\n- **Exit Code:** `{manifest.exit_code}`\n- **Duration:** `{manifest.duration_ms:.1f}ms`"

def format_gitlab_mr_note(manifest: RunManifest) -> str:
    """Format GitLab Merge Request note markdown body."""
    state = "passed" if manifest.exit_code == 0 else "failed"
    return f"**Termbox Runner** `{manifest.run_id}` {state} in `{manifest.duration_ms:.1f}ms`."

def format_bitbucket_pr_comment(manifest: RunManifest) -> str:
    """Format Bitbucket Pull Request comment text."""
    return f"Termbox Run {manifest.run_id}: exit={manifest.exit_code}, duration={manifest.duration_ms:.1f}ms"

def format_prometheus_gauge_line(metric_name: str, value: float, labels: dict[str, str] | None = None) -> str:
    """Format a single Prometheus text exposition gauge line."""
    if not labels:
        return f"{metric_name} {value}"
    label_str = ",".join(f'{k}="{v}"' for k, v in sorted(labels.items()))
    return f"{metric_name}{{{label_str}}} {value}"

def append_openmetrics_eof(body: str) -> str:
    """Append required # EOF sentinel to OpenMetrics exposition text."""
    return body.rstrip("\n") + "\n# EOF\n"

def format_influxdb_line_protocol(manifest: RunManifest, measurement: str = "termbox_runs") -> str:
    """Format run manifest as InfluxDB line protocol point."""
    return f"{measurement},run_id={manifest.run_id} exit_code={manifest.exit_code}i,duration_ms={manifest.duration_ms:.2f}"

def format_graphite_metric(metric_path: str, value: float, timestamp_s: int) -> str:
    """Format Graphite plaintext protocol line."""
    return f"{metric_path} {value} {timestamp_s}"

def format_statsd_timing(bucket: str, duration_ms: float) -> str:
    """Format StatsD timer metric string."""
    return f"{bucket}:{duration_ms:.2f}|ms"

def format_statsd_counter(bucket: str, count: int = 1) -> str:
    """Format StatsD counter metric string."""
    return f"{bucket}:{count}|c"

def generate_cloudwatch_emf_payload(manifest: RunManifest, namespace: str = "TermboxRunner") -> dict:
    """Construct AWS CloudWatch EMF JSON log payload."""
    return {
        "_aws": {
            "CloudWatchMetrics": [{
                "Namespace": namespace,
                "Dimensions": [["RunId"]],
                "Metrics": [{"Name": "DurationMs", "Unit": "Milliseconds"}],
            }]
        },
        "RunId": manifest.run_id,
        "DurationMs": manifest.duration_ms,
        "ExitCode": manifest.exit_code,
    }

def generate_sentry_breadcrumb(manifest: RunManifest) -> dict:
    """Construct Sentry breadcrumb dictionary for a task run."""
    return {
        "category": "termbox.run",
        "message": f"Run {manifest.run_id} exited {manifest.exit_code}",
        "level": "info" if manifest.exit_code == 0 else "error",
        "data": {"duration_ms": manifest.duration_ms},
    }

def generate_splunk_hec_event(manifest: RunManifest, sourcetype: str = "termbox:run") -> dict:
    """Construct Splunk HTTP Event Collector (HEC) JSON payload."""
    return {
        "sourcetype": sourcetype,
        "event": {
            "run_id": manifest.run_id,
            "exit_code": manifest.exit_code,
            "duration_ms": manifest.duration_ms,
        },
    }

def format_es_bulk_index_action(index_name: str, doc_id: str) -> str:
    """Format Elasticsearch _bulk index metadata line."""
    import json
    return json.dumps({"index": {"_index": index_name, "_id": doc_id}}, separators=(",", ":"))

def generate_loki_push_payload(manifest: RunManifest, timestamp_ns: str = "0") -> dict:
    """Construct Grafana Loki /loki/api/v1/push JSON payload."""
    return {
        "streams": [{
            "stream": {"app": "termbox-runner", "run_id": manifest.run_id},
            "values": [[timestamp_ns, f"exit_code={manifest.exit_code} duration_ms={manifest.duration_ms:.2f}"]],
        }]
    }

def generate_newrelic_event(manifest: RunManifest) -> dict:
    """Construct New Relic Insights custom event dictionary."""
    return {
        "eventType": "TermboxRun",
        "runId": manifest.run_id,
        "exitCode": manifest.exit_code,
        "durationMs": manifest.duration_ms,
    }

def generate_honeycomb_event(manifest: RunManifest) -> dict:
    """Construct Honeycomb structured telemetry event dictionary."""
    return {
        "name": "termbox.run",
        "run_id": manifest.run_id,
        "exit_code": manifest.exit_code,
        "duration_ms": manifest.duration_ms,
    }

def format_victoriametrics_json_line(metric_name: str, value: float, run_id: str) -> str:
    """Format VictoriaMetrics /api/v1/import JSON line."""
    import json
    return json.dumps({"metric": {"__name__": metric_name, "run_id": run_id}, "values": [value]})

def format_syslog_rfc5424(manifest: RunManifest, app_name: str = "termbox") -> str:
    """Format concise RFC 5424 syslog line."""
    pri = 14 if manifest.exit_code == 0 else 11
    return f"<{pri}>1 - - {app_name} - {manifest.run_id} - exit={manifest.exit_code} duration_ms={manifest.duration_ms:.1f}"

def format_cef_log_line(manifest: RunManifest) -> str:
    """Format ArcSight Common Event Format (CEF) log line."""
    sev = 2 if manifest.exit_code == 0 else 7
    return f"CEF:0|Termbox|Runner|1.0|{manifest.exit_code}|TaskRun|{sev}|externalId={manifest.run_id}"

def format_markdown_badge(alt: str, img_url: str, link_url: str = "") -> str:
    """Format Markdown badge image or linked badge."""
    img = f"![{alt}]({img_url})"
    return f"[{img}]({link_url})" if link_url else img

def format_html_table_row(manifest: RunManifest) -> str:
    """Format HTML <tr> row for run summary table."""
    return f"<tr><td>{manifest.run_id}</td><td>{manifest.exit_code}</td><td>{manifest.duration_ms:.1f}ms</td></tr>"

def format_rst_summary_line(manifest: RunManifest) -> str:
    """Format reStructuredText bullet item for run manifest."""
    return f"* ``{manifest.run_id}``: exit ``{manifest.exit_code}`` ({manifest.duration_ms:.1f}ms)"

def format_asciidoc_bullet(manifest: RunManifest) -> str:
    """Format AsciiDoc bullet line for run manifest."""
    return f"* `{manifest.run_id}` — exit `{manifest.exit_code}` ({manifest.duration_ms:.1f}ms)"

def format_org_table_row(manifest: RunManifest) -> str:
    """Format Emacs Org-mode table row."""
    return f"| {manifest.run_id} | {manifest.exit_code} | {manifest.duration_ms:.1f}ms |"

def format_toml_run_metadata(manifest: RunManifest) -> str:
    """Format TOML section representing run metadata."""
    return f'[run]\nid = "{manifest.run_id}"\nexit_code = {manifest.exit_code}\nduration_ms = {manifest.duration_ms:.2f}\n'

def format_ini_run_metadata(manifest: RunManifest) -> str:
    """Format INI section representing run metadata."""
    return f"[{manifest.run_id}]\nexit_code = {manifest.exit_code}\nduration_ms = {manifest.duration_ms:.2f}\n"

def format_dotenv_run_vars(manifest: RunManifest) -> str:
    """Format .env key-value pairs for run result."""
    return f"TERMBOX_RUN_ID={manifest.run_id}\nTERMBOX_EXIT_CODE={manifest.exit_code}\nTERMBOX_DURATION_MS={manifest.duration_ms:.2f}"

def format_github_output_vars(manifest: RunManifest) -> str:
    """Format key=value lines for $GITHUB_OUTPUT."""
    return f"run_id={manifest.run_id}\nexit_code={manifest.exit_code}\nduration_ms={manifest.duration_ms:.2f}"

def format_gitlab_dotenv_artifact(manifest: RunManifest) -> str:
    """Format GitLab CI reports:dotenv key-value pairs."""
    return f"RUN_ID={manifest.run_id}\nEXIT_CODE={manifest.exit_code}\nDURATION_MS={manifest.duration_ms:.2f}"

def format_buildbot_log_header(step_name: str, run_id: str) -> str:
    """Format Buildbot log header banner."""
    return f"=== [Buildbot] {step_name} ({run_id}) ==="

def generate_concourse_metadata(manifest: RunManifest) -> list[dict[str, str]]:
    """Construct Concourse CI resource version metadata list."""
    return [
        {"name": "run_id", "value": manifest.run_id},
        {"name": "exit_code", "value": str(manifest.exit_code)},
        {"name": "duration_ms", "value": f"{manifest.duration_ms:.2f}"},
    ]

def generate_tekton_result_json(manifest: RunManifest) -> dict:
    """Construct Tekton Pipelines TaskRun result summary."""
    return {"run_id": manifest.run_id, "exit_code": str(manifest.exit_code), "duration_ms": f"{manifest.duration_ms:.2f}"}

def generate_argo_output_params(manifest: RunManifest) -> list[dict[str, str]]:
    """Construct Argo Workflows output.parameters list."""
    return [
        {"name": "run-id", "value": manifest.run_id},
        {"name": "exit-code", "value": str(manifest.exit_code)},
    ]

def format_harness_output_var(name: str, value: str) -> str:
    """Format Harness CI step output variable assignment."""
    return f"{name}={value}"

def format_semaphore_artifact_push(file_path: str) -> str:
    """Format Semaphore CI artifact push command."""
    return f"artifact push job {file_path}"

def format_travis_ansi_green(text: str) -> str:
    """Wrap text in ANSI green for Travis CI logs."""
    return f"\033[32m{text}\033[0m"

def format_ansi_red(text: str) -> str:
    """Wrap text in ANSI red escape codes."""
    return f"\033[31m{text}\033[0m"

def format_ansi_yellow(text: str) -> str:
    """Wrap text in ANSI yellow escape codes."""
    return f"\033[33m{text}\033[0m"

def format_ansi_cyan(text: str) -> str:
    """Wrap text in ANSI cyan escape codes."""
    return f"\033[36m{text}\033[0m"

def generate_raygun_payload(manifest: RunManifest) -> dict:
    """Construct Raygun error tracking payload for failed runs."""
    return {
        "occurredOn": "2026-12-10T00:00:00Z",
        "details": {
            "machineName": "termbox-sandbox",
            "error": {"message": f"Run {manifest.run_id} exited {manifest.exit_code}"},
        },
    }

def generate_bugsnag_payload(manifest: RunManifest, api_key: str = "key") -> dict:
    """Construct Bugsnag Error Reporting API payload."""
    return {
        "apiKey": api_key,
        "events": [{
            "exceptions": [{"errorClass": "TermboxRunFailure", "message": f"Exit code {manifest.exit_code}"}],
            "metaData": {"run": {"run_id": manifest.run_id, "duration_ms": manifest.duration_ms}},
        }],
    }

def generate_rollbar_payload(manifest: RunManifest, access_token: str = "token") -> dict:
    """Construct Rollbar item payload."""
    return {
        "access_token": access_token,
        "data": {
            "environment": "sandbox",
            "level": "info" if manifest.exit_code == 0 else "error",
            "body": {"message": {"body": f"Run {manifest.run_id} exit={manifest.exit_code}"}},
        },
    }

def format_prometheus_counter_line(metric_name: str, count: int, labels: dict[str, str] | None = None) -> str:
    """Format Prometheus counter total exposition line."""
    if not labels:
        return f"{metric_name}_total {count}"
    label_str = ",".join(f'{k}="{v}"' for k, v in sorted(labels.items()))
    return f"{metric_name}_total{{{label_str}}} {count}"

def format_markdown_checklist_item(manifest: RunManifest) -> str:
    """Format GitHub Flavored Markdown task list item for run."""
    mark = "x" if manifest.exit_code == 0 else " "
    return f"- [{mark}] `{manifest.run_id}` ({manifest.duration_ms:.1f}ms)"

def format_pretty_json_summary(manifest: RunManifest) -> str:
    """Format indented JSON summary for CLI or report output."""
    import json
    return json.dumps({
        "run_id": manifest.run_id,
        "exit_code": manifest.exit_code,
        "duration_ms": manifest.duration_ms,
    }, indent=2)

def generate_cyclonedx_metadata(manifest: RunManifest) -> dict:
    """Construct minimal CycloneDX BOM metadata block for a run."""
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "metadata": {"component": {"type": "application", "name": manifest.run_id}},
    }

def generate_spdx_header(manifest: RunManifest) -> dict:
    """Construct minimal SPDX 2.3 document header."""
    return {
        "spdxVersion": "SPDX-2.3",
        "dataLicense": "CC0-1.0",
        "SPDXID": "SPDXRef-DOCUMENT",
        "name": f"termbox-{manifest.run_id}",
    }

def generate_otlp_span_dict(manifest: RunManifest) -> dict:
    """Construct minimal OTLP-compatible span dictionary."""
    return {
        "name": "termbox.run",
        "attributes": [
            {"key": "termbox.run_id", "value": {"stringValue": manifest.run_id}},
            {"key": "termbox.exit_code", "value": {"intValue": manifest.exit_code}},
        ],
    }

def generate_cloudevent_envelope(manifest: RunManifest) -> dict:
    """Construct CNCF CloudEvents v1.0 JSON envelope for run completion."""
    return {
        "specversion": "1.0",
        "type": "io.termbox.run.completed",
        "source": "/termbox-runner",
        "id": manifest.run_id,
        "data": {"exit_code": manifest.exit_code, "duration_ms": manifest.duration_ms},
    }

def get_webhook_event_header(event_type: str = "run.completed") -> dict[str, str]:
    """Return standard webhook event headers."""
    return {"X-Termbox-Event": event_type, "Content-Type": "application/json"}

def wrap_markdown_details(summary: str, body: str) -> str:
    """Wrap body in GitHub-compatible HTML <details> collapsible block."""
    return f"<details><summary>{summary}</summary>\n\n{body}\n\n</details>"

def format_markdown_hr() -> str:
    """Return Markdown horizontal divider."""
    return "\n---\n"

def serialize_manifests_jsonl(manifests: list[RunManifest]) -> str:
    """Serialize multiple RunManifest objects into newline-delimited JSON."""
    import json
    return "\n".join(
        json.dumps({"run_id": m.run_id, "exit_code": m.exit_code, "duration_ms": m.duration_ms})
        for m in manifests
    )

def format_kv_line(key: str, value: object) -> str:
    """Format simple key=value line."""
    return f"{key}={value}"

def format_junit_testcase_xml(classname: str, name: str, duration_ms: float) -> str:
    """Format a single JUnit <testcase> XML element."""
    return f'<testcase classname="{classname}" name="{name}" time="{duration_ms / 1000.0:.3f}"/>'

def build_sarif_driver_block(name: str = "termbox-runner", version: str = "2.1.0") -> dict:
    """Build SARIF 2.1.0 tool.driver descriptor."""
    return {"name": name, "version": version, "informationUri": "https://github.com/termbox/termbox-runner"}

def format_junit_testsuite_open(name: str, tests: int, failures: int, time_s: float) -> str:
    """Format opening <testsuite> XML tag."""
    return f'<testsuite name="{name}" tests="{tests}" failures="{failures}" time="{time_s:.3f}">'

def format_junit_testsuite_close() -> str:
    """Format closing </testsuite> XML tag."""
    return "</testsuite>"

def format_markdown_heading(text: str, level: int = 2) -> str:
    """Format Markdown heading with clamped level [1, 6]."""
    lvl = max(1, min(6, level))
    return f"{'#' * lvl} {text}"

def format_markdown_blockquote(text: str) -> str:
    """Format multi-line Markdown blockquote."""
    return "\n".join(f"> {line}" for line in text.splitlines())

def format_markdown_code_inline(text: str) -> str:
    """Wrap text in inline Markdown backticks."""
    return f"`{text}`"

def get_runs_csv_header() -> str:
    """Return standard CSV header for exported run summaries."""
    return "run_id,exit_code,duration_ms"

def get_ndjson_content_type() -> str:
    """Return standard MIME type for NDJSON exports."""
    return "application/x-ndjson"

def get_sarif_content_type() -> str:
    """Return standard MIME type for SARIF JSON exports."""
    return "application/sarif+json"

def get_prometheus_content_type() -> str:
    """Return Prometheus text exposition Content-Type header."""
    return "text/plain; version=0.0.4; charset=utf-8"

def get_webhook_timestamp_header(ts_epoch: int) -> dict[str, str]:
    """Return X-Termbox-Timestamp HTTP header."""
    return {"X-Termbox-Timestamp": str(ts_epoch)}

def wrap_ansi_underline(text: str) -> str:
    """Wrap text in ANSI underline escape codes."""
    return f"\033[4m{text}\033[0m"
