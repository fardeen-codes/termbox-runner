"""Tests for execution resource usage telemetry."""

import pytest
from termbox_runner.models import RunManifest, TaskSubmission
from termbox_runner.runner import MockTaskExecutor


@pytest.mark.asyncio
async def test_resource_usage_telemetry():
    executor = MockTaskExecutor()
    task = TaskSubmission(main_cmd="python -c 'print(1)'")
    manifest = RunManifest(task=task)
    result = await executor.execute(manifest)

    assert result.peak_memory_bytes > 0
    assert result.average_cpu_percent > 0.0
    assert len(result.steps) == 1
    assert result.steps[0].resource_usage is not None
    assert result.steps[0].resource_usage.memory_peak_bytes > 0


def test_telemetry_helpers():
    from termbox_runner.telemetry import (
        calculate_memory_percent,
        estimate_disk_throughput,
        format_bytes,
        format_percent,
        get_system_load_average,
    )

    assert calculate_memory_percent(256 * 1024 * 1024, 512 * 1024 * 1024) == 50.0
    assert calculate_memory_percent(10, 0) == 0.0

    tp = estimate_disk_throughput(10 * 1024 * 1024, 1000.0)
    assert tp == 10.0

    assert format_bytes(500) == "500 B"
    assert "KB" in format_bytes(2048)
    assert "MB" in format_bytes(10 * 1024 * 1024)

    assert format_percent(42.56) == "42.6%"

    load = get_system_load_average()
    assert len(load) == 3

def test_telemetry_part1_utilities():
    from termbox_runner.telemetry import (
        generate_traceparent,
        parse_traceparent,
        inject_trace_context_env,
        record_rss_metric,
        record_disk_io_metric,
        record_network_drop_metric,
        calculate_percentile_buckets,
        format_prometheus_histogram_buckets,
        format_audit_log_entry,
        generate_correlation_id,
        mask_sensitive_env_vars,
    )
    tp = generate_traceparent()
    parsed = parse_traceparent(tp)
    assert "trace_id" in parsed
    assert "TRACEPARENT" in inject_trace_context_env(tp)
    assert record_rss_metric("r1", 1024)["value"] == 1024
    assert record_disk_io_metric("r1", 50, 100)["write_bytes"] == 100
    assert record_network_drop_metric("r1", 3)["drops"] == 3
    buckets = calculate_percentile_buckets([10, 20, 30, 40, 50, 60, 70, 80, 90, 100])
    assert buckets["p50"] >= 50
    lines = format_prometheus_histogram_buckets("test_hist", {0.1: 5, 0.5: 10})
    assert len(lines) == 2
    audit = format_audit_log_entry("login", "admin", "runner", "SUCCESS")
    assert "admin" in audit
    assert generate_correlation_id().startswith("corr_")
    masked = mask_sensitive_env_vars({"API_KEY": "secret123", "PORT": "8000"})
    assert masked["API_KEY"] == "********"
    assert masked["PORT"] == "8000"

def test_telemetry_batch1_helpers():
    from termbox_runner.telemetry import (
        format_prometheus_cpu_seconds,
        format_prometheus_memory_bytes,
        generate_w3c_baggage_header,
        parse_w3c_baggage_header,
        record_lifecycle_timing,
        assign_latency_bucket,
        build_run_audit_event,
        record_memory_swap_metric,
        record_process_count_metric,
    )
    cpu_lines = format_prometheus_cpu_seconds("r1", 0.12, 0.05)
    assert len(cpu_lines) == 2
    mem_line = format_prometheus_memory_bytes("r1", 1048576)
    assert "1048576" in mem_line
    baggage = generate_w3c_baggage_header({"user": "alice", "env": "prod"})
    parsed = parse_w3c_baggage_header(baggage)
    assert parsed["user"] == "alice"
    assert parsed["env"] == "prod"
    timing = record_lifecycle_timing("r1", 10.0, 50.0, 20.0)
    assert timing["total_ms"] == 80.0
    assert assign_latency_bucket(45.0) == 50.0
    audit = build_run_audit_event("r1", "STARTED", {"image": "python"})
    assert audit["run_id"] == "r1"
    assert record_memory_swap_metric("r1", 0)["swap_bytes"] == 0
    assert record_process_count_metric("r1", 4)["pids"] == 4

def test_telemetry_batch3_math():
    from termbox_runner.telemetry import (
        format_prometheus_oom_counter,
        format_prometheus_timeout_counter,
        generate_w3c_tracestate,
        parse_w3c_tracestate,
        calculate_duration_stddev,
        calculate_duration_mad,
    )
    assert "termbox_container_oom_events_total" in format_prometheus_oom_counter(5)
    assert "termbox_container_timeouts_total" in format_prometheus_timeout_counter(2)
    ts = generate_w3c_tracestate("congo", "t61rcWkgMzE")
    parsed = parse_w3c_tracestate(ts)
    assert parsed["congo"] == "t61rcWkgMzE"
    vals = [10.0, 12.0, 11.0, 10.0, 12.0]
    assert calculate_duration_stddev(vals) > 0.0
    assert calculate_duration_mad(vals) >= 0.0

def test_telemetry_part4_sla_and_p999():
    from termbox_runner.telemetry import check_duration_sla, is_valid_otel_span_kind, calculate_p999
    assert check_duration_sla(500.0, 1000.0) is True
    assert check_duration_sla(1500.0, 1000.0) is False
    assert is_valid_otel_span_kind("INTERNAL") is True
    assert is_valid_otel_span_kind("INVALID") is False
    assert calculate_p999([1.0, 2.0, 3.0]) == 3.0


def test_telemetry_tps_and_jitter():
    from termbox_runner.telemetry import (
        calculate_ema_latency,
        calculate_latency_jitter,
        estimate_throughput_tps,
        calculate_error_rate_percentage,
        calculate_memory_efficiency_ratio,
    )
    assert calculate_ema_latency(100.0, 150.0, 0.2) == 110.0
    assert calculate_latency_jitter([100.0, 110.0, 105.0]) == 7.5
    assert estimate_throughput_tps(10, 1000.0) == 10.0
    assert calculate_error_rate_percentage(5, 50) == 10.0
    assert calculate_memory_efficiency_ratio(128.0, 256.0) == 0.5


def test_telemetry_variance_and_iqr():
    from termbox_runner.telemetry import calculate_latency_variance, calculate_latency_iqr
    assert calculate_latency_variance([10.0, 10.0]) == 0.0
    assert calculate_latency_variance([10.0, 20.0]) == 50.0
    vals = [10.0, 20.0, 30.0, 40.0, 50.0]
    assert calculate_latency_iqr(vals) > 0.0

async def test_storage_success_and_fail_queries(tmp_path):
    from termbox_runner.storage import RunStorage, query_successful_runs, query_failed_runs
    db_file = str(tmp_path / "succ_test.db")
    storage = RunStorage(db_file)
    await storage.init_db()
    res1 = await query_successful_runs(storage, 10)
    assert isinstance(res1, list)
    res2 = await query_failed_runs(storage, 10)
    assert isinstance(res2, list)
    await storage.close()


async def test_skewness_and_exit_code_query(tmp_path):
    from termbox_runner.telemetry import calculate_duration_skewness
    from termbox_runner.storage import RunStorage, query_runs_by_exit_code
    vals = [10.0, 10.0, 10.0, 50.0]
    assert calculate_duration_skewness(vals) > 0.0
    db_file = str(tmp_path / "exit_test.db")
    storage = RunStorage(db_file)
    await storage.init_db()
    res = await query_runs_by_exit_code(storage, 0, 10)
    assert isinstance(res, list)
    await storage.close()


async def test_kurtosis_cv_p50_and_duration_queries(tmp_path):
    from termbox_runner.telemetry import calculate_duration_kurtosis, calculate_duration_cv, calculate_p50
    from termbox_runner.storage import RunStorage, query_slowest_run_ids, query_fastest_run_ids
    vals = [10.0, 20.0, 30.0, 40.0]
    assert calculate_p50(vals) == 25.0
    assert calculate_duration_cv(vals) > 0.0
    assert isinstance(calculate_duration_kurtosis(vals), float)
    db_file = str(tmp_path / "dur_order.db")
    storage = RunStorage(db_file)
    await storage.init_db()
    assert isinstance(await query_slowest_run_ids(storage, 5), list)
    assert isinstance(await query_fastest_run_ids(storage, 5), list)
    await storage.close()


async def test_p90_plain_export_and_total_runs(tmp_path):
    from termbox_runner.telemetry import calculate_p90
    from termbox_runner.export import format_plain_text_report
    from termbox_runner.models import RunManifest, TaskSubmission, ResourceLimits
    from termbox_runner.storage import RunStorage, count_total_runs
    assert calculate_p90([10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0]) == 100.0
    m = RunManifest(
        run_id="run-plain-1",
        task=TaskSubmission(image="alpine", main_cmd="echo ok", limits=ResourceLimits(mem_limit="64m")),
        exit_code=0,
        duration_ms=42.5,
    )
    txt = format_plain_text_report(m)
    assert "Status: PASSED" in txt
    storage = RunStorage(str(tmp_path / "count_total.db"))
    await storage.init_db()
    assert await count_total_runs(storage) == 0
    await storage.close()


async def test_percentiles_harmonic_and_image_queries(tmp_path):
    from termbox_runner.telemetry import calculate_p95, calculate_p99, calculate_harmonic_mean
    from termbox_runner.storage import RunStorage, query_runs_by_image, run_exists
    vals = [float(i) for i in range(1, 101)]
    assert calculate_p95(vals) == 96.0
    assert calculate_p99(vals) == 100.0
    assert calculate_harmonic_mean([2.0, 6.0]) == 3.0
    storage = RunStorage(str(tmp_path / "img_exists.db"))
    await storage.init_db()
    assert await query_runs_by_image(storage, "alpine:3.19") == []
    assert await run_exists(storage, "missing-run") is False
    await storage.close()


async def test_geomean_trimmed_sla_and_storage_aggs(tmp_path):
    from termbox_runner.telemetry import (
        calculate_geometric_mean,
        calculate_trimmed_mean,
        calculate_duration_range,
        calculate_sla_compliance_pct,
    )
    from termbox_runner.storage import (
        RunStorage,
        query_latest_run_ids,
        count_runs_by_image,
        get_max_duration_ms,
    )
    assert abs(calculate_geometric_mean([2.0, 8.0]) - 4.0) < 1e-6
    assert calculate_trimmed_mean([1.0, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0, 100.0], 0.1) == 10.0
    assert calculate_duration_range([5.0, 25.0]) == 20.0
    assert calculate_sla_compliance_pct([500.0, 1500.0], 1000.0) == 50.0
    storage = RunStorage(str(tmp_path / "aggs_54.db"))
    await storage.init_db()
    assert await query_latest_run_ids(storage, 5) == []
    assert await count_runs_by_image(storage) == {}
    assert await get_max_duration_ms(storage) == 0.0
    await storage.close()


def test_batch_154_telemetry_quartiles_apdex_and_w3c():
    from termbox_runner.telemetry import (
        calculate_p25,
        calculate_p75,
        calculate_min_latency,
        calculate_max_latency,
        calculate_mean_latency,
        count_sla_breaches,
        calculate_apdex_score,
        calculate_success_rate_percentage,
        format_duration_human,
        calculate_cpu_utilization_pct,
        is_latency_outlier_iqr,
        bucket_durations_histogram,
        is_valid_w3c_trace_id,
        is_valid_w3c_span_id,
        format_w3c_traceparent,
    )
    vals = [100.0, 200.0, 300.0, 400.0, 500.0]
    assert calculate_p25(vals) == 200.0
    assert calculate_p75(vals) == 400.0
    assert calculate_min_latency(vals) == 100.0
    assert calculate_max_latency(vals) == 500.0
    assert calculate_mean_latency(vals) == 300.0
    assert count_sla_breaches(vals, 350.0) == 2
    assert calculate_apdex_score([100.0, 1000.0], 500.0) == 0.75
    assert calculate_success_rate_percentage(9, 10) == 90.0
    assert format_duration_human(450.0) == "450.0ms"
    assert format_duration_human(1500.0) == "1.50s"
    assert calculate_cpu_utilization_pct(500.0, 1000.0, 1.0) == 50.0
    assert is_latency_outlier_iqr(10000.0, [10.0, 11.0, 12.0, 13.0]) is True
    hist = bucket_durations_histogram([50.0, 250.0, 8000.0])
    assert hist["<=100.0"] == 1 and hist["<=500.0"] == 1 and hist["+Inf"] == 1
    tid = "a" * 32
    sid = "b" * 16
    assert is_valid_w3c_trace_id(tid) is True
    assert is_valid_w3c_span_id(sid) is True
    assert format_w3c_traceparent(tid, sid, True) == f"00-{tid}-{sid}-01"


async def test_batch_33_telemetry_export_and_storage(tmp_path):
    from termbox_runner.telemetry import calculate_p10, calculate_iqm_latency, calculate_failure_ratio
    from termbox_runner.export import format_render_deploy_payload, format_linear_issue_markdown, format_jira_wiki_summary, wrap_ansi_bold
    from termbox_runner.models import RunManifest, TaskSubmission, ResourceLimits
    from termbox_runner.storage import RunStorage, query_children_of_run, count_distinct_images
    assert calculate_p10([10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0]) == 20.0
    assert calculate_iqm_latency([1.0, 10.0, 10.0, 100.0]) == 10.0
    assert calculate_failure_ratio(1, 4) == 0.25
    m = RunManifest(
        run_id="run-33-test",
        task=TaskSubmission(image="alpine", main_cmd="echo ok", limits=ResourceLimits(mem_limit="64m")),
        exit_code=1,
        duration_ms=55.0,
    )
    assert format_render_deploy_payload(m)["status"] == "failed"
    assert "Termbox Failure" in format_linear_issue_markdown(m)
    assert "h3. Termbox Run" in format_jira_wiki_summary(m)
    assert wrap_ansi_bold("hi") == "\033[1mhi\033[0m"
    storage = RunStorage(str(tmp_path / "children_33.db"))
    await storage.init_db()
    assert await query_children_of_run(storage, "root-1") == []
    assert await count_distinct_images(storage) == 0
    await storage.close()


def test_batch_253_percentiles_and_means():
    from termbox_runner.telemetry import (
        calculate_p05,
        calculate_p20,
        calculate_p40,
        calculate_p60,
        calculate_p80,
        calculate_p995,
        calculate_midrange_latency,
        calculate_total_duration_ms,
        calculate_rms_latency,
        calculate_contraharmonic_mean,
        calculate_z_score,
        is_z_score_outlier,
    )
    vals = [float(i * 10) for i in range(1, 11)]
    assert calculate_p05(vals) == 10.0
    assert calculate_p20(vals) == 30.0
    assert calculate_p40(vals) == 50.0
    assert calculate_p60(vals) == 70.0
    assert calculate_p80(vals) == 90.0
    assert calculate_p995(vals) == 100.0
    assert calculate_midrange_latency(vals) == 55.0
    assert calculate_total_duration_ms(vals) == 550.0
    assert calculate_rms_latency([3.0, 4.0]) == (12.5 ** 0.5)
    assert calculate_contraharmonic_mean([2.0, 4.0]) == 20.0 / 6.0
    assert calculate_z_score(55.0, vals) == 0.0
    assert is_z_score_outlier(1000.0, vals, 2.0) is True


def test_batch_253_rolling_slo_and_otel():
    from termbox_runner.telemetry import (
        calculate_decay_weight,
        calculate_rolling_average,
        calculate_cumulative_durations,
        calculate_bytes_per_second,
        format_bytes_mb,
        calculate_memory_headroom_pct,
        calculate_latency_delta_pct,
        is_latency_regression,
        build_otel_resource_attrs,
        map_exit_code_to_otel_status,
        format_prometheus_summary_totals,
        calculate_error_budget_remaining_pct,
        calculate_slo_burn_rate,
    )
    assert calculate_decay_weight(0.0, 3600.0) == 1.0
    assert calculate_rolling_average([10.0, 20.0, 30.0], 2) == [10.0, 15.0, 25.0]
    assert calculate_cumulative_durations([1.0, 2.0, 3.0]) == [1.0, 3.0, 6.0]
    assert calculate_bytes_per_second(1024, 1000.0) == 1024.0
    assert format_bytes_mb(1048576) == "1.00MB"
    assert calculate_memory_headroom_pct(256, 1024) == 75.0
    assert calculate_latency_delta_pct(100.0, 125.0) == 25.0
    assert is_latency_regression(100.0, 125.0, 20.0) is True
    assert build_otel_resource_attrs()["service.name"] == "termbox-runner"
    assert map_exit_code_to_otel_status(0) == "OK"
    assert map_exit_code_to_otel_status(1) == "ERROR"
    assert "dur_count 2" in format_prometheus_summary_totals("dur", [1.0, 2.0])
    assert calculate_error_budget_remaining_pct(0.5, 1.0) == 50.0
    assert calculate_slo_burn_rate(2.0, 1.0) == 2.0


async def test_batch_54_v19_telemetry_and_storage(tmp_path):
    from termbox_runner.telemetry import calculate_p01, calculate_p15, calculate_p85, calculate_p98
    from termbox_runner.storage import RunStorage, query_runs_with_stderr, count_runs_with_stderr, get_run_status
    vals = [float(i) for i in range(1, 101)]
    assert calculate_p01(vals) == 2.0
    assert calculate_p15(vals) == 16.0
    assert calculate_p85(vals) == 86.0
    assert calculate_p98(vals) == 99.0
    storage = RunStorage(str(tmp_path / "v19_stderr.db"))
    await storage.init_db()
    assert await query_runs_with_stderr(storage) == []
    assert await count_runs_with_stderr(storage) == 0
    assert await get_run_status(storage, "missing") is None
    await storage.close()


def test_batch_78_v20_telemetry():
    from termbox_runner.telemetry import (
        calculate_p30,
        calculate_p70,
        calculate_winsorized_mean,
        calculate_percentile_rank,
        estimate_throughput_tpm,
        calculate_tail_latency_ratio,
    )
    vals = [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0]
    assert calculate_p30(vals) == 40.0
    assert calculate_p70(vals) == 80.0
    assert calculate_winsorized_mean([1.0, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0, 100.0], 0.1) == 10.0
    assert calculate_percentile_rank(50.0, vals) == 50.0
    assert estimate_throughput_tpm(10, 60000.0) == 10.0
    assert calculate_tail_latency_ratio(vals) > 1.0


def test_batch_89_v21_telemetry():
    from termbox_runner.telemetry import (
        calculate_p02,
        calculate_p08,
        calculate_p35,
        calculate_p65,
        calculate_p92,
        calculate_p97,
        calculate_quartile_dispersion,
    )
    vals = [float(i) for i in range(1, 101)]
    assert calculate_p02(vals) == 3.0
    assert calculate_p08(vals) == 9.0
    assert calculate_p35(vals) == 36.0
    assert calculate_p65(vals) == 66.0
    assert calculate_p92(vals) == 93.0
    assert calculate_p97(vals) == 98.0
    assert calculate_quartile_dispersion(vals) > 0.0
