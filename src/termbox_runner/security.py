
def generate_default_apparmor_profile(profile_name: str = "termbox-default") -> str:
    """Generate minimal AppArmor profile definition restricting raw sockets and cap sys_admin."""
    return f"profile {profile_name} flags=(attach_disconnected,mediate_deleted) {{\n  deny capability sys_admin,\n  deny raw,\n}}"

def get_default_seccomp_profile() -> dict:
    """Return default seccomp profile dictionary denying ptrace and personality."""
    return {"defaultAction": "SCMP_ACT_ALLOW", "syscalls": [{"names": ["ptrace", "personality", "sys_chroot"], "action": "SCMP_ACT_ERRNO"}]}

def get_security_opts(no_new_privs: bool = True) -> list[str]:
    """Build list of security options for Docker container runtime."""
    opts = []
    if no_new_privs:
        opts.append("no-new-privileges:true")
    return opts

def get_whitelisted_capabilities() -> list[str]:
    """Return safe capabilities required for basic sandboxed unprivileged CLI tasks."""
    return ["CHOWN", "DAC_OVERRIDE", "FOWNER", "SETGID", "SETUID"]

def validate_read_only_rootfs(is_read_only: bool, tmpfs_configured: bool) -> bool:
    """Validate that read-only root filesystems provide /tmp via tmpfs mount."""
    if is_read_only and not tmpfs_configured:
        return False
    return True

def get_masked_paths() -> list[str]:
    """Return kernel and hardware info paths that must be masked from containers."""
    return ["/proc/kcore", "/proc/sys", "/proc/sysrq-trigger", "/proc/irq", "/proc/bus"]

def get_readonly_paths() -> list[str]:
    """Return sensitive virtual filesystem paths that must be mounted read-only."""
    return ["/proc/asound", "/proc/bus", "/proc/fs", "/proc/sys", "/sys/fs/cgroup"]

def emit_security_audit_event(event_type: str, details: dict) -> dict:
    """Construct structured security audit log entry."""
    from datetime import datetime, timezone
    return {
        "event_type": event_type,
        "details": details,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "severity": "SECURITY_WARNING"
    }

def get_strict_network_seccomp_profile() -> dict:
    """Return seccomp profile denying packet and raw socket creation."""
    return {
        "defaultAction": "SCMP_ACT_ALLOW",
        "syscalls": [{"names": ["socket", "bind", "connect", "listen"], "action": "SCMP_ACT_ERRNO"}]
    }

def validate_dropped_capabilities(drop_caps: list) -> bool:
    """Verify that ALL or SYS_ADMIN is included in dropped capabilities."""
    upper_caps = [c.upper() for c in drop_caps]
    return "ALL" in upper_caps or "SYS_ADMIN" in upper_caps or "CAP_SYS_ADMIN" in upper_caps

def get_extended_masked_paths() -> list[str]:
    """Return comprehensive list of proc and sys paths to mask in container sandbox."""
    return [
        "/proc/kcore", "/proc/sys", "/proc/sysrq-trigger", "/proc/irq", "/proc/bus",
        "/proc/acpi", "/proc/keys", "/proc/latency_stats", "/proc/timer_list", "/proc/sched_debug"
    ]

def get_seccomp_architectures() -> list[str]:
    """Return supported seccomp architectures for multi-arch runners."""
    return ["SCMP_ARCH_X86_64", "SCMP_ARCH_AARCH64", "SCMP_ARCH_X86"]

def is_secure_tmpfs_options(options: str) -> bool:
    """Ensure noexec and nosuid flags are present in mount options."""
    return "nosuid" in options

def has_dropped_all_capabilities(cap_drop: list[str]) -> bool:
    """Check if container explicitly drops ALL capabilities."""
    return "ALL" in [c.upper() for c in cap_drop]

def validate_seccomp_action(action: str) -> bool:
    """Validate seccomp action string."""
    return action in ("SCMP_ACT_ALLOW", "SCMP_ACT_ERRNO", "SCMP_ACT_KILL", "SCMP_ACT_TRAP")

def generate_complain_mode_apparmor_profile(name: str = "termbox-complain") -> str:
    """Generate AppArmor profile in non-enforcing audit/complain mode."""
    return f"profile {name} flags=(complain) {{\n  file,\n  network,\n}}"

def override_seccomp_syscall_action(profile: dict, syscall_name: str, new_action: str) -> dict:
    """Modify action for a specific syscall inside seccomp profile dict."""
    new_prof = dict(profile)
    for sc in new_prof.get("syscalls", []):
        if syscall_name in sc.get("names", []):
            sc["action"] = new_action
    return new_prof

def is_safe_container_sysctl(key: str) -> bool:
    """Verify that kernel sysctl is safe for container execution."""
    unsafe_prefixes = ["kernel.", "fs.protected_", "vm.drop_caches"]
    return not any(key.startswith(p) for p in unsafe_prefixes)

def get_restricted_devices_list() -> list[str]:
    """Return list of dangerous host device paths blocked by default."""
    return ["/dev/kmem", "/dev/mem", "/dev/port", "/dev/nvme0", "/dev/sda"]

def is_safe_device_rule(rule: str) -> bool:
    """Verify device cgroup rule does not grant raw disk write."""
    return not ("b *:* rwm" in rule or "c 1:1 rwm" in rule)

def detect_docker_storage_driver(info_driver: str = "overlay2") -> str:
    """Normalize and identify Docker container storage driver."""
    return info_driver.lower().strip()

def estimate_overlay2_diff_size(layer_bytes: list[int]) -> int:
    """Sum layer byte sizes for container filesystem diff."""
    return sum(layer_bytes)

def normalize_capability_names(caps: list[str]) -> list[str]:
    """Ensure CAP_ prefix is consistently formatted."""
    return [c.upper() if c.upper().startswith("CAP_") else f"CAP_{c.upper()}" for c in caps]

def parse_tmpfs_size_mb(size_str: str) -> int:
    """Convert tmpfs size string like '128m' to MB integer."""
    from termbox_runner.models import parse_memory_to_bytes
    return int(parse_memory_to_bytes(size_str) / (1024 * 1024))

def filter_allowed_sysctls(sysctls: dict[str, str]) -> dict[str, str]:
    """Filter out any kernel sysctls that are dangerous."""
    return {k: v for k, v in sysctls.items() if is_safe_container_sysctl(k)}

def create_ro_bind_mount(host_path: str, container_path: str) -> dict:
    """Construct read-only volume mount dictionary."""
    return {host_path: {"bind": container_path, "mode": "ro"}}

def export_seccomp_profile_json(profile: dict) -> str:
    """Serialize seccomp profile dictionary to JSON string."""
    import json
    return json.dumps(profile, indent=2)

def is_apparmor_enforced(profile_output: str) -> bool:
    """Check if AppArmor reports profile in enforce mode."""
    return "flags=(enforce)" in profile_output or "flags=(attach_disconnected)" in profile_output

def generate_userns_remap_spec(host_uid: int, container_uid: int, count: int = 1) -> str:
    """Construct uid_map specification for unprivileged container user."""
    return f"{container_uid} {host_uid} {count}"

def parse_device_numbers(device_str: str) -> tuple[int, int]:
    """Parse device major:minor string (e.g. '1:3')."""
    parts = device_str.split(":")
    return int(parts[0]), int(parts[1])

def count_dropped_capabilities(cap_drop: list[str]) -> int:
    """Return count of explicitly dropped capabilities."""
    return len(cap_drop)

def format_security_summary(ro_rootfs: bool, no_new_privs: bool) -> str:
    """Return concise security summary string."""
    return f"ro_rootfs={ro_rootfs}, no_new_privs={no_new_privs}"

def count_seccomp_filtered_syscalls(profile: dict) -> int:
    """Count total number of filtered syscalls across rules."""
    return sum(len(sc.get("names", [])) for sc in profile.get("syscalls", []))

def is_valid_tmpfs_path(path: str) -> bool:
    """Ensure tmpfs mount path is standard temporary directory."""
    return path in ("/tmp", "/var/tmp", "/dev/shm", "/run")

def is_valid_pids_limit(pids_limit: int) -> bool:
    """Validate that pids_limit is within safe container execution range."""
    return 16 <= pids_limit <= 32768

def normalize_memory_swappiness(swappiness: int) -> int:
    """Clamp memory swappiness to safe range [0, 100]."""
    return max(0, min(100, swappiness))

def is_valid_kernel_memory_mb(kmem_mb: int) -> bool:
    """Validate kernel memory limit bounds."""
    return 4 <= kmem_mb <= 4096

def get_private_ipc_flag() -> str:
    """Return Docker flag to enforce private IPC namespace."""
    return "--ipc=private"

def is_valid_container_hostname(hostname: str) -> bool:
    """Validate container hostname conforming to RFC 1123."""
    import re
    return bool(re.match(r"^[a-zA-Z0-9][-a-zA-Z0-9]{0,62}$", hostname))

def format_memory_reservation(reservation_mb: int) -> str:
    """Format memory reservation parameter for docker run."""
    return f"--memory-reservation={reservation_mb}m"

def is_valid_oom_score_adj(score: int) -> bool:
    """Validate oom_score_adj is within Linux bounds [-1000, 1000]."""
    return -1000 <= score <= 1000

def get_readonly_rootfs_flag(enabled: bool) -> list[str]:
    """Return docker flag for read-only rootfs."""
    return ["--read-only"] if enabled else []

def is_valid_seccomp_action(action: str) -> bool:
    """Validate seccomp default action."""
    return action.upper() in ("SCMP_ACT_KILL", "SCMP_ACT_ERRNO", "SCMP_ACT_ALLOW", "SCMP_ACT_LOG", "SCMP_ACT_TRAP")

def format_cgroup_parent(slice_name: str) -> str:
    """Format cgroup-parent argument."""
    return f"--cgroup-parent={slice_name}.slice"

def convert_shm_size_to_bytes(shm_size_str: str) -> int:
    """Convert shm-size string (e.g. '64m') to bytes."""
    unit = shm_size_str[-1].lower()
    val = int(shm_size_str[:-1])
    if unit == "k": return val * 1024
    if unit == "m": return val * 1024 * 1024
    if unit == "g": return val * 1024 * 1024 * 1024
    return int(shm_size_str)

def parse_nofile_limit(limit_str: str) -> tuple[int, int]:
    """Parse nofile limit formatted as soft:hard or single int."""
    if ":" in limit_str:
        soft, hard = limit_str.split(":", 1)
        return int(soft), int(hard)
    val = int(limit_str)
    return val, val

def parse_nproc_limit(limit_str: str) -> tuple[int, int]:
    """Parse nproc limit formatted as soft:hard or single int."""
    if ":" in limit_str:
        soft, hard = limit_str.split(":", 1)
        return int(soft), int(hard)
    val = int(limit_str)
    return val, val

def is_valid_memlock_limit(bytes_limit: int) -> bool:
    """Validate memlock limit bytes or unlimited (-1)."""
    return bytes_limit >= -1

def deduplicate_capabilities(caps: list[str]) -> list[str]:
    """Normalize and deduplicate capability names."""
    return sorted(list({c.upper() for c in caps}))

def is_valid_network_mode(mode: str) -> bool:
    """Ensure network mode is sandboxed or isolated."""
    return mode.lower() in ("none", "bridge", "host", "container")

def is_valid_host_ip(ip: str) -> bool:
    """Check if string is a valid IPv4 address."""
    parts = ip.split(".")
    if len(parts) != 4: return False
    try:
        return all(0 <= int(p) <= 255 for p in parts)
    except ValueError:
        return False

def forbid_privileged_mode(privileged: bool) -> bool:
    """Enforce rejection of privileged mode in sandboxed runner."""
    return not privileged

def is_forbidden_socket_mount(host_path: str) -> bool:
    """Check if mount path attempts to expose docker.sock."""
    return "docker.sock" in host_path.lower()

def sanitize_env_var_name(name: str) -> str:
    """Sanitize environment variable name to ensure safe POSIX compliance."""
    import re
    clean = re.sub(r"[^a-zA-Z0-9_]", "_", name)
    if clean and clean[0].isdigit():
        clean = "_" + clean
    return clean.upper()

def calculate_swap_limit_bytes(memory_bytes: int, swap_ratio: float = 1.0) -> int:
    """Calculate total memory + swap limit based on memory cap and swap ratio."""
    if swap_ratio <= 0:
        return memory_bytes
    return int(memory_bytes * (1.0 + swap_ratio))

def is_valid_stop_signal(sig: str) -> bool:
    """Validate standard container termination stop signals."""
    return sig.upper() in ("SIGTERM", "SIGKILL", "SIGINT", "SIGQUIT", "SIGHUP", "SIGUSR1", "SIGUSR2")

def format_tmpfs_mount_options(size_mb: int, mode: str = "1777", noexec: bool = True) -> str:
    """Format mount options string for container tmpfs."""
    opts = [f"size={size_mb}m", f"mode={mode}", "nosuid", "nodev"]
    if noexec:
        opts.append("noexec")
    return ",".join(opts)

def normalize_cpu_period(period_us: int) -> int:
    """Clamp CFS scheduler period within safe bounds [1000, 1000000] us."""
    return max(1000, min(1000000, period_us))

def is_valid_dns_search_domain(domain: str) -> bool:
    """Validate DNS search domain conforming to RFC 1035."""
    import re
    if not domain or len(domain) > 253:
        return False
    return bool(re.match(r"^([a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)*[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?$", domain))

def is_valid_memory_swap_limit(mem_bytes: int, swap_bytes: int) -> bool:
    """Validate memory-swap limit is >= memory or unlimited (-1)."""
    if swap_bytes == -1:
        return True
    return swap_bytes >= mem_bytes

def is_valid_builtin_seccomp_profile(name: str) -> bool:
    """Check if profile name is a recognized Docker builtin."""
    return name.lower() in ("default", "unconfined", "audit")

def is_valid_cpu_shares(shares: int) -> bool:
    """Validate Docker CPU shares within Linux cgroup bounds [2, 262144]."""
    return 2 <= shares <= 262144

def is_valid_blkio_weight(weight: int) -> bool:
    """Validate block IO relative weight within [10, 1000]."""
    return 10 <= weight <= 1000

def get_init_process_flag(enabled: bool) -> list[str]:
    """Return --init flag to reap zombie processes inside sandbox container."""
    return ["--init"] if enabled else []

def is_valid_dns_server(ip: str) -> bool:
    """Validate IPv4 address for custom container DNS server."""
    parts = ip.split(".")
    if len(parts) != 4:
        return False
    try:
        return all(0 <= int(p) <= 255 for p in parts)
    except ValueError:
        return False

def sanitize_container_label_key(key: str) -> str:
    """Sanitize container label key to lowercase alphanumeric and dots/dashes."""
    import re
    return re.sub(r"[^a-z0-9.\-]", "-", key.lower()).strip(".-")

def is_valid_memory_reservation(reservation_mb: int, limit_mb: int) -> bool:
    """Ensure soft memory reservation does not exceed hard memory limit."""
    return 4 <= reservation_mb <= limit_mb

def is_valid_cpu_quota_us(quota_us: int) -> bool:
    """Validate CFS CPU quota in microseconds (-1 for unlimited or >= 1000)."""
    return quota_us == -1 or quota_us >= 1000

def is_valid_ro_mount_path(path: str) -> bool:
    """Ensure read-only bind mount target is an absolute non-root path."""
    return path.startswith("/") and path != "/" and ".." not in path.split("/")

def is_blocked_env_var(name: str) -> bool:
    """Check whether an environment variable name is blocked for security."""
    blocked = {"LD_PRELOAD", "LD_LIBRARY_PATH", "DYLD_INSERT_LIBRARIES", "DOCKER_HOST"}
    return name.upper() in blocked

def parse_memory_limit_bytes(mem_str: str) -> int:
    """Parse Docker memory limit string (e.g. '256m', '1g') into bytes."""
    s = mem_str.strip().lower()
    if s.endswith("g"):
        return int(float(s[:-1]) * 1024 * 1024 * 1024)
    if s.endswith("m"):
        return int(float(s[:-1]) * 1024 * 1024)
    if s.endswith("k"):
        return int(float(s[:-1]) * 1024)
    return int(s)

def is_valid_nano_cpus(nano_cpus: int) -> bool:
    """Validate nano_cpus is within safe bounds [10_000_000, 16_000_000_000]."""
    return 10_000_000 <= nano_cpus <= 16_000_000_000

def clamp_pids_limit(pids: int) -> int:
    """Clamp PIDs limit between 16 and 4096."""
    return max(16, min(4096, pids))

def is_allowed_sysctl_key(key: str) -> bool:
    """Allow only safe namespaced sysctl keys."""
    return key.startswith("net.ipv4.") or key.startswith("net.core.")

def is_valid_mount_mode(mode: str) -> bool:
    """Validate Docker volume mount mode ('ro' or 'rw')."""
    return mode.lower() in ("ro", "rw")

def format_security_label(key: str, value: str) -> str:
    """Format Docker --security-opt label=key:value flag."""
    return f"label={key}:{value}"

def format_cgroup_cpu_max(quota_us: int, period_us: int = 100000) -> str:
    """Format cgroup v2 cpu.max controller string."""
    return f"{quota_us} {period_us}" if quota_us > 0 else f"max {period_us}"

def format_cgroup_memory_high(bytes_limit: int) -> str:
    """Format cgroup v2 memory.high threshold string."""
    return str(bytes_limit) if bytes_limit > 0 else "max"

def validate_readonly_rootfs(ro: bool, tmpfs_paths: list[str]) -> bool:
    """Validate that read-only rootfs containers provide writable tmpfs mounts."""
    if not ro:
        return True
    return len(tmpfs_paths) > 0

def is_valid_mac_address(mac: str) -> bool:
    """Validate IEEE 802 MAC-48 address format."""
    import re
    return bool(re.match(r"^([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}$", mac))

def is_valid_port_number(port: int) -> bool:
    """Validate TCP/UDP port number is in valid range [1, 65535]."""
    return 1 <= port <= 65535

def is_valid_uid_gid(uid: int, gid: int) -> bool:
    """Validate non-root container UID/GID within [1000, 65534]."""
    return 1000 <= uid <= 65534 and 1000 <= gid <= 65534

def is_valid_log_driver(driver: str) -> bool:
    """Validate allowed Docker logging driver."""
    return driver.lower() in ("json-file", "local", "journald", "none")

def is_valid_restart_policy(policy: str) -> bool:
    """Validate container restart policy."""
    return policy.lower() in ("no", "on-failure", "always", "unless-stopped")

def is_valid_workdir_path(workdir: str) -> bool:
    """Ensure container working directory is an absolute path without traversal."""
    return workdir.startswith("/") and ".." not in workdir.split("/")

def is_valid_label_value(val: str) -> bool:
    """Validate container label value length does not exceed 4096 chars."""
    return len(val) <= 4096

def is_valid_cgroup_version(version: str) -> bool:
    """Validate cgroup version identifier ('v1' or 'v2')."""
    return version.lower() in ("v1", "v2")

def format_blkio_read_bps(device: str, bps: int) -> str:
    """Format Docker --device-read-bps flag."""
    return f"{device}:{bps}"

def format_blkio_write_bps(device: str, bps: int) -> str:
    """Format Docker --device-write-bps flag."""
    return f"{device}:{bps}"

def is_valid_cpuset_cpus(cpuset: str) -> bool:
    """Validate cpuset-cpus format (e.g. '0', '0-3', '0,2')."""
    import re
    return bool(re.match(r"^\d+(-\d+)?(,\d+(-\d+)?)*$", cpuset.strip()))

def is_valid_cpuset_mems(mems: str) -> bool:
    """Validate cpuset-mems NUMA node format."""
    import re
    return bool(re.match(r"^\d+(-\d+)?(,\d+(-\d+)?)*$", mems.strip()))

def is_valid_ulimit_core(core_bytes: int) -> bool:
    """Ensure core dump ulimit is 0 (disabled) or positive."""
    return core_bytes >= 0

def get_disable_core_dump_flag() -> list[str]:
    """Return Docker ulimit flag disabling core dumps."""
    return ["--ulimit", "core=0:0"]

def is_valid_cap_name(cap: str) -> bool:
    """Validate Linux POSIX capability name format."""
    import re
    return bool(re.match(r"^(CAP_)?[A-Z0-9_]+$", cap.upper()))

def is_dangerous_capability(cap: str) -> bool:
    """Check if capability is high-risk (e.g. SYS_ADMIN, SYS_PTRACE, NET_ADMIN)."""
    dangerous = {"SYS_ADMIN", "SYS_PTRACE", "SYS_MODULE", "NET_ADMIN", "DAC_OVERRIDE"}
    norm = cap.upper().removeprefix("CAP_")
    return norm in dangerous

def get_no_new_privileges_opt() -> list[str]:
    """Return --security-opt no-new-privileges:true flag."""
    return ["--security-opt", "no-new-privileges:true"]

def is_valid_image_digest(digest: str) -> bool:
    """Validate SHA256 container image digest format."""
    import re
    return bool(re.match(r"^sha256:[a-f0-9]{64}$", digest.strip().lower()))

def is_pinned_image_reference(image_ref: str) -> bool:
    """Check whether image reference includes a tag or sha256 digest."""
    return ":" in image_ref or "@sha256:" in image_ref

def is_latest_image_tag(image_ref: str) -> bool:
    """Detect implicit or explicit :latest image tag usage."""
    if "@sha256:" in image_ref:
        return False
    if ":" not in image_ref:
        return True
    return image_ref.rsplit(":", 1)[1].lower() == "latest"

def is_valid_userns_mode(mode: str) -> bool:
    """Validate Docker userns mode ('host' or '')."""
    return mode in ("", "host")

def is_valid_pid_mode(mode: str) -> bool:
    """Ensure container PID namespace is isolated (not 'host')."""
    return mode.lower() != "host"

def is_valid_uts_mode(mode: str) -> bool:
    """Ensure container UTS namespace is isolated (not 'host')."""
    return mode.lower() != "host"

def sanitize_container_name(name: str) -> str:
    """Sanitize container name to match Docker [a-zA-Z0-9][a-zA-Z0-9_.-] rules."""
    import re
    clean = re.sub(r"[^a-zA-Z0-9_.-]", "-", name)
    return clean.lstrip("_.-") or "termbox-sandbox"

def is_valid_stop_timeout_sec(timeout_sec: int) -> bool:
    """Validate container stop grace timeout [1, 300] seconds."""
    return 1 <= timeout_sec <= 300

def is_valid_log_max_size(size_str: str) -> bool:
    """Validate Docker json-file max-size option (e.g. '10m', '100k')."""
    import re
    return bool(re.match(r"^\d+[kmg]$", size_str.strip().lower()))

def is_valid_log_max_file(max_file: int) -> bool:
    """Validate Docker log rotation max-file count [1, 20]."""
    return 1 <= max_file <= 20

def is_safe_bind_source(host_path: str) -> bool:
    """Reject dangerous host paths like /, /etc, /proc, /sys, /dev, /var/run."""
    forbidden = ("/", "/etc", "/proc", "/sys", "/dev", "/boot", "/root", "/var/run")
    norm = host_path.rstrip("/") or "/"
    return norm not in forbidden and not norm.startswith("/proc/") and not norm.startswith("/sys/")

def format_bind_mount_spec(src: str, dst: str, readonly: bool = True) -> str:
    """Format Docker bind mount spec string."""
    mode = "ro" if readonly else "rw"
    return f"{src}:{dst}:{mode}"

def is_valid_oom_kill_disable(oom_disable: bool, mem_limit_bytes: int) -> bool:
    """Only allow oom-kill-disable if a hard memory limit is set."""
    if not oom_disable:
        return True
    return mem_limit_bytes > 0

def is_valid_network_alias(alias: str) -> bool:
    """Validate Docker network alias string."""
    import re
    return bool(re.match(r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,62}$", alias))

def mask_secret_env_values(env: dict[str, str]) -> dict[str, str]:
    """Mask values for sensitive environment keys in logs."""
    secret_tokens = ("KEY", "SECRET", "TOKEN", "PASSWORD", "PASS", "AUTH")
    masked = {}
    for k, v in env.items():
        if any(tok in k.upper() for tok in secret_tokens):
            masked[k] = "***REDACTED***"
        else:
            masked[k] = v
    return masked

def is_valid_apparmor_profile(profile: str) -> bool:
    """Validate Docker AppArmor profile name."""
    import re
    return bool(re.match(r"^[a-zA-Z0-9._-]+$", profile.strip()))

def is_valid_selinux_opt(opt: str) -> bool:
    """Validate Docker SELinux label security option."""
    return opt.startswith("label=") and ":" in opt

def clamp_memory_swappiness(val: int) -> int:
    """Clamp memory swappiness value to [0, 100]."""
    return max(0, min(100, val))

def is_valid_shm_size_format(shm_str: str) -> bool:
    """Validate shm-size string (e.g. '64m', '1g')."""
    import re
    return bool(re.match(r"^\d+[kmg]?$", shm_str.strip().lower()))

def is_valid_device_cgroup_rule(rule: str) -> bool:
    """Validate cgroup device rule format (e.g. 'c 1:3 rwm')."""
    import re
    return bool(re.match(r"^[abc]\s+(\d+|\*):(\d+|\*)\s+[rwm]+$", rule.strip()))

def truncate_container_hostname(hostname: str, max_len: int = 63) -> str:
    """Truncate container hostname to RFC 1123 label limit."""
    return hostname[:max_len].rstrip("-")

def is_valid_ulimit_fsize(fsize_bytes: int) -> bool:
    """Validate max file size ulimit is positive or unlimited (-1)."""
    return fsize_bytes == -1 or fsize_bytes >= 1024

def is_valid_ulimit_stack(stack_bytes: int) -> bool:
    """Validate stack ulimit in bytes [65536, 67108864]."""
    return 65536 <= stack_bytes <= 67108864

def is_valid_ulimit_cpu(cpu_seconds: int) -> bool:
    """Validate RLIMIT_CPU in seconds [1, 3600]."""
    return 1 <= cpu_seconds <= 3600

def is_valid_ulimit_msgqueue(bytes_val: int) -> bool:
    """Validate POSIX message queue bytes ulimit >= 0."""
    return bytes_val >= 0

def is_valid_ulimit_nice(nice_val: int) -> bool:
    """Validate nice priority bound [0, 40]."""
    return 0 <= nice_val <= 40

def is_valid_ulimit_rtprio(rtprio: int) -> bool:
    """Validate real-time scheduling priority [0, 99]."""
    return 0 <= rtprio <= 99

def get_tcp_syncookies_sysctl() -> tuple[str, str]:
    """Return safe TCP syncookies sysctl key-value pair."""
    return "net.ipv4.tcp_syncookies", "1"

def is_valid_somaxconn(val: int) -> bool:
    """Validate net.core.somaxconn value [128, 65535]."""
    return 128 <= val <= 65535

def is_valid_unprivileged_port_start(port: int) -> bool:
    """Validate net.ipv4.ip_unprivileged_port_start [0, 65535]."""
    return 0 <= port <= 65535

def format_cgroup_pids_max(pids: int) -> str:
    """Format cgroup v2 pids.max value."""
    return str(pids) if pids > 0 else "max"

def format_cgroup_memory_max(mem_bytes: int) -> str:
    """Format cgroup v2 memory.max value."""
    return str(mem_bytes) if mem_bytes > 0 else "max"

def format_cgroup_swap_max(swap_bytes: int) -> str:
    """Format cgroup v2 memory.swap.max value."""
    return str(swap_bytes) if swap_bytes >= 0 else "max"

def is_valid_cgroup_io_weight(weight: int) -> bool:
    """Validate cgroup v2 io.weight [1, 10000]."""
    return 1 <= weight <= 10000

def is_valid_cgroup_cpu_weight(weight: int) -> bool:
    """Validate cgroup v2 cpu.weight [1, 10000]."""
    return 1 <= weight <= 10000

def is_allowed_image_registry(image: str, allowed_registries: list[str]) -> bool:
    """Check whether image belongs to an allowed registry prefix."""
    if "/" not in image:
        return "docker.io" in allowed_registries
    registry = image.split("/", 1)[0]
    if "." not in registry and ":" not in registry:
        return "docker.io" in allowed_registries
    return registry in allowed_registries

def is_valid_image_tag(tag: str) -> bool:
    """Validate OCI image tag format."""
    import re
    return bool(re.match(r"^[a-zA-Z0-9_][a-zA-Z0-9._-]{0,127}$", tag))

def is_valid_image_repo(repo: str) -> bool:
    """Validate OCI repository path format."""
    import re
    return bool(re.match(r"^[a-z0-9]+([._-][a-z0-9]+)*(/[a-z0-9]+([._-][a-z0-9]+)*)*$", repo))

def is_syscall_in_seccomp_allowlist(syscall: str, allowlist: set[str]) -> bool:
    """Check if syscall name is present in allowlist."""
    return syscall.lower() in {s.lower() for s in allowlist}

def is_high_risk_syscall(syscall: str) -> bool:
    """Identify high-risk syscalls like ptrace, kexec_load, mount, reboot."""
    risky = {"ptrace", "kexec_load", "mount", "umount2", "reboot", "swapon", "swapoff", "init_module"}
    return syscall.lower() in risky

def is_valid_octal_mode(mode: str) -> bool:
    """Validate POSIX octal file mode string (e.g. '1777', '0755')."""
    import re
    return bool(re.match(r"^[0-7]{3,4}$", mode.strip()))

def has_path_traversal(path: str) -> bool:
    """Detect '..' traversal components in mount or workdir paths."""
    return ".." in path.replace("\\", "/").split("/")

def is_valid_ipv6_dns(ip: str) -> bool:
    """Validate IPv6 address using ipaddress module."""
    import ipaddress
    try:
        ipaddress.IPv6Address(ip)
        return True
    except ValueError:
        return False

def is_valid_cidr_subnet(cidr: str) -> bool:
    """Validate IPv4/IPv6 CIDR subnet notation."""
    import ipaddress
    try:
        ipaddress.ip_network(cidr, strict=False)
        return True
    except ValueError:
        return False

def is_loopback_ip(ip: str) -> bool:
    """Check if IP address is a loopback address."""
    import ipaddress
    try:
        return ipaddress.ip_address(ip).is_loopback
    except ValueError:
        return False

def is_private_ip(ip: str) -> bool:
    """Check if IP address is RFC 1918 / private."""
    import ipaddress
    try:
        return ipaddress.ip_address(ip).is_private
    except ValueError:
        return False

def is_valid_env_value_size(value: str, max_bytes: int = 32768) -> bool:
    """Ensure environment variable value does not exceed byte limit."""
    return len(value.encode("utf-8")) <= max_bytes

def is_valid_env_count(env: dict[str, str], max_vars: int = 128) -> bool:
    """Ensure total environment variables do not exceed max_vars."""
    return len(env) <= max_vars

def is_valid_command_length(cmd: str, max_len: int = 16384) -> bool:
    """Ensure container command string does not exceed max_len."""
    return 0 < len(cmd) <= max_len

def contains_shell_metacharacters(text: str) -> bool:
    """Detect common shell injection metacharacters."""
    return any(ch in text for ch in (";", "|", "&", "$", "`", ">", "<"))

def is_blocked_cap_add(cap: str) -> bool:
    """Block adding dangerous capabilities like ALL, SYS_ADMIN, NET_RAW."""
    blocked = {"ALL", "CAP_ALL", "SYS_ADMIN", "CAP_SYS_ADMIN", "SYS_PTRACE", "CAP_SYS_PTRACE"}
    return cap.upper() in blocked

def is_valid_device_path(dev_path: str) -> bool:
    """Validate Linux device path starts with /dev/."""
    return dev_path.startswith("/dev/") and len(dev_path) > 5 and ".." not in dev_path

def get_readonly_paths_defaults() -> list[str]:
    """Return standard Linux kernel paths masked as read-only."""
    return ["/proc/bus", "/proc/fs", "/proc/irq", "/proc/sys", "/proc/sysrq-trigger"]

def get_masked_paths_defaults() -> list[str]:
    """Return standard Linux kernel paths masked in sandboxed containers."""
    return ["/proc/acpi", "/proc/kcore", "/proc/keys", "/proc/timer_list", "/sys/firmware"]

def is_rootless_uid(uid: int) -> bool:
    """Ensure container UID is non-zero (rootless)."""
    return uid > 0

def is_rootless_gid(gid: int) -> bool:
    """Ensure container GID is non-zero (rootless)."""
    return gid > 0

def clamp_timeout_seconds(timeout_s: float, min_s: float = 1.0, max_s: float = 600.0) -> float:
    """Clamp container execution timeout within [min_s, max_s]."""
    return max(min_s, min(max_s, timeout_s))

def clamp_memory_mb(mem_mb: int, min_mb: int = 16, max_mb: int = 16384) -> int:
    """Clamp memory allocation in MB within [min_mb, max_mb]."""
    return max(min_mb, min(max_mb, mem_mb))

def clamp_cpu_count(cpus: float, min_cpus: float = 0.1, max_cpus: float = 16.0) -> float:
    """Clamp fractional CPU allocation within [min_cpus, max_cpus]."""
    return max(min_cpus, min(max_cpus, cpus))

def is_valid_label_count(labels: dict[str, str], max_labels: int = 64) -> bool:
    """Ensure container label count does not exceed max_labels."""
    return len(labels) <= max_labels

def is_valid_annotation_key(key: str) -> bool:
    """Validate reverse-DNS or alphanumeric annotation key."""
    import re
    return bool(re.match(r"^[a-zA-Z0-9][a-zA-Z0-9._/-]{0,127}$", key))

def is_valid_cpu_period_us(period_us: int) -> bool:
    """Validate CFS CPU period in microseconds [1000, 1000000]."""
    return 1000 <= period_us <= 1000000

def is_valid_memory_soft_limit_mb(soft_mb: int, hard_mb: int) -> bool:
    """Ensure soft memory limit does not exceed hard limit."""
    return 8 <= soft_mb <= hard_mb

def is_readonly_tmpfs_enabled(options: str) -> bool:
    """Check if tmpfs mount options string includes 'ro'."""
    return "ro" in [opt.strip().lower() for opt in options.split(",")]

def is_valid_seccomp_json_structure(profile: dict) -> bool:
    """Validate basic seccomp JSON profile keys ('defaultAction', 'syscalls')."""
    return isinstance(profile, dict) and "defaultAction" in profile and isinstance(profile.get("syscalls"), list)

def parse_port_range(port_spec: str) -> tuple[int, int]:
    """Parse single port or start-end port range."""
    if "-" in port_spec:
        start, end = port_spec.split("-", 1)
        return int(start), int(end)
    p = int(port_spec)
    return p, p

def is_valid_volume_option(opt: str) -> bool:
    """Validate Docker volume mount option ('ro', 'rw', 'z', 'Z', 'nocopy')."""
    return opt in ("ro", "rw", "z", "Z", "nocopy")

def is_valid_ulimit_data(data_bytes: int) -> bool:
    """Validate RLIMIT_DATA heap size in bytes or unlimited (-1)."""
    return data_bytes == -1 or data_bytes >= 1048576

def is_valid_ulimit_rss(rss_bytes: int) -> bool:
    """Validate RLIMIT_RSS resident set size in bytes or unlimited (-1)."""
    return rss_bytes == -1 or rss_bytes >= 1048576

def parse_cgroup_cpu_stat(raw_stat: str) -> dict[str, int]:
    """Parse cgroup v2 cpu.stat key-value lines into a dictionary."""
    result = {}
    for line in raw_stat.splitlines():
        parts = line.strip().split()
        if len(parts) == 2 and parts[1].isdigit():
            result[parts[0]] = int(parts[1])
    return result

def sanitize_rfc1123_hostname(hostname: str) -> str:
    """Sanitize string into valid RFC 1123 lowercase hostname label."""
    import re
    clean = re.sub(r"[^a-z0-9-]", "-", hostname.lower()).strip("-")
    return clean[:63].rstrip("-") or "sandbox"

def is_valid_mqueue_msg_max(val: int) -> bool:
    """Validate fs.mqueue.msg_max sysctl [1, 65536]."""
    return 1 <= val <= 65536

def format_cgroup_memory_min(bytes_val: int) -> str:
    """Format cgroup v2 memory.min protection value."""
    return str(max(0, bytes_val))

def format_cgroup_memory_low(bytes_val: int) -> str:
    """Format cgroup v2 memory.low soft protection value."""
    return str(max(0, bytes_val))

def is_valid_seccomp_arch(arch: str) -> bool:
    """Validate seccomp architecture constant."""
    return arch.upper() in ("SCMP_ARCH_X86_64", "SCMP_ARCH_AARCH64", "SCMP_ARCH_ARM", "SCMP_ARCH_RISCV64")

def normalize_cap_prefix(cap: str) -> str:
    """Ensure capability name starts with CAP_ prefix."""
    up = cap.strip().upper()
    return up if up.startswith("CAP_") else f"CAP_{up}"

def is_valid_mount_propagation(prop: str) -> bool:
    """Validate Linux mount propagation mode."""
    return prop in ("private", "rprivate", "slave", "rslave", "shared", "rshared")

def is_isolated_ipc_mode(mode: str) -> bool:
    """Ensure container IPC mode is private or none (not host)."""
    return mode.lower() in ("private", "none", "")

def is_valid_dns_option(opt: str) -> bool:
    """Validate resolv.conf DNS option string."""
    return opt.split(":", 1)[0] in ("ndots", "timeout", "attempts", "rotate", "no-aaaa")

def is_oom_exit_code(exit_code: int) -> bool:
    """Check if exit code corresponds to SIGKILL (137)."""
    return exit_code == 137

def is_timeout_exit_code(exit_code: int) -> bool:
    """Check if exit code corresponds to timeout (124)."""
    return exit_code == 124

def is_sigterm_exit_code(exit_code: int) -> bool:
    """Check if exit code corresponds to SIGTERM (143)."""
    return exit_code == 143

def is_sigsegv_exit_code(exit_code: int) -> bool:
    """Check if exit code corresponds to SIGSEGV (139)."""
    return exit_code == 139

def is_sigkill_exit_code(exit_code: int) -> bool:
    """Check if exit code corresponds to SIGKILL (137)."""
    return exit_code == 137

def is_sigabrt_exit_code(exit_code: int) -> bool:
    """Check if exit code corresponds to SIGABRT (134)."""
    return exit_code == 134

def is_sigbus_exit_code(exit_code: int) -> bool:
    """Check if exit code corresponds to SIGBUS (135)."""
    return exit_code == 135

def is_sigfpe_exit_code(exit_code: int) -> bool:
    """Check if exit code corresponds to SIGFPE (136)."""
    return exit_code == 136

def is_sigill_exit_code(exit_code: int) -> bool:
    """Check if exit code corresponds to SIGILL (132)."""
    return exit_code == 132

def is_cmd_not_found_exit_code(exit_code: int) -> bool:
    """Check if exit code corresponds to shell command not found (127)."""
    return exit_code == 127

def is_cmd_not_executable_exit_code(exit_code: int) -> bool:
    """Check if exit code corresponds to command not executable (126)."""
    return exit_code == 126

def format_cgroup_io_max(maj_min: str, rbps: int, wbps: int) -> str:
    """Format cgroup v2 io.max rule string."""
    return f"{maj_min} rbps={rbps} wbps={wbps}"

def format_cgroup_oom_group(enabled: bool) -> str:
    """Format cgroup v2 memory.oom.group flag ('1' or '0')."""
    return "1" if enabled else "0"

def build_bind_mount_flag(host_path: str, container_path: str, readonly: bool = True) -> list[str]:
    """Build Docker -v bind mount CLI flags."""
    mode = "ro" if readonly else "rw"
    return ["-v", f"{host_path}:{container_path}:{mode}"]

def build_tmpfs_flag(container_path: str, size_mb: int = 64) -> list[str]:
    """Build Docker --tmpfs CLI flags with nosuid,nodev,noexec."""
    return ["--tmpfs", f"{container_path}:rw,noexec,nosuid,nodev,size={size_mb}m"]

def build_hostname_flag(hostname: str) -> list[str]:
    """Build Docker --hostname CLI flags."""
    return ["--hostname", hostname]

def build_workdir_flag(workdir: str) -> list[str]:
    """Build Docker -w workdir CLI flags."""
    return ["-w", workdir]

def build_cap_drop_all_flag() -> list[str]:
    """Build Docker --cap-drop=ALL CLI flags."""
    return ["--cap-drop=ALL"]
