"""Tests for SARIF and JSONL export generators."""

import pytest
from httpx import AsyncClient
from termbox_runner.export import runs_to_jsonl, to_sarif
from termbox_runner.models import FailureMode, RunManifest, RunStatus, TaskSubmission


def test_to_sarif_unit():
    task = TaskSubmission(main_cmd="python broken.py")
    manifest = RunManifest(
        task=task,
        status=RunStatus.FAILED,
        failure_mode=FailureMode.ASSERTION_FAILED,
        failure_reason="AssertionError: values differ",
        exit_code=1,
    )
    sarif = to_sarif(manifest)
    assert sarif["version"] == "2.1.0"
    assert len(sarif["runs"]) == 1
    results = sarif["runs"][0]["results"]
    assert len(results) == 1
    assert results[0]["ruleId"] == "ASSERTION_FAILED"


@pytest.mark.asyncio
async def test_export_api_endpoints(async_client: AsyncClient):
    # Create run
    res = await async_client.post("/runs", json={"main_cmd": "echo test_export"})
    run_id = res.json()["run_id"]

    # Export SARIF
    sarif_res = await async_client.get(f"/runs/{run_id}/export?format=sarif")
    assert sarif_res.status_code == 200
    assert sarif_res.json()["version"] == "2.1.0"

    # Export JSON
    json_res = await async_client.get(f"/runs/{run_id}/export?format=json")
    assert json_res.status_code == 200
    assert json_res.json()["run_id"] == run_id

    # Export JSONL
    jsonl_res = await async_client.get("/runs/export.jsonl")
    assert jsonl_res.status_code == 200
    assert "test_export" in jsonl_res.text


def test_junit_and_csv_exports():
    from termbox_runner.export import build_junit_xml, export_run_to_markdown, export_github_step_summary
    from termbox_runner.models import TaskSubmission, RunManifest, FailureMode
    
    task = TaskSubmission(main_cmd="pytest")
    manifest = RunManifest(task=task, exit_code=0, failure_mode=FailureMode.PASSED, duration_ms=450.0)
    
    xml = build_junit_xml(manifest)
    assert 'failures="0"' in xml
    assert 'name="termbox"' in xml

    md = export_run_to_markdown(manifest)
    assert "# Run Execution Report" in md

    gh = export_github_step_summary(manifest)
    assert "✅" in gh


def test_tap_and_sonarqube_exports():
    from termbox_runner.export import export_tap_v13, export_sonarqube_generic_xml, format_github_action_annotation
    from termbox_runner.models import TaskSubmission, RunManifest, FailureMode

    task = TaskSubmission(main_cmd="test.sh")
    manifest = RunManifest(task=task, exit_code=0, failure_mode=FailureMode.PASSED, duration_ms=100.0)

    tap = export_tap_v13(manifest)
    assert "TAP version 13" in tap
    assert "ok 1" in tap

    sq = export_sonarqube_generic_xml(manifest)
    assert "<testExecutions" in sq

    gh = format_github_action_annotation(manifest)
    assert "::notice" in gh

def test_export_additional_ci_formats():
    from termbox_runner.models import RunManifest, TaskSubmission, RunStatus, FailureMode
    from termbox_runner.export import (
        generate_github_step_summary,
        generate_gitlab_junit_xml,
        generate_teamcity_messages,
        generate_cobertura_xml,
        generate_sarif_report,
        generate_lcov_coverage,
        format_run_csv_row,
        serialize_jsonl_events,
    )
    manifest = RunManifest(task=TaskSubmission(main_cmd="echo 1"), status=RunStatus.COMPLETED, failure_mode=FailureMode.PASSED, duration_ms=12.5)
    gh = generate_github_step_summary(manifest)
    assert "Termbox Execution Summary" in gh
    assert "echo 1" in gh
    gitlab = generate_gitlab_junit_xml(manifest)
    assert "<testsuite" in gitlab
    tc = generate_teamcity_messages(manifest)
    assert len(tc) >= 2
    cob = generate_cobertura_xml(85.0)
    assert 'line-rate="0.85"' in cob
    sarif = generate_sarif_report(manifest)
    assert sarif["version"] == "2.1.0"
    lcov = generate_lcov_coverage()
    assert "end_of_record" in lcov
    csv_row = format_run_csv_row(manifest)
    assert "echo 1" in csv_row
    jsonl = serialize_jsonl_events([{"a": 1}, {"b": 2}])
    assert "\n" in jsonl

def test_export_bazel_and_ctrf():
    from termbox_runner.models import RunManifest, TaskSubmission, RunStatus, FailureMode
    from termbox_runner.export import generate_bazel_test_xml, generate_ctrf_report

    m = RunManifest(task=TaskSubmission(main_cmd="echo ok"), status=RunStatus.COMPLETED, failure_mode=FailureMode.PASSED, duration_ms=25.0)
    bazel_xml = generate_bazel_test_xml(m)
    assert '<testsuite name="bazel.test"' in bazel_xml

    ctrf = generate_ctrf_report(m)
    assert ctrf["reportFormat"] == "CTRF"
    assert ctrf["results"]["summary"]["passed"] == 1

def test_export_allure_and_page_faults():
    from termbox_runner.models import RunManifest, TaskSubmission, RunStatus, FailureMode
    from termbox_runner.export import generate_allure_result_json
    from termbox_runner.telemetry import record_page_faults_metric

    m = RunManifest(task=TaskSubmission(main_cmd="echo test"), status=RunStatus.COMPLETED, failure_mode=FailureMode.PASSED, duration_ms=10.0)
    allure = generate_allure_result_json(m)
    assert allure["status"] == "passed"
    assert allure["labels"][0]["name"] == "suite"

    pf = record_page_faults_metric("r1", 0, 150)
    assert pf["minor_faults"] == 150

def test_export_batch1_ci_formats():
    from termbox_runner.models import RunManifest, TaskSubmission, RunStatus, FailureMode
    from termbox_runner.export import (
        generate_circleci_test_xml,
        generate_azure_devops_test_json,
        generate_bitbucket_report_xml,
        generate_sonarqube_generic_xml,
        generate_testrail_result_json,
        generate_status_badge_svg,
        format_multi_run_markdown_matrix,
        encode_ndjson_event,
    )
    m = RunManifest(task=TaskSubmission(main_cmd="echo test"), status=RunStatus.COMPLETED, failure_mode=FailureMode.PASSED, duration_ms=15.0)
    assert '<testsuite name="circleci.task"' in generate_circleci_test_xml(m)
    assert generate_azure_devops_test_json(m)["outcome"] == "Passed"
    assert "SUCCESS" in generate_bitbucket_report_xml(m)
    assert "<testExecutions" in generate_sonarqube_generic_xml(m)
    assert generate_testrail_result_json(m)["status_id"] == 1
    assert "<svg" in generate_status_badge_svg("PASSED")
    assert "echo test" in format_multi_run_markdown_matrix([m])
    assert "data" in encode_ndjson_event("STARTED", {"id": 1})

def test_export_batch3_ci_annotations():
    from termbox_runner.models import RunManifest, TaskSubmission, RunStatus, FailureMode
    from termbox_runner.export import (
        generate_jenkins_test_xml,
        format_travis_log_section,
        format_github_action_error,
        format_github_action_warning,
    )
    m = RunManifest(task=TaskSubmission(main_cmd="echo test"), status=RunStatus.COMPLETED, failure_mode=FailureMode.PASSED, duration_ms=20.0)
    assert '<testsuite name="jenkins.runner"' in generate_jenkins_test_xml(m)
    assert "travis_fold:start:build" in format_travis_log_section("build", "Compiling...")
    assert "::error" in format_github_action_error("OOM", "Memory limit exceeded")
    assert "::warning" in format_github_action_warning("Slow", "Execution took > 10s")


def test_chatops_and_metric_exporters():
    from termbox_runner.models import RunManifest, TaskSubmission, ResourceLimits, FailureMode
    from termbox_runner.export import (
        generate_codecov_report,
        generate_github_check_run_payload,
        generate_slack_block_notification,
        generate_discord_embed_notification,
        generate_pagerduty_event,
        generate_datadog_metric_series,
        format_prometheus_push_metrics,
        calculate_total_junit_duration,
        is_valid_cobertura_xml,
        format_json_run_summary,
        format_markdown_table_row,
        format_csv_run_row,
        calculate_webhook_backoff,
        get_webhook_signature_header,
    )
    manifest = RunManifest(
        run_id="run-chatops-test-12345",
        task=TaskSubmission(image="alpine", main_cmd="echo ok", limits=ResourceLimits(mem_limit="64m")),
        exit_code=0,
        failure_mode=FailureMode.PASSED,
        duration_ms=250.0,
    )
    cc = generate_codecov_report(manifest)
    assert cc["status"] == "passed"
    gh = generate_github_check_run_payload(manifest)
    assert gh["conclusion"] == "success"
    slack = generate_slack_block_notification(manifest)
    assert len(slack["blocks"]) == 2
    discord = generate_discord_embed_notification(manifest)
    assert len(discord["embeds"]) == 1
    pd = generate_pagerduty_event(manifest, "routing-123")
    assert pd["event_action"] == "resolve"
    dd = generate_datadog_metric_series(manifest)
    assert dd["series"][0]["points"][0]["value"] == 250.0
    prom = format_prometheus_push_metrics(manifest)
    assert 'termbox_task_duration_seconds' in prom
    assert calculate_total_junit_duration([1000.0, 2000.0]) == 3.0
    assert is_valid_cobertura_xml('<coverage version="1"></coverage>') is True
    assert '"run-chatops-test-12345"' in format_json_run_summary(manifest)
    assert '| `run-chat` |' in format_markdown_table_row(manifest)
    assert 'run-chatops-test-12345,0,250.00' == format_csv_run_row(manifest)
    assert calculate_webhook_backoff(1) == 1.0
    assert calculate_webhook_backoff(3) == 4.0
    assert get_webhook_signature_header() == "X-Termbox-Signature-256"


def test_buildkite_gitlab_and_log_helpers():
    from termbox_runner.models import RunManifest, TaskSubmission, ResourceLimits, FailureMode
    from termbox_runner.export import (
        format_buildkite_annotation,
        generate_gitlab_code_quality_json,
        strip_ansi_escape_codes,
        truncate_log_preview,
    )
    manifest = RunManifest(
        run_id="run-export-35",
        task=TaskSubmission(image="alpine", main_cmd="echo fail", limits=ResourceLimits(mem_limit="64m")),
        exit_code=1,
        failure_mode=FailureMode.RUNTIME_ERROR,
        duration_ms=120.0,
    )
    ann = format_buildkite_annotation(manifest)
    assert "FAILED" in ann
    cq = generate_gitlab_code_quality_json(manifest)
    assert len(cq) == 1 and cq[0]["fingerprint"] == "run-export-35"
    assert strip_ansi_escape_codes("\x1b[31mError\x1b[0m") == "Error"
    assert truncate_log_preview("abcdefghij", max_chars=5) == "abcde... [truncated]"


def test_woodpecker_drone_xml_and_markdown():
    from termbox_runner.models import RunManifest, TaskSubmission, ResourceLimits
    from termbox_runner.export import (
        format_woodpecker_summary,
        format_drone_badge_url,
        escape_xml_text,
        wrap_markdown_code_block,
    )
    m = RunManifest(
        run_id="run-wp-1",
        task=TaskSubmission(image="alpine", main_cmd="echo ok", limits=ResourceLimits(mem_limit="64m")),
        exit_code=0,
        duration_ms=15.0,
    )
    assert "status=PASS" in format_woodpecker_summary(m)
    assert "org/repo" in format_drone_badge_url("org/repo", "main")
    assert escape_xml_text('<tag attr="1">') == "&lt;tag attr=&quot;1&quot;&gt;"
    assert wrap_markdown_code_block("print(1)", "python") == "```python\nprint(1)\n```"


def test_badges_yaml_html_jsonl_and_iso():
    from termbox_runner.models import RunManifest, TaskSubmission, ResourceLimits
    from termbox_runner.export import (
        format_circleci_badge_url,
        format_github_badge_url,
        format_yaml_frontmatter,
        wrap_html_pre_block,
        serialize_single_jsonl,
        format_iso_duration,
    )
    m = RunManifest(
        run_id="run-54-exp",
        task=TaskSubmission(image="alpine", main_cmd="echo ok", limits=ResourceLimits(mem_limit="64m")),
        exit_code=0,
        duration_ms=1250.0,
    )
    assert "circleci.com/gh/org/repo.svg" in format_circleci_badge_url("gh", "org", "repo")
    assert "github.com/org/repo/actions/workflows/ci.yml/badge.svg" in format_github_badge_url("org", "repo")
    assert "run_id: run-54-exp" in format_yaml_frontmatter(m)
    assert wrap_html_pre_block("<ok>") == "<pre>&lt;ok&gt;</pre>"
    assert '"run-54-exp"' in serialize_single_jsonl(m)
    assert format_iso_duration(1250.0) == "PT1.250S"


def test_batch_154_badges_chatops_and_ci_formatters():
    from termbox_runner.models import RunManifest, TaskSubmission, ResourceLimits
    from termbox_runner.export import (
        format_gitlab_badge_url,
        format_bitbucket_badge_url,
        format_shields_io_badge,
        format_markdown_link,
        format_markdown_callout,
        format_tsv_run_row,
        format_logfmt_line,
        generate_mattermost_attachment,
        generate_msteams_card_payload,
        generate_opsgenie_alert,
        format_github_notice_command,
        format_github_group_block,
        format_azure_logging_issue,
        format_gitlab_section_block,
        sanitize_csv_cell,
    )
    m = RunManifest(
        run_id="run-154-exp",
        task=TaskSubmission(image="alpine", main_cmd="echo ok", limits=ResourceLimits(mem_limit="64m")),
        exit_code=0,
        duration_ms=88.5,
    )
    assert "gitlab.com/ns/proj/badges/main/pipeline.svg" in format_gitlab_badge_url("ns", "proj")
    assert "bitbucket/pipelines/ws/repo/main" in format_bitbucket_badge_url("ws", "repo")
    assert "img.shields.io/badge/build-passing-brightgreen" in format_shields_io_badge("build", "passing")
    assert format_markdown_link("Docs", "https://example.com") == "[Docs](https://example.com)"
    assert "[!NOTE]" in format_markdown_callout("note", "Details")
    assert format_tsv_run_row(m) == "run-154-exp\t0\t88.50"
    assert "run_id=run-154-exp" in format_logfmt_line(m)
    assert generate_mattermost_attachment(m)["attachments"][0]["color"] == "#2eb886"
    assert generate_msteams_card_payload(m)["@type"] == "MessageCard"
    assert generate_opsgenie_alert(m)["priority"] == "P5"
    assert "::notice file=main.py,line=1::Done" == format_github_notice_command("Done")
    assert "::group::Logs" in format_github_group_block("Logs", "ok")
    assert "##vso[task.logissue type=error]boom" == format_azure_logging_issue("boom")
    assert "section_start:0:sec1" in format_gitlab_section_block("sec1", "Title", "Body")
    assert sanitize_csv_cell("=CMD()") == "'=CMD()"
    assert sanitize_csv_cell("safe") == "safe"


def test_batch_253_pr_comments_and_metric_protocols():
    from termbox_runner.models import RunManifest, TaskSubmission, ResourceLimits
    from termbox_runner.export import (
        format_github_pr_comment,
        format_gitlab_mr_note,
        format_bitbucket_pr_comment,
        format_prometheus_gauge_line,
        append_openmetrics_eof,
        format_influxdb_line_protocol,
        format_graphite_metric,
        format_statsd_timing,
        format_statsd_counter,
        generate_cloudwatch_emf_payload,
        generate_sentry_breadcrumb,
        generate_splunk_hec_event,
        format_es_bulk_index_action,
        generate_loki_push_payload,
        generate_newrelic_event,
        generate_honeycomb_event,
        format_victoriametrics_json_line,
        format_syslog_rfc5424,
        format_cef_log_line,
    )
    m = RunManifest(
        run_id="run-253-exp",
        task=TaskSubmission(image="alpine", main_cmd="echo ok", limits=ResourceLimits(mem_limit="64m")),
        exit_code=0,
        duration_ms=45.0,
    )
    assert "PASSED" in format_github_pr_comment(m)
    assert "passed" in format_gitlab_mr_note(m)
    assert "run-253-exp" in format_bitbucket_pr_comment(m)
    assert 'm{a="1"} 2.5' == format_prometheus_gauge_line("m", 2.5, {"a": "1"})
    assert append_openmetrics_eof("metric 1").endswith("# EOF\n")
    assert "termbox_runs,run_id=run-253-exp" in format_influxdb_line_protocol(m)
    assert format_graphite_metric("a.b", 1.0, 100) == "a.b 1.0 100"
    assert format_statsd_timing("run.ms", 45.0) == "run.ms:45.00|ms"
    assert format_statsd_counter("run.ok", 1) == "run.ok:1|c"
    assert generate_cloudwatch_emf_payload(m)["RunId"] == "run-253-exp"
    assert generate_sentry_breadcrumb(m)["level"] == "info"
    assert generate_splunk_hec_event(m)["event"]["run_id"] == "run-253-exp"
    assert '"_index":"termbox"' in format_es_bulk_index_action("termbox", "1")
    assert generate_loki_push_payload(m)["streams"][0]["stream"]["run_id"] == "run-253-exp"
    assert generate_newrelic_event(m)["eventType"] == "TermboxRun"
    assert generate_honeycomb_event(m)["name"] == "termbox.run"
    assert '"__name__": "dur"' in format_victoriametrics_json_line("dur", 1.0, "r1")
    assert "<14>1" in format_syslog_rfc5424(m)
    assert "CEF:0|Termbox|Runner|1.0|0|" in format_cef_log_line(m)


def test_batch_253_markup_ci_and_ansi_formatters():
    from termbox_runner.models import RunManifest, TaskSubmission, ResourceLimits
    from termbox_runner.export import (
        format_markdown_badge,
        format_html_table_row,
        format_rst_summary_line,
        format_asciidoc_bullet,
        format_org_table_row,
        format_toml_run_metadata,
        format_ini_run_metadata,
        format_dotenv_run_vars,
        format_github_output_vars,
        format_gitlab_dotenv_artifact,
        format_buildbot_log_header,
        generate_concourse_metadata,
        generate_tekton_result_json,
        generate_argo_output_params,
        format_harness_output_var,
        format_semaphore_artifact_push,
        format_travis_ansi_green,
        format_ansi_red,
        format_ansi_yellow,
        format_ansi_cyan,
    )
    m = RunManifest(
        run_id="run-253-ci",
        task=TaskSubmission(image="alpine", main_cmd="echo ok", limits=ResourceLimits(mem_limit="64m")),
        exit_code=0,
        duration_ms=12.5,
    )
    assert format_markdown_badge("CI", "https://x/b.svg", "https://x") == "[![CI](https://x/b.svg)](https://x)"
    assert "<tr><td>run-253-ci</td>" in format_html_table_row(m)
    assert "``run-253-ci``" in format_rst_summary_line(m)
    assert "`run-253-ci`" in format_asciidoc_bullet(m)
    assert "| run-253-ci |" in format_org_table_row(m)
    assert 'id = "run-253-ci"' in format_toml_run_metadata(m)
    assert "[run-253-ci]" in format_ini_run_metadata(m)
    assert "TERMBOX_RUN_ID=run-253-ci" in format_dotenv_run_vars(m)
    assert "run_id=run-253-ci" in format_github_output_vars(m)
    assert "RUN_ID=run-253-ci" in format_gitlab_dotenv_artifact(m)
    assert "[Buildbot] test (run-253-ci)" in format_buildbot_log_header("test", "run-253-ci")
    assert generate_concourse_metadata(m)[0]["value"] == "run-253-ci"
    assert generate_tekton_result_json(m)["exit_code"] == "0"
    assert generate_argo_output_params(m)[0]["value"] == "run-253-ci"
    assert format_harness_output_var("K", "V") == "K=V"
    assert format_semaphore_artifact_push("out.xml") == "artifact push job out.xml"
    assert "\033[32m" in format_travis_ansi_green("ok")
    assert "\033[31m" in format_ansi_red("err")
    assert "\033[33m" in format_ansi_yellow("warn")
    assert "\033[36m" in format_ansi_cyan("info")


def test_batch_54_v19_exporters():
    from termbox_runner.models import RunManifest, TaskSubmission, ResourceLimits
    from termbox_runner.export import (
        generate_raygun_payload,
        generate_bugsnag_payload,
        generate_rollbar_payload,
        format_prometheus_counter_line,
        format_markdown_checklist_item,
        format_pretty_json_summary,
    )
    m = RunManifest(
        run_id="run-v19-exp",
        task=TaskSubmission(image="alpine", main_cmd="echo ok", limits=ResourceLimits(mem_limit="64m")),
        exit_code=0,
        duration_ms=25.0,
    )
    assert "run-v19-exp" in generate_raygun_payload(m)["details"]["error"]["message"]
    assert generate_bugsnag_payload(m)["events"][0]["metaData"]["run"]["run_id"] == "run-v19-exp"
    assert generate_rollbar_payload(m)["data"]["level"] == "info"
    assert format_prometheus_counter_line("runs", 5, {"env": "prod"}) == 'runs_total{env="prod"} 5'
    assert format_markdown_checklist_item(m) == "- [x] `run-v19-exp` (25.0ms)"
    assert '"run_id": "run-v19-exp"' in format_pretty_json_summary(m)


def test_batch_78_v20_exporters():
    from termbox_runner.models import RunManifest, TaskSubmission, ResourceLimits
    from termbox_runner.export import (
        generate_cyclonedx_metadata,
        generate_spdx_header,
        generate_otlp_span_dict,
        generate_cloudevent_envelope,
        get_webhook_event_header,
        wrap_markdown_details,
        format_markdown_hr,
        serialize_manifests_jsonl,
        format_kv_line,
        format_junit_testcase_xml,
    )
    m = RunManifest(
        run_id="run-v20-exp",
        task=TaskSubmission(image="alpine", main_cmd="echo ok", limits=ResourceLimits(mem_limit="64m")),
        exit_code=0,
        duration_ms=100.0,
    )
    assert generate_cyclonedx_metadata(m)["bomFormat"] == "CycloneDX"
    assert generate_spdx_header(m)["spdxVersion"] == "SPDX-2.3"
    assert generate_otlp_span_dict(m)["name"] == "termbox.run"
    assert generate_cloudevent_envelope(m)["specversion"] == "1.0"
    assert get_webhook_event_header()["X-Termbox-Event"] == "run.completed"
    assert "<details><summary>Out</summary>" in wrap_markdown_details("Out", "ok")
    assert "---" in format_markdown_hr()
    assert '"run-v20-exp"' in serialize_manifests_jsonl([m])
    assert format_kv_line("a", 1) == "a=1"
    assert 'time="0.100"' in format_junit_testcase_xml("c", "n", 100.0)


def test_batch_89_v21_exporters():
    from termbox_runner.export import (
        build_sarif_driver_block,
        format_junit_testsuite_open,
        format_junit_testsuite_close,
        format_markdown_heading,
        format_markdown_blockquote,
        format_markdown_code_inline,
        get_runs_csv_header,
        get_ndjson_content_type,
        get_sarif_content_type,
        get_prometheus_content_type,
        get_webhook_timestamp_header,
        wrap_ansi_underline,
    )
    assert build_sarif_driver_block()["version"] == "2.1.0"
    assert '<testsuite name="s" tests="1" failures="0" time="0.500">' == format_junit_testsuite_open("s", 1, 0, 0.5)
    assert format_junit_testsuite_close() == "</testsuite>"
    assert format_markdown_heading("Title", 3) == "### Title"
    assert format_markdown_blockquote("a\nb") == "> a\n> b"
    assert format_markdown_code_inline("x") == "`x`"
    assert get_runs_csv_header() == "run_id,exit_code,duration_ms"
    assert get_ndjson_content_type() == "application/x-ndjson"
    assert get_sarif_content_type() == "application/sarif+json"
    assert "text/plain" in get_prometheus_content_type()
    assert get_webhook_timestamp_header(123) == {"X-Termbox-Timestamp": "123"}
    assert "\033[4mhi\033[0m" == wrap_ansi_underline("hi")
