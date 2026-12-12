"""Tests for security isolation and capability restriction schemas."""

from termbox_runner.models import ResourceLimits, SecurityOptions, TaskSubmission


def test_security_options_defaults():
    sec = SecurityOptions()
    assert sec.drop_capabilities == ["ALL"]
    assert sec.add_capabilities == []
    assert sec.no_new_privileges is True
    assert sec.read_only_rootfs is False
    assert sec.seccomp_profile is None


def test_task_submission_custom_security():
    task = TaskSubmission(
        main_cmd="echo secure",
        limits=ResourceLimits(
            security=SecurityOptions(
                read_only_rootfs=True,
                drop_capabilities=["ALL", "NET_ADMIN"],
                add_capabilities=["CHOWN"],
                no_new_privileges=True,
            )
        ),
    )
    assert task.limits.security.read_only_rootfs is True
    assert "CHOWN" in task.limits.security.add_capabilities
    assert "NET_ADMIN" in task.limits.security.drop_capabilities

def test_security_profiles_and_helpers():
    from termbox_runner.security import (
        generate_default_apparmor_profile,
        get_default_seccomp_profile,
        get_security_opts,
        get_whitelisted_capabilities,
        validate_read_only_rootfs,
        get_masked_paths,
        get_readonly_paths,
        emit_security_audit_event,
    )
    assert "termbox-default" in generate_default_apparmor_profile()
    assert "ptrace" in get_default_seccomp_profile()["syscalls"][0]["names"]
    assert "no-new-privileges:true" in get_security_opts()
    assert "CHOWN" in get_whitelisted_capabilities()
    assert validate_read_only_rootfs(True, True) is True
    assert validate_read_only_rootfs(True, False) is False
    assert "/proc/kcore" in get_masked_paths()
    assert "/proc/sys" in get_readonly_paths()
    audit = emit_security_audit_event("priv_esc_attempt", {"pid": 42})
    assert audit["event_type"] == "priv_esc_attempt"

def test_security_part3_features():
    from termbox_runner.security import get_strict_network_seccomp_profile, validate_dropped_capabilities
    from termbox_runner.runner import calculate_memory_reservation
    prof = get_strict_network_seccomp_profile()
    assert "socket" in prof["syscalls"][0]["names"]
    assert validate_dropped_capabilities(["ALL"]) is True
    assert validate_dropped_capabilities(["CHOWN"]) is False
    res = calculate_memory_reservation(100 * 1024 * 1024, 0.5)
    assert res == 50 * 1024 * 1024

def test_cgroups_and_security_extensions():
    from termbox_runner.runner import (
        calculate_cgroup_memory_high,
        calculate_cgroup_cpu_weight,
        calculate_cgroup_io_weight,
        get_low_tier_preset,
        build_tmpfs_mount_spec,
    )
    from termbox_runner.security import (
        get_extended_masked_paths,
        get_seccomp_architectures,
        has_dropped_all_capabilities,
    )
    assert calculate_cgroup_memory_high(1000) == 850
    assert calculate_cgroup_cpu_weight(1.0) == 100
    assert calculate_cgroup_io_weight(0) == 100
    assert get_low_tier_preset()["mem_limit"] == "128m"
    assert "nosuid" in build_tmpfs_mount_spec()["/tmp"]
    assert "/proc/acpi" in get_extended_masked_paths()
    assert "SCMP_ARCH_X86_64" in get_seccomp_architectures()
    assert has_dropped_all_capabilities(["ALL"]) is True

def test_security_part4_network_and_sysctls():
    from termbox_runner.runner import is_valid_network_mode, parse_cpuset_to_list, validate_volume_mount_mode
    from termbox_runner.security import is_safe_container_sysctl, override_seccomp_syscall_action
    assert is_valid_network_mode("none") is True
    assert is_valid_network_mode("bridge") is True
    assert parse_cpuset_to_list("0,2-4") == [0, 2, 3, 4]
    assert validate_volume_mount_mode("ro") is True
    assert is_safe_container_sysctl("net.ipv4.ip_forward") is True
    assert is_safe_container_sysctl("kernel.core_pattern") is False

def test_security_part5_device_and_oom():
    from termbox_runner.runner import compute_oom_score_adj, clamp_cpu_shares, parse_rate_limit_bytes
    from termbox_runner.security import get_restricted_devices_list, is_safe_device_rule
    assert compute_oom_score_adj(5) == 250
    assert clamp_cpu_shares(1) == 2
    assert parse_rate_limit_bytes("10m") == 10 * 1024 * 1024
    assert "/dev/mem" in get_restricted_devices_list()
    assert is_safe_device_rule("c 1:3 r") is True
    assert is_safe_device_rule("b *:* rwm") is False

def test_security_part6_utilities():
    from termbox_runner.security import (
        detect_docker_storage_driver,
        estimate_overlay2_diff_size,
        normalize_capability_names,
        parse_tmpfs_size_mb,
        is_valid_tmpfs_path,
        parse_device_numbers,
    )
    assert detect_docker_storage_driver("OVERLAY2") == "overlay2"
    assert estimate_overlay2_diff_size([100, 200]) == 300
    assert normalize_capability_names(["chown"]) == ["CAP_CHOWN"]
    assert parse_tmpfs_size_mb("64m") == 64
    assert is_valid_tmpfs_path("/tmp") is True
    assert is_valid_tmpfs_path("/etc") is False
    assert parse_device_numbers("1:3") == (1, 3)


def test_sandboxing_options_and_ulimits():
    from termbox_runner.security import (
        is_valid_pids_limit,
        normalize_memory_swappiness,
        is_valid_kernel_memory_mb,
        get_private_ipc_flag,
        is_valid_container_hostname,
        format_memory_reservation,
        is_valid_oom_score_adj,
        get_readonly_rootfs_flag,
        is_valid_seccomp_action,
        format_cgroup_parent,
        convert_shm_size_to_bytes,
        parse_nofile_limit,
        parse_nproc_limit,
        is_valid_memlock_limit,
        deduplicate_capabilities,
        is_valid_network_mode,
        is_valid_host_ip,
        forbid_privileged_mode,
        is_forbidden_socket_mount,
    )
    assert is_valid_pids_limit(100) is True
    assert is_valid_pids_limit(5) is False
    assert normalize_memory_swappiness(-10) == 0
    assert normalize_memory_swappiness(150) == 100
    assert is_valid_kernel_memory_mb(64) is True
    assert get_private_ipc_flag() == "--ipc=private"
    assert is_valid_container_hostname("sandbox-worker-1") is True
    assert is_valid_container_hostname("invalid host with spaces") is False
    assert format_memory_reservation(256) == "--memory-reservation=256m"
    assert is_valid_oom_score_adj(-500) is True
    assert is_valid_oom_score_adj(2000) is False
    assert get_readonly_rootfs_flag(True) == ["--read-only"]
    assert get_readonly_rootfs_flag(False) == []
    assert is_valid_seccomp_action("SCMP_ACT_KILL") is True
    assert format_cgroup_parent("agent") == "--cgroup-parent=agent.slice"
    assert convert_shm_size_to_bytes("64m") == 64 * 1024 * 1024
    assert parse_nofile_limit("1024:2048") == (1024, 2048)
    assert parse_nproc_limit("512") == (512, 512)
    assert is_valid_memlock_limit(-1) is True
    assert deduplicate_capabilities(["cap_net_admin", "CAP_NET_ADMIN"]) == ["CAP_NET_ADMIN"]
    assert is_valid_network_mode("bridge") is True
    assert is_valid_host_ip("192.168.1.1") is True
    assert is_valid_host_ip("999.1.1.1") is False
    assert forbid_privileged_mode(False) is True
    assert is_forbidden_socket_mount("/var/run/docker.sock") is True


def test_security_stop_signals_and_env():
    from termbox_runner.security import (
        sanitize_env_var_name,
        calculate_swap_limit_bytes,
        is_valid_stop_signal,
        format_tmpfs_mount_options,
        normalize_cpu_period,
        is_valid_dns_search_domain,
    )
    assert sanitize_env_var_name("my-var-1") == "MY_VAR_1"
    assert sanitize_env_var_name("1var") == "_1VAR"
    assert calculate_swap_limit_bytes(100, 1.0) == 200
    assert calculate_swap_limit_bytes(100, 0.0) == 100
    assert is_valid_stop_signal("SIGTERM") is True
    assert is_valid_stop_signal("SIGINVALID") is False
    opts = format_tmpfs_mount_options(128)
    assert "size=128m" in opts and "noexec" in opts
    assert normalize_cpu_period(500) == 1000
    assert normalize_cpu_period(2000000) == 1000000
    assert is_valid_dns_search_domain("sub.example.com") is True
    assert is_valid_dns_search_domain("") is False


def test_swap_limit_and_seccomp():
    from termbox_runner.security import is_valid_memory_swap_limit, is_valid_builtin_seccomp_profile
    assert is_valid_memory_swap_limit(1024, 2048) is True
    assert is_valid_memory_swap_limit(1024, -1) is True
    assert is_valid_memory_swap_limit(1024, 512) is False
    assert is_valid_builtin_seccomp_profile("default") is True
    assert is_valid_builtin_seccomp_profile("unknown") is False


def test_cpu_shares_blkio_and_dns():
    from termbox_runner.security import (
        is_valid_cpu_shares,
        is_valid_blkio_weight,
        get_init_process_flag,
        is_valid_dns_server,
        sanitize_container_label_key,
        is_valid_memory_reservation,
    )
    assert is_valid_cpu_shares(1024) is True
    assert is_valid_cpu_shares(1) is False
    assert is_valid_blkio_weight(500) is True
    assert is_valid_blkio_weight(5) is False
    assert get_init_process_flag(True) == ["--init"]
    assert get_init_process_flag(False) == []
    assert is_valid_dns_server("1.1.1.1") is True
    assert is_valid_dns_server("300.1.1.1") is False
    assert sanitize_container_label_key("Com.Example/App_1") == "com.example-app-1"
    assert is_valid_memory_reservation(128, 256) is True
    assert is_valid_memory_reservation(512, 256) is False


def test_cpu_quota_ro_mount_and_env_blocklist():
    from termbox_runner.security import (
        is_valid_cpu_quota_us,
        is_valid_ro_mount_path,
        is_blocked_env_var,
    )
    assert is_valid_cpu_quota_us(-1) is True
    assert is_valid_cpu_quota_us(50000) is True
    assert is_valid_cpu_quota_us(100) is False
    assert is_valid_ro_mount_path("/workspace/data") is True
    assert is_valid_ro_mount_path("/") is False
    assert is_valid_ro_mount_path("/workspace/../etc") is False
    assert is_blocked_env_var("LD_PRELOAD") is True
    assert is_blocked_env_var("APP_ENV") is False


def test_memory_parser_nano_cpus_and_sysctl():
    from termbox_runner.security import (
        parse_memory_limit_bytes,
        is_valid_nano_cpus,
        clamp_pids_limit,
        is_allowed_sysctl_key,
        is_valid_mount_mode,
        format_security_label,
    )
    assert parse_memory_limit_bytes("128m") == 128 * 1024 * 1024
    assert parse_memory_limit_bytes("1g") == 1024 * 1024 * 1024
    assert is_valid_nano_cpus(500_000_000) is True
    assert is_valid_nano_cpus(100) is False
    assert clamp_pids_limit(4) == 16
    assert clamp_pids_limit(10000) == 4096
    assert is_allowed_sysctl_key("net.ipv4.ip_forward") is True
    assert is_allowed_sysctl_key("kernel.shmmax") is False
    assert is_valid_mount_mode("ro") is True
    assert is_valid_mount_mode("exec") is False
    assert format_security_label("type", "spc_t") == "label=type:spc_t"


def test_cgroup_v2_mac_port_and_log_driver():
    from termbox_runner.security import (
        format_cgroup_cpu_max,
        format_cgroup_memory_high,
        validate_readonly_rootfs,
        is_valid_mac_address,
        is_valid_port_number,
        is_valid_uid_gid,
        is_valid_log_driver,
        is_valid_restart_policy,
        is_valid_workdir_path,
        is_valid_label_value,
    )
    assert format_cgroup_cpu_max(50000, 100000) == "50000 100000"
    assert format_cgroup_cpu_max(-1, 100000) == "max 100000"
    assert format_cgroup_memory_high(1024) == "1024"
    assert validate_readonly_rootfs(True, ["/tmp"]) is True
    assert validate_readonly_rootfs(True, []) is False
    assert is_valid_mac_address("02:42:ac:11:00:02") is True
    assert is_valid_mac_address("invalid-mac") is False
    assert is_valid_port_number(8000) is True
    assert is_valid_port_number(70000) is False
    assert is_valid_uid_gid(1000, 1000) is True
    assert is_valid_uid_gid(0, 0) is False
    assert is_valid_log_driver("json-file") is True
    assert is_valid_restart_policy("no") is True
    assert is_valid_workdir_path("/workspace") is True
    assert is_valid_workdir_path("relative/path") is False
    assert is_valid_label_value("ok") is True


def test_batch_154_security_cgroup_and_capabilities():
    from termbox_runner.security import (
        is_valid_cgroup_version,
        format_blkio_read_bps,
        format_blkio_write_bps,
        is_valid_cpuset_cpus,
        is_valid_cpuset_mems,
        is_valid_ulimit_core,
        get_disable_core_dump_flag,
        is_valid_cap_name,
        is_dangerous_capability,
        get_no_new_privileges_opt,
    )
    assert is_valid_cgroup_version("v2") is True
    assert format_blkio_read_bps("/dev/sda", 1048576) == "/dev/sda:1048576"
    assert format_blkio_write_bps("/dev/sda", 1048576) == "/dev/sda:1048576"
    assert is_valid_cpuset_cpus("0-3,5") is True
    assert is_valid_cpuset_cpus("invalid") is False
    assert is_valid_cpuset_mems("0,1") is True
    assert is_valid_ulimit_core(0) is True
    assert get_disable_core_dump_flag() == ["--ulimit", "core=0:0"]
    assert is_valid_cap_name("CAP_NET_BIND_SERVICE") is True
    assert is_dangerous_capability("CAP_SYS_ADMIN") is True
    assert is_dangerous_capability("NET_BIND_SERVICE") is False
    assert get_no_new_privileges_opt() == ["--security-opt", "no-new-privileges:true"]


def test_batch_154_security_images_and_mounts():
    from termbox_runner.security import (
        is_valid_image_digest,
        is_pinned_image_reference,
        is_latest_image_tag,
        is_valid_userns_mode,
        is_valid_pid_mode,
        is_valid_uts_mode,
        sanitize_container_name,
        is_valid_stop_timeout_sec,
        is_valid_log_max_size,
        is_valid_log_max_file,
        is_safe_bind_source,
        format_bind_mount_spec,
        is_valid_oom_kill_disable,
        is_valid_network_alias,
        mask_secret_env_values,
    )
    assert is_valid_image_digest("sha256:" + "a" * 64) is True
    assert is_pinned_image_reference("python:3.12-slim") is True
    assert is_latest_image_tag("alpine:latest") is True
    assert is_latest_image_tag("alpine:3.19") is False
    assert is_valid_userns_mode("") is True
    assert is_valid_pid_mode("host") is False
    assert is_valid_uts_mode("host") is False
    assert sanitize_container_name("___bad name!") == "bad-name-"
    assert is_valid_stop_timeout_sec(10) is True
    assert is_valid_log_max_size("10m") is True
    assert is_valid_log_max_file(5) is True
    assert is_safe_bind_source("/var/run") is False
    assert is_safe_bind_source("/home/user/work") is True
    assert format_bind_mount_spec("/src", "/dst", True) == "/src:/dst:ro"
    assert is_valid_oom_kill_disable(True, 1024) is True
    assert is_valid_oom_kill_disable(True, 0) is False
    assert is_valid_network_alias("worker-1") is True
    masked = mask_secret_env_values({"API_TOKEN": "secret123", "ENV": "prod"})
    assert masked["API_TOKEN"] == "***REDACTED***"
    assert masked["ENV"] == "prod"


def test_batch_33_security_profiles_and_cgroups():
    from termbox_runner.security import (
        is_valid_apparmor_profile,
        is_valid_selinux_opt,
        clamp_memory_swappiness,
        is_valid_shm_size_format,
        is_valid_device_cgroup_rule,
        truncate_container_hostname,
    )
    assert is_valid_apparmor_profile("docker-default") is True
    assert is_valid_selinux_opt("label=type:container_t") is True
    assert clamp_memory_swappiness(-5) == 0
    assert clamp_memory_swappiness(120) == 100
    assert is_valid_shm_size_format("64m") is True
    assert is_valid_device_cgroup_rule("c 1:3 rwm") is True
    assert truncate_container_hostname("a" * 70) == "a" * 63


def test_batch_253_ulimits_cgroups_and_syscalls():
    from termbox_runner.security import (
        is_valid_ulimit_fsize,
        is_valid_ulimit_stack,
        is_valid_ulimit_cpu,
        is_valid_ulimit_msgqueue,
        is_valid_ulimit_nice,
        is_valid_ulimit_rtprio,
        get_tcp_syncookies_sysctl,
        is_valid_somaxconn,
        is_valid_unprivileged_port_start,
        format_cgroup_pids_max,
        format_cgroup_memory_max,
        format_cgroup_swap_max,
        is_valid_cgroup_io_weight,
        is_valid_cgroup_cpu_weight,
        is_allowed_image_registry,
        is_valid_image_tag,
        is_valid_image_repo,
        is_syscall_in_seccomp_allowlist,
        is_high_risk_syscall,
        is_valid_octal_mode,
    )
    assert is_valid_ulimit_fsize(-1) is True
    assert is_valid_ulimit_stack(8388608) is True
    assert is_valid_ulimit_cpu(60) is True
    assert is_valid_ulimit_msgqueue(0) is True
    assert is_valid_ulimit_nice(20) is True
    assert is_valid_ulimit_rtprio(0) is True
    assert get_tcp_syncookies_sysctl() == ("net.ipv4.tcp_syncookies", "1")
    assert is_valid_somaxconn(1024) is True
    assert is_valid_unprivileged_port_start(1024) is True
    assert format_cgroup_pids_max(128) == "128"
    assert format_cgroup_memory_max(-1) == "max"
    assert format_cgroup_swap_max(0) == "0"
    assert is_valid_cgroup_io_weight(100) is True
    assert is_valid_cgroup_cpu_weight(100) is True
    assert is_allowed_image_registry("python:3.12", ["docker.io"]) is True
    assert is_allowed_image_registry("ghcr.io/org/app:1.0", ["ghcr.io"]) is True
    assert is_valid_image_tag("3.12-slim") is True
    assert is_valid_image_repo("library/python") is True
    assert is_syscall_in_seccomp_allowlist("read", {"read", "write"}) is True
    assert is_high_risk_syscall("ptrace") is True
    assert is_valid_octal_mode("1777") is True


def test_batch_253_network_paths_and_clamps():
    from termbox_runner.security import (
        has_path_traversal,
        is_valid_ipv6_dns,
        is_valid_cidr_subnet,
        is_loopback_ip,
        is_private_ip,
        is_valid_env_value_size,
        is_valid_env_count,
        is_valid_command_length,
        contains_shell_metacharacters,
        is_blocked_cap_add,
        is_valid_device_path,
        get_readonly_paths_defaults,
        get_masked_paths_defaults,
        is_rootless_uid,
        is_rootless_gid,
        clamp_timeout_seconds,
        clamp_memory_mb,
        clamp_cpu_count,
        is_valid_label_count,
        is_valid_annotation_key,
    )
    assert has_path_traversal("/tmp/../etc") is True
    assert is_valid_ipv6_dns("2001:4860:4860::8888") is True
    assert is_valid_cidr_subnet("10.0.0.0/8") is True
    assert is_loopback_ip("127.0.0.1") is True
    assert is_private_ip("192.168.1.10") is True
    assert is_valid_env_value_size("abc") is True
    assert is_valid_env_count({"A": "1"}) is True
    assert is_valid_command_length("echo hi") is True
    assert contains_shell_metacharacters("echo hi; rm -rf /") is True
    assert is_blocked_cap_add("SYS_ADMIN") is True
    assert is_valid_device_path("/dev/null") is True
    assert "/proc/sys" in get_readonly_paths_defaults()
    assert "/proc/kcore" in get_masked_paths_defaults()
    assert is_rootless_uid(1000) is True
    assert is_rootless_gid(1000) is True
    assert clamp_timeout_seconds(0.1) == 1.0
    assert clamp_memory_mb(4) == 16
    assert clamp_cpu_count(0.01) == 0.1
    assert is_valid_label_count({"a": "b"}) is True
    assert is_valid_annotation_key("io.termbox.run/id") is True


def test_batch_54_v19_security():
    from termbox_runner.security import (
        is_valid_cpu_period_us,
        is_valid_memory_soft_limit_mb,
        is_readonly_tmpfs_enabled,
        is_valid_seccomp_json_structure,
        parse_port_range,
        is_valid_volume_option,
        is_valid_ulimit_data,
        is_valid_ulimit_rss,
        parse_cgroup_cpu_stat,
        sanitize_rfc1123_hostname,
    )
    assert is_valid_cpu_period_us(100000) is True
    assert is_valid_memory_soft_limit_mb(128, 256) is True
    assert is_readonly_tmpfs_enabled("ro,noexec") is True
    assert is_valid_seccomp_json_structure({"defaultAction": "SCMP_ACT_ERRNO", "syscalls": []}) is True
    assert parse_port_range("8000-8010") == (8000, 8010)
    assert is_valid_volume_option("ro") is True
    assert is_valid_ulimit_data(-1) is True
    assert is_valid_ulimit_rss(10485760) is True
    parsed = parse_cgroup_cpu_stat("usage_usec 12345\nnr_periods 10")
    assert parsed["usage_usec"] == 12345
    assert sanitize_rfc1123_hostname("My_Host!") == "my-host"


def test_batch_78_v20_security():
    from termbox_runner.security import (
        is_valid_mqueue_msg_max,
        format_cgroup_memory_min,
        format_cgroup_memory_low,
        is_valid_seccomp_arch,
        normalize_cap_prefix,
        is_valid_mount_propagation,
        is_isolated_ipc_mode,
        is_valid_dns_option,
        is_oom_exit_code,
        is_timeout_exit_code,
        is_sigterm_exit_code,
        is_sigsegv_exit_code,
    )
    assert is_valid_mqueue_msg_max(10) is True
    assert format_cgroup_memory_min(1024) == "1024"
    assert format_cgroup_memory_low(512) == "512"
    assert is_valid_seccomp_arch("SCMP_ARCH_X86_64") is True
    assert normalize_cap_prefix("net_raw") == "CAP_NET_RAW"
    assert is_valid_mount_propagation("rprivate") is True
    assert is_isolated_ipc_mode("private") is True
    assert is_valid_dns_option("ndots:5") is True
    assert is_oom_exit_code(137) is True
    assert is_timeout_exit_code(124) is True
    assert is_sigterm_exit_code(143) is True
    assert is_sigsegv_exit_code(139) is True


def test_batch_89_v21_security():
    from termbox_runner.security import (
        is_sigkill_exit_code,
        is_sigabrt_exit_code,
        is_sigbus_exit_code,
        is_sigfpe_exit_code,
        is_sigill_exit_code,
        is_cmd_not_found_exit_code,
        is_cmd_not_executable_exit_code,
        format_cgroup_io_max,
        format_cgroup_oom_group,
        build_bind_mount_flag,
        build_tmpfs_flag,
        build_hostname_flag,
        build_workdir_flag,
        build_cap_drop_all_flag,
    )
    assert is_sigkill_exit_code(137) is True
    assert is_sigabrt_exit_code(134) is True
    assert is_sigbus_exit_code(135) is True
    assert is_sigfpe_exit_code(136) is True
    assert is_sigill_exit_code(132) is True
    assert is_cmd_not_found_exit_code(127) is True
    assert is_cmd_not_executable_exit_code(126) is True
    assert format_cgroup_io_max("8:0", 1048576, 1048576) == "8:0 rbps=1048576 wbps=1048576"
    assert format_cgroup_oom_group(True) == "1"
    assert build_bind_mount_flag("/a", "/b", True) == ["-v", "/a:/b:ro"]
    assert build_tmpfs_flag("/tmp", 32) == ["--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=32m"]
    assert build_hostname_flag("box") == ["--hostname", "box"]
    assert build_workdir_flag("/app") == ["-w", "/app"]
    assert build_cap_drop_all_flag() == ["--cap-drop=ALL"]
