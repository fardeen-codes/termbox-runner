"""System resource telemetry, performance profiling, and metric calculation helpers."""

import os
from typing import Tuple


def get_system_load_average() -> Tuple[float, float, float]:
    """Return 1-minute, 5-minute, and 15-minute system load averages."""
    try:
        return os.getloadavg()
    except (AttributeError, OSError):
        return (0.0, 0.0, 0.0)

def calculate_memory_percent(peak_bytes: int, limit_bytes: int) -> float:
    """Calculate percentage of allocated memory limit consumed."""
    if limit_bytes <= 0:
        return 0.0
    return round((peak_bytes / limit_bytes) * 100.0, 2)

def estimate_disk_throughput(io_bytes: int, duration_ms: float) -> float:
    """Estimate IO throughput in megabytes per second (MB/s)."""
    if duration_ms <= 0:
        return 0.0
    duration_s = duration_ms / 1000.0
    return round((io_bytes / (1024 * 1024)) / duration_s, 2)

def calculate_start_jitter(created_at, started_at) -> float:
    """Calculate scheduling delay in milliseconds between submission and start."""
    if not created_at or not started_at:
        return 0.0
    delta = (started_at - created_at).total_seconds()
    return max(0.0, round(delta * 1000.0, 2))

def format_bytes(num_bytes: int) -> str:
    """Format byte count into human-readable string (KB, MB, GB)."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    elif num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    elif num_bytes < 1024 * 1024 * 1024:
        return f"{num_bytes / (1024 * 1024):.1f} MB"
    return f"{num_bytes / (1024 * 1024 * 1024):.2f} GB"

def format_percent(val: float) -> str:
    """Format floating percentage with standard unit."""
    return f"{val:.1f}%"

def generate_traceparent(trace_id: str = None, span_id: str = None) -> str:
    """Generate W3C traceparent header string (version-trace_id-parent_id-flags)."""
    import uuid
    tid = trace_id or uuid.uuid4().hex
    sid = span_id or uuid.uuid4().hex[:16]
    return f"00-{tid}-{sid}-01"

def parse_traceparent(header: str) -> dict:
    """Parse W3C traceparent header into component parts."""
    parts = header.strip().split("-")
    if len(parts) != 4:
        return {}
    return {"version": parts[0], "trace_id": parts[1], "parent_id": parts[2], "flags": parts[3]}

def inject_trace_context_env(traceparent: str) -> dict[str, str]:
    """Inject W3C traceparent into subprocess environment dictionary."""
    return {"TRACEPARENT": traceparent, "OTEL_TRACE_ID": traceparent.split("-")[1]}

def record_rss_metric(run_id: str, rss_bytes: int) -> dict:
    """Construct RSS memory telemetry datapoint."""
    return {"metric": "container_memory_rss_bytes", "run_id": run_id, "value": rss_bytes, "unit": "bytes"}

def record_disk_io_metric(run_id: str, read_bytes: int, write_bytes: int) -> dict:
    """Construct disk I/O telemetry datapoint."""
    return {"metric": "container_disk_io_bytes", "run_id": run_id, "read_bytes": read_bytes, "write_bytes": write_bytes}

def record_network_drop_metric(run_id: str, drops: int) -> dict:
    """Construct dropped packets telemetry datapoint."""
    return {"metric": "container_network_drops_total", "run_id": run_id, "drops": drops}

def calculate_percentile_buckets(durations: list[float]) -> dict[str, float]:
    """Compute p25, p50, p75, p90, p95, p99 percentile distribution."""
    if not durations:
        return {"p25": 0.0, "p50": 0.0, "p75": 0.0, "p90": 0.0, "p95": 0.0, "p99": 0.0}
    s = sorted(durations)
    n = len(s)
    def pct(p): return s[min(int(n * p), n - 1)]
    return {"p25": pct(0.25), "p50": pct(0.50), "p75": pct(0.75), "p90": pct(0.90), "p95": pct(0.95), "p99": pct(0.99)}

def format_prometheus_histogram_buckets(metric_name: str, buckets: dict[float, int]) -> list[str]:
    """Format histogram buckets into standard Prometheus exposition format."""
    lines = []
    for le, count in sorted(buckets.items()):
        lines.append(f'{metric_name}_bucket{{le="{le}"}} {count}')
    return lines

def format_audit_log_entry(action: str, actor: str, target: str, status: str) -> str:
    """Format audit event into single-line JSON log."""
    import json
    from datetime import datetime, timezone
    return json.dumps({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "actor": actor,
        "target": target,
        "status": status
    })

def generate_correlation_id() -> str:
    """Generate correlation ID for request tracing."""
    import uuid
    return f"corr_{uuid.uuid4().hex[:12]}"

def mask_sensitive_env_vars(env: dict[str, str], secret_keys: list[str] = None) -> dict[str, str]:
    """Mask passwords, tokens, and secrets in environment dictionary."""
    secrets = {"token", "key", "secret", "password", "auth", "credential"}
    if secret_keys:
        secrets.update(k.lower() for k in secret_keys)
    masked = {}
    for k, v in env.items():
        if any(s in k.lower() for s in secrets):
            masked[k] = "********"
        else:
            masked[k] = v
    return masked

def record_page_faults_metric(run_id: str, major_faults: int, minor_faults: int) -> dict:
    """Construct memory page faults telemetry datapoint."""
    return {
        "metric": "container_page_faults_total",
        "run_id": run_id,
        "major_faults": major_faults,
        "minor_faults": minor_faults
    }

def format_prometheus_cpu_seconds(run_id: str, user_sec: float, sys_sec: float) -> list[str]:
    """Format user and system CPU seconds in Prometheus gauge format."""
    return [
        f'termbox_container_cpu_user_seconds_total{{run_id="{run_id}"}} {user_sec:.4f}',
        f'termbox_container_cpu_system_seconds_total{{run_id="{run_id}"}} {sys_sec:.4f}'
    ]

def format_prometheus_memory_bytes(run_id: str, peak_bytes: int) -> str:
    """Format peak container memory usage in Prometheus gauge format."""
    return f'termbox_container_memory_peak_bytes{{run_id="{run_id}"}} {peak_bytes}'

def generate_w3c_baggage_header(items: dict[str, str]) -> str:
    """Generate W3C baggage header from key-value pairs."""
    return ", ".join(f"{k}={v}" for k, v in sorted(items.items()))

def parse_w3c_baggage_header(header: str) -> dict[str, str]:
    """Parse W3C baggage header into key-value dictionary."""
    res = {}
    for part in header.split(","):
        if "=" in part:
            k, v = part.strip().split("=", 1)
            res[k] = v
    return res

def record_lifecycle_timing(run_id: str, setup_ms: float, main_ms: float, verify_ms: float) -> dict:
    """Record granular command phase timings."""
    return {
        "run_id": run_id,
        "setup_ms": setup_ms,
        "main_ms": main_ms,
        "verify_ms": verify_ms,
        "total_ms": setup_ms + main_ms + verify_ms
    }

def assign_latency_bucket(duration_ms: float, buckets: list[float] = None) -> float:
    """Assign duration to appropriate histogram threshold bucket."""
    b = buckets or [10.0, 50.0, 100.0, 250.0, 500.0, 1000.0, 5000.0]
    for limit in sorted(b):
        if duration_ms <= limit:
            return limit
    return float("inf")

def build_run_audit_event(run_id: str, action: str, details: dict) -> dict:
    """Build structured JSON audit log for run lifecycle transition."""
    from datetime import datetime, timezone
    return {
        "event_id": f"audit_{run_id}_{action}",
        "run_id": run_id,
        "action": action,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "details": details
    }

def record_memory_swap_metric(run_id: str, swap_bytes: int) -> dict:
    """Construct container swap memory telemetry point."""
    return {"metric": "container_memory_swap_bytes", "run_id": run_id, "swap_bytes": swap_bytes}

def record_process_count_metric(run_id: str, pids: int) -> dict:
    """Construct active PID count telemetry point."""
    return {"metric": "container_pids_active", "run_id": run_id, "pids": pids}

def record_page_reclaim_metric(run_id: str, pgscan: int, pgsteal: int) -> dict:
    """Construct memory page reclamation pressure telemetry point."""
    return {"metric": "container_memory_reclaim_total", "run_id": run_id, "pgscan": pgscan, "pgsteal": pgsteal}

def calculate_network_throughput(rx_bytes: int, tx_bytes: int, duration_sec: float) -> dict[str, float]:
    """Compute RX/TX throughput in KB/s."""
    dur = max(0.001, duration_sec)
    return {"rx_kbps": (rx_bytes / 1024.0) / dur, "tx_kbps": (tx_bytes / 1024.0) / dur}

def record_fork_count_metric(run_id: str, total_forks: int) -> dict:
    """Construct process fork count telemetry point."""
    return {"metric": "container_forks_total", "run_id": run_id, "forks": total_forks}

def build_webhook_delivery_event(run_id: str, url: str, status_code: int, attempt: int) -> dict:
    """Construct audit event for webhook notification attempt."""
    from datetime import datetime, timezone
    return {
        "event": "webhook_delivery",
        "run_id": run_id,
        "url": url,
        "status_code": status_code,
        "attempt": attempt,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

def format_prometheus_oom_counter(total_ooms: int) -> str:
    """Format total OOM kills count for Prometheus metrics."""
    return f"termbox_container_oom_events_total {total_ooms}"

def format_prometheus_timeout_counter(total_timeouts: int) -> str:
    """Format total timeout count for Prometheus metrics."""
    return f"termbox_container_timeouts_total {total_timeouts}"

def generate_w3c_tracestate(vendor: str, state: str) -> str:
    """Generate W3C tracestate header string."""
    return f"{vendor}={state}"

def parse_w3c_tracestate(header: str) -> dict[str, str]:
    """Parse W3C tracestate header into vendor dictionary."""
    res = {}
    for item in header.split(","):
        if "=" in item:
            k, v = item.strip().split("=", 1)
            res[k] = v
    return res

def calculate_duration_stddev(durations: list[float]) -> float:
    """Calculate sample standard deviation of execution durations."""
    if len(durations) < 2:
        return 0.0
    mean = sum(durations) / len(durations)
    variance = sum((x - mean) ** 2 for x in durations) / (len(durations) - 1)
    import math
    return math.sqrt(variance)

def calculate_duration_mad(durations: list[float]) -> float:
    """Calculate median absolute deviation (MAD) for robust outlier detection."""
    if not durations:
        return 0.0
    s = sorted(durations)
    median = s[len(s) // 2]
    deviations = sorted([abs(x - median) for x in durations])
    return deviations[len(deviations) // 2]

def check_duration_sla(duration_ms: float, sla_ms: float = 1000.0) -> bool:
    """Check if task execution duration satisfied SLA latency threshold."""
    return duration_ms <= sla_ms

def is_valid_otel_span_kind(kind: str) -> bool:
    """Check if span kind matches standard OTEL enum."""
    return kind.upper() in ("INTERNAL", "SERVER", "CLIENT", "PRODUCER", "CONSUMER")

def calculate_p999(durations: list[float]) -> float:
    """Compute p99.9 percentile from durations list."""
    if not durations:
        return 0.0
    s = sorted(durations)
    idx = min(int(len(s) * 0.999), len(s) - 1)
    return s[idx]

def calculate_ema_latency(current_avg: float, new_sample: float, alpha: float = 0.2) -> float:
    """Calculate exponential moving average (EMA) latency."""
    return (alpha * new_sample) + ((1.0 - alpha) * current_avg)

def calculate_latency_jitter(durations: list[float]) -> float:
    """Calculate average latency jitter (successive packet delay difference)."""
    if len(durations) < 2:
        return 0.0
    diffs = [abs(durations[i] - durations[i - 1]) for i in range(1, len(durations))]
    return sum(diffs) / len(diffs)

def estimate_throughput_tps(task_count: int, total_time_ms: float) -> float:
    """Estimate transactions per second (TPS) throughput."""
    if total_time_ms <= 0:
        return 0.0
    return (task_count / total_time_ms) * 1000.0

def calculate_error_rate_percentage(failures: int, total: int) -> float:
    """Calculate percentage of failed executions."""
    if total <= 0:
        return 0.0
    return (failures / total) * 100.0

def calculate_memory_efficiency_ratio(used_mb: float, allocated_mb: float) -> float:
    """Calculate memory utilization ratio (clamped to [0.0, 1.0])."""
    if allocated_mb <= 0:
        return 0.0
    return min(1.0, max(0.0, used_mb / allocated_mb))

def calculate_latency_variance(durations: list[float]) -> float:
    """Calculate sample variance of execution latencies."""
    if len(durations) < 2:
        return 0.0
    mean = sum(durations) / len(durations)
    return sum((x - mean) ** 2 for x in durations) / (len(durations) - 1)

def calculate_latency_iqr(durations: list[float]) -> float:
    """Calculate interquartile range (IQR = Q3 - Q1) of execution latencies."""
    if len(durations) < 4:
        return 0.0
    s = sorted(durations)
    n = len(s)
    q1 = s[n // 4]
    q3 = s[(3 * n) // 4]
    return float(q3 - q1)

def calculate_duration_skewness(durations: list[float]) -> float:
    """Calculate Fisher-Pearson standardized moment coefficient for skewness."""
    if len(durations) < 3:
        return 0.0
    n = len(durations)
    mean = sum(durations) / n
    std = (sum((x - mean) ** 2 for x in durations) / n) ** 0.5
    if std == 0.0:
        return 0.0
    m3 = sum((x - mean) ** 3 for x in durations) / n
    return m3 / (std ** 3)

def calculate_duration_kurtosis(durations: list[float]) -> float:
    """Calculate excess kurtosis of execution durations."""
    if len(durations) < 4:
        return 0.0
    n = len(durations)
    mean = sum(durations) / n
    var = sum((x - mean) ** 2 for x in durations) / n
    if var == 0.0:
        return 0.0
    m4 = sum((x - mean) ** 4 for x in durations) / n
    return (m4 / (var ** 2)) - 3.0

def calculate_duration_cv(durations: list[float]) -> float:
    """Calculate coefficient of variation (std / mean) for durations."""
    if len(durations) < 2:
        return 0.0
    mean = sum(durations) / len(durations)
    if mean == 0.0:
        return 0.0
    std = (sum((x - mean) ** 2 for x in durations) / len(durations)) ** 0.5
    return std / mean

def calculate_p50(durations: list[float]) -> float:
    """Calculate 50th percentile (median) duration."""
    if not durations:
        return 0.0
    s = sorted(durations)
    mid = len(s) // 2
    if len(s) % 2 == 1:
        return s[mid]
    return (s[mid - 1] + s[mid]) / 2.0

def calculate_p90(durations: list[float]) -> float:
    """Calculate 90th percentile duration."""
    if not durations:
        return 0.0
    s = sorted(durations)
    idx = min(int(len(s) * 0.90), len(s) - 1)
    return s[idx]

def calculate_p95(durations: list[float]) -> float:
    """Calculate 95th percentile duration."""
    if not durations:
        return 0.0
    s = sorted(durations)
    idx = min(int(len(s) * 0.95), len(s) - 1)
    return s[idx]

def calculate_p99(durations: list[float]) -> float:
    """Calculate 99th percentile duration."""
    if not durations:
        return 0.0
    s = sorted(durations)
    idx = min(int(len(s) * 0.99), len(s) - 1)
    return s[idx]

def calculate_harmonic_mean(durations: list[float]) -> float:
    """Calculate harmonic mean of positive execution durations."""
    positives = [d for d in durations if d > 0]
    if not positives:
        return 0.0
    return len(positives) / sum(1.0 / d for d in positives)

def calculate_geometric_mean(durations: list[float]) -> float:
    """Calculate geometric mean of positive execution durations."""
    import math
    positives = [d for d in durations if d > 0]
    if not positives:
        return 0.0
    return math.exp(sum(math.log(d) for d in positives) / len(positives))

def calculate_trimmed_mean(durations: list[float], trim_ratio: float = 0.1) -> float:
    """Calculate trimmed mean excluding extreme tails."""
    if not durations:
        return 0.0
    s = sorted(durations)
    k = int(len(s) * trim_ratio)
    if 2 * k >= len(s):
        return sum(s) / len(s)
    trimmed = s[k:len(s) - k]
    return sum(trimmed) / len(trimmed)

def calculate_duration_range(durations: list[float]) -> float:
    """Calculate max - min duration spread."""
    if not durations:
        return 0.0
    return max(durations) - min(durations)

def calculate_sla_compliance_pct(durations: list[float], sla_ms: float = 1000.0) -> float:
    """Calculate percentage of runs completing within SLA threshold."""
    if not durations:
        return 100.0
    compliant = sum(1 for d in durations if d <= sla_ms)
    return (compliant / len(durations)) * 100.0

def calculate_p25(durations: list[float]) -> float:
    """Calculate 25th percentile (Q1) duration."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[len(s) // 4]

def calculate_p75(durations: list[float]) -> float:
    """Calculate 75th percentile (Q3) duration."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[(3 * len(s)) // 4]

def calculate_min_latency(durations: list[float]) -> float:
    """Return minimum latency in milliseconds."""
    return min(durations) if durations else 0.0

def calculate_max_latency(durations: list[float]) -> float:
    """Return maximum latency in milliseconds."""
    return max(durations) if durations else 0.0

def calculate_mean_latency(durations: list[float]) -> float:
    """Return arithmetic mean latency in milliseconds."""
    return sum(durations) / len(durations) if durations else 0.0

def count_sla_breaches(durations: list[float], sla_ms: float = 1000.0) -> int:
    """Count number of executions exceeding sla_ms."""
    return sum(1 for d in durations if d > sla_ms)

def calculate_apdex_score(durations: list[float], target_ms: float = 500.0) -> float:
    """Calculate Apdex score (Satisfied <= T, Tolerating <= 4T)."""
    if not durations:
        return 1.0
    satisfied = sum(1 for d in durations if d <= target_ms)
    tolerating = sum(1 for d in durations if target_ms < d <= 4.0 * target_ms)
    return (satisfied + 0.5 * tolerating) / len(durations)

def calculate_success_rate_percentage(successes: int, total: int) -> float:
    """Calculate percentage of passing runs."""
    if total <= 0:
        return 100.0
    return (successes / total) * 100.0

def format_duration_human(duration_ms: float) -> str:
    """Format millisecond duration into readable string (ms or s)."""
    if duration_ms < 1000.0:
        return f"{duration_ms:.1f}ms"
    return f"{duration_ms / 1000.0:.2f}s"

def calculate_cpu_utilization_pct(cpu_time_ms: float, wall_time_ms: float, num_cpus: float = 1.0) -> float:
    """Calculate CPU utilization percentage relative to allocated cores."""
    if wall_time_ms <= 0 or num_cpus <= 0:
        return 0.0
    return min(100.0, (cpu_time_ms / (wall_time_ms * num_cpus)) * 100.0)

def is_latency_outlier_iqr(value: float, durations: list[float], k: float = 1.5) -> bool:
    """Check if a latency sample is an upper IQR outlier (> Q3 + k * IQR)."""
    if len(durations) < 4:
        return False
    s = sorted(durations)
    q1 = s[len(s) // 4]
    q3 = s[(3 * len(s)) // 4]
    iqr = q3 - q1
    return value > (q3 + k * iqr)

def bucket_durations_histogram(durations: list[float], boundaries: list[float] | None = None) -> dict[str, int]:
    """Bucket durations into Prometheus-style histogram ranges."""
    bounds = boundaries or [100.0, 500.0, 1000.0, 5000.0]
    counts = {f"<={b}": 0 for b in bounds}
    counts["+Inf"] = 0
    for d in durations:
        placed = False
        for b in bounds:
            if d <= b:
                counts[f"<={b}"] += 1
                placed = True
                break
        if not placed:
            counts["+Inf"] += 1
    return counts

def is_valid_w3c_trace_id(trace_id: str) -> bool:
    """Validate 32-char lowercase hex W3C TraceContext trace-id."""
    import re
    return bool(re.match(r"^[0-9a-f]{32}$", trace_id)) and trace_id != "0" * 32

def is_valid_w3c_span_id(span_id: str) -> bool:
    """Validate 16-char lowercase hex W3C TraceContext span-id."""
    import re
    return bool(re.match(r"^[0-9a-f]{16}$", span_id)) and span_id != "0" * 16

def format_w3c_traceparent(trace_id: str, span_id: str, sampled: bool = True) -> str:
    """Format W3C traceparent header string."""
    flags = "01" if sampled else "00"
    return f"00-{trace_id}-{span_id}-{flags}"

def calculate_p10(durations: list[float]) -> float:
    """Calculate 10th percentile fast-path latency."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[len(s) // 10]

def calculate_iqm_latency(durations: list[float]) -> float:
    """Calculate interquartile mean (IQM) excluding top and bottom 25%."""
    if len(durations) < 4:
        return sum(durations) / len(durations) if durations else 0.0
    s = sorted(durations)
    q = len(s) // 4
    middle = s[q:len(s) - q]
    return sum(middle) / len(middle)

def calculate_failure_ratio(failures: int, total: int) -> float:
    """Return failure ratio in [0.0, 1.0]."""
    if total <= 0:
        return 0.0
    return min(1.0, max(0.0, failures / total))

def calculate_p05(durations: list[float]) -> float:
    """Calculate 5th percentile duration."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[int(len(s) * 0.05)]

def calculate_p20(durations: list[float]) -> float:
    """Calculate 20th percentile duration."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[int(len(s) * 0.20)]

def calculate_p40(durations: list[float]) -> float:
    """Calculate 40th percentile duration."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[int(len(s) * 0.40)]

def calculate_p60(durations: list[float]) -> float:
    """Calculate 60th percentile duration."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[int(len(s) * 0.60)]

def calculate_p80(durations: list[float]) -> float:
    """Calculate 80th percentile duration."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[min(int(len(s) * 0.80), len(s) - 1)]

def calculate_midrange_latency(durations: list[float]) -> float:
    """Calculate midrange (min + max) / 2."""
    if not durations:
        return 0.0
    return (min(durations) + max(durations)) / 2.0

def calculate_total_duration_ms(durations: list[float]) -> float:
    """Return total cumulative duration in milliseconds."""
    return sum(durations)

def calculate_rms_latency(durations: list[float]) -> float:
    """Calculate root mean square (RMS) latency."""
    if not durations:
        return 0.0
    return (sum(d * d for d in durations) / len(durations)) ** 0.5

def calculate_contraharmonic_mean(durations: list[float]) -> float:
    """Calculate contraharmonic mean (sum(x^2) / sum(x))."""
    total = sum(durations)
    if total <= 0:
        return 0.0
    return sum(d * d for d in durations) / total

def calculate_z_score(value: float, durations: list[float]) -> float:
    """Calculate standard score (z-score) of a latency sample."""
    if len(durations) < 2:
        return 0.0
    mean = sum(durations) / len(durations)
    std = (sum((d - mean) ** 2 for d in durations) / len(durations)) ** 0.5
    if std == 0.0:
        return 0.0
    return (value - mean) / std

def is_z_score_outlier(value: float, durations: list[float], threshold: float = 3.0) -> bool:
    """Check if sample z-score exceeds threshold."""
    return abs(calculate_z_score(value, durations)) > threshold

def calculate_decay_weight(age_seconds: float, half_life_seconds: float = 3600.0) -> float:
    """Compute exponential time-decay weight."""
    import math
    if half_life_seconds <= 0:
        return 1.0
    return math.exp(-math.log(2.0) * max(0.0, age_seconds) / half_life_seconds)

def calculate_rolling_average(durations: list[float], window: int = 5) -> list[float]:
    """Compute simple moving average over a sliding window."""
    if not durations or window <= 0:
        return []
    out = []
    for i in range(len(durations)):
        start = max(0, i - window + 1)
        seg = durations[start:i + 1]
        out.append(sum(seg) / len(seg))
    return out

def calculate_cumulative_durations(durations: list[float]) -> list[float]:
    """Compute running cumulative sum of durations."""
    acc = 0.0
    out = []
    for d in durations:
        acc += d
        out.append(acc)
    return out

def calculate_bytes_per_second(total_bytes: int, duration_ms: float) -> float:
    """Calculate I/O throughput in bytes per second."""
    if duration_ms <= 0:
        return 0.0
    return total_bytes / (duration_ms / 1000.0)

def format_bytes_mb(num_bytes: int) -> str:
    """Format byte count as human-readable MB string."""
    return f"{num_bytes / (1024 * 1024):.2f}MB"

def calculate_memory_headroom_pct(used_bytes: int, limit_bytes: int) -> float:
    """Calculate remaining memory headroom percentage [0.0, 100.0]."""
    if limit_bytes <= 0:
        return 0.0
    return max(0.0, min(100.0, ((limit_bytes - used_bytes) / limit_bytes) * 100.0))

def calculate_latency_delta_pct(baseline_ms: float, current_ms: float) -> float:
    """Calculate percentage change from baseline_ms to current_ms."""
    if baseline_ms <= 0:
        return 0.0
    return ((current_ms - baseline_ms) / baseline_ms) * 100.0

def is_latency_regression(baseline_ms: float, current_ms: float, max_increase_pct: float = 20.0) -> bool:
    """Detect whether current_ms regressed beyond max_increase_pct."""
    return calculate_latency_delta_pct(baseline_ms, current_ms) > max_increase_pct

def build_otel_resource_attrs(service_name: str = "termbox-runner", version: str = "1.8.0") -> dict[str, str]:
    """Build standard OpenTelemetry resource attributes dict."""
    return {"service.name": service_name, "service.version": version}

def map_exit_code_to_otel_status(exit_code: int) -> str:
    """Map container exit code to OTEL StatusCode ('OK' or 'ERROR')."""
    return "OK" if exit_code == 0 else "ERROR"

def format_prometheus_summary_totals(metric_name: str, durations: list[float]) -> str:
    """Format Prometheus _sum and _count lines for durations."""
    return f"{metric_name}_sum {sum(durations):.3f}\n{metric_name}_count {len(durations)}\n"

def calculate_error_budget_remaining_pct(error_rate_pct: float, max_error_budget_pct: float = 1.0) -> float:
    """Calculate remaining error budget percentage [0.0, 100.0]."""
    if max_error_budget_pct <= 0:
        return 0.0
    consumed = (error_rate_pct / max_error_budget_pct) * 100.0
    return max(0.0, 100.0 - consumed)

def calculate_slo_burn_rate(error_rate_pct: float, slo_error_budget_pct: float = 1.0) -> float:
    """Calculate SLO error budget burn rate multiplier."""
    if slo_error_budget_pct <= 0:
        return 0.0
    return error_rate_pct / slo_error_budget_pct

def calculate_p995(durations: list[float]) -> float:
    """Calculate 99.5th percentile duration."""
    if not durations:
        return 0.0
    s = sorted(durations)
    idx = min(int(len(s) * 0.995), len(s) - 1)
    return s[idx]

def calculate_p01(durations: list[float]) -> float:
    """Calculate 1st percentile ultra-fast latency."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[int(len(s) * 0.01)]

def calculate_p15(durations: list[float]) -> float:
    """Calculate 15th percentile latency."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[int(len(s) * 0.15)]

def calculate_p85(durations: list[float]) -> float:
    """Calculate 85th percentile latency."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[min(int(len(s) * 0.85), len(s) - 1)]

def calculate_p98(durations: list[float]) -> float:
    """Calculate 98th percentile latency."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[min(int(len(s) * 0.98), len(s) - 1)]

def calculate_p30(durations: list[float]) -> float:
    """Calculate 30th percentile duration."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[int(len(s) * 0.30)]

def calculate_p70(durations: list[float]) -> float:
    """Calculate 70th percentile duration."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[min(int(len(s) * 0.70), len(s) - 1)]

def calculate_winsorized_mean(durations: list[float], ratio: float = 0.1) -> float:
    """Calculate winsorized mean clamping extreme tails."""
    if not durations:
        return 0.0
    s = sorted(durations)
    k = int(len(s) * ratio)
    if 2 * k >= len(s):
        return sum(s) / len(s)
    low_val = s[k]
    high_val = s[len(s) - 1 - k]
    clamped = [max(low_val, min(high_val, x)) for x in s]
    return sum(clamped) / len(clamped)

def calculate_percentile_rank(value: float, durations: list[float]) -> float:
    """Return percentage [0.0, 100.0] of samples <= value."""
    if not durations:
        return 0.0
    le = sum(1 for d in durations if d <= value)
    return (le / len(durations)) * 100.0

def estimate_throughput_tpm(task_count: int, total_time_ms: float) -> float:
    """Estimate tasks per minute (TPM) throughput."""
    if total_time_ms <= 0:
        return 0.0
    return (task_count / total_time_ms) * 60000.0

def calculate_tail_latency_ratio(durations: list[float]) -> float:
    """Calculate p99 / p50 tail amplification ratio."""
    if not durations:
        return 0.0
    p50 = calculate_p50(durations)
    if p50 <= 0:
        return 0.0
    return calculate_p99(durations) / p50

def calculate_p02(durations: list[float]) -> float:
    """Calculate 2nd percentile latency."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[int(len(s) * 0.02)]

def calculate_p08(durations: list[float]) -> float:
    """Calculate 8th percentile latency."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[int(len(s) * 0.08)]

def calculate_p35(durations: list[float]) -> float:
    """Calculate 35th percentile latency."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[int(len(s) * 0.35)]

def calculate_p65(durations: list[float]) -> float:
    """Calculate 65th percentile latency."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[min(int(len(s) * 0.65), len(s) - 1)]

def calculate_p92(durations: list[float]) -> float:
    """Calculate 92nd percentile latency."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[min(int(len(s) * 0.92), len(s) - 1)]

def calculate_p97(durations: list[float]) -> float:
    """Calculate 97th percentile latency."""
    if not durations:
        return 0.0
    s = sorted(durations)
    return s[min(int(len(s) * 0.97), len(s) - 1)]

def calculate_quartile_dispersion(durations: list[float]) -> float:
    """Calculate quartile coefficient of dispersion (Q3 - Q1) / (Q3 + Q1)."""
    if len(durations) < 4:
        return 0.0
    q1 = calculate_p25(durations)
    q3 = calculate_p75(durations)
    if (q3 + q1) == 0:
        return 0.0
    return (q3 - q1) / (q3 + q1)
