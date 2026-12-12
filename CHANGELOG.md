
## [0.3.0] - Enterprise Sandboxing & Multi-Language Milestone

### Added
- 20+ Multi-language benchmark presets (TypeScript, C#, Kotlin, Elixir, Scala, Swift, Rego OPA).
- CLI companion utilities: timeline, metrics, integrity, percentiles, export formatters.
- Interactive Gantt timeline visualization and theme customization.
- Strict container security options: tmpfs mounts, zero-swap limits, seccomp profiles.


## [0.2.0] - Extensibility & Observability Milestone

### Added
- System telemetry and host load average recording.
- Real-time run differential analysis and unified diff generation.
- Chat webhook notifications for Slack and Discord.
- SonarQube XML and TAP v13 test export formatters.
- Enhanced CLI commands: `stats`, `top`, `prune`, `logs`, `diff`, `search`.
- Configurable tmpfs mounts and Linux capabilities dropping.

# Changelog

## [0.1.0] - Production Release

### Added
- Sandboxed Docker task runner with memory, CPU, PID, and network isolation.
- Deterministic failure mode classifier for OOM, timeouts, assertions, and runtime errors.
- Persistent SQLite storage with full replay lineage trees.
- Interactive dark-mode dashboard with benchmark presets and real-time inspector.
- Multi-language benchmark templates catalog.
- CLI interface (`termbox`) with health, list, inspect, run, and replay commands.
- Export formats: SARIF v2.1.0, JUnit XML, CSV, and Markdown.

## [0.4.0] - 2026-11-24
### Added
- AppArmor and Seccomp security profiles with read-only rootfs validation.
- SWE-bench and security benchmark templates (Django, Flask, SQLi, ReDoS).
- OpenTelemetry span schemas and W3C traceparent context injection.
- Multi-format CI test reporters: GitHub Step Summary, GitLab JUnit, SARIF v2.1.0, Cobertura, LCOV.
- SQLite query optimization pragmas, log compression, and schema migrations.

## [0.5.0] - 2026-11-25
### Added
- Extended runtime diagnostics for Ruby, PHP fatal errors, Rust panic backtraces, and Go deadlocks.
- Benchmark templates for Ruby RSpec, Go CPU profiling, and Rust Cargo clippy.
- Bazel test.xml and CTRF standard test report format exporters.
- Daily run aggregation statistics and `/stats/daily` endpoint.
- CI/CD agent evaluation harness integration guide.

## [0.6.0] - 2026-11-26
### Added
- Strict network seccomp profiles and container PID/IPC namespace isolation flags.
- Extended error diagnostics for Haskell, OCaml, Zig, and AddressSanitizer (ASan).
- Functional & systems language benchmark templates (Haskell Cabal, OCaml Dune, Zig test).
- Allure 2.x test report exporter and memory page faults telemetry metrics.
- AddressSanitizer debugging guide in docs.

## [0.7.0] - 2026-11-27
### Added
- Cgroups v2 controllers (memory.high, cpu.weight, io.weight) and tier presets (LOW, STANDARD, HIGH, EVAL).
- Multi-language error classification for Perl, R, Julia, Scala, Kotlin, Swift, Dart, Lua, Elixir, and Clojure.
- Web framework & security benchmark presets (Express, NestJS, Actix-web, CORS, JWT, Alembic, Prisma).
- Enterprise CI/CD exporters for CircleCI, Azure DevOps, Bitbucket Pipelines, and SVG Status Badges.
- SQLite exit codes distribution, average duration analytics, and WAL checkpoint endpoints.

## [0.8.0] - 2026-11-27
### Added
- Extended container configuration: custom DNS servers, DNS search domains, extra /etc/hosts entries.
- Runtime classifiers for Erlang, Common Lisp, F#, Groovy, Ada, D, Nim, Crystal, V, Valgrind, and Fortran.
- Evaluation benchmark presets for Common Lisp, Rebar3, Spock, GNAT, Dub, Nimble, OpenAPI, Terraform, and Ansible.
- TAP 14 output generator and HMAC-SHA256 webhook signatures.
- Memory page reclamation and network bandwidth telemetry metrics.

## [0.9.0] - 2026-11-27
### Added
- Advanced OOM killer score adjustment (`oom_score_adj`) and CPU shares weighting.
- Runtime diagnostics for Racket, Scheme, FreePascal, COBOL, GAS Assembler, LLVM crashes, and Strace errors.
- Data science & OLAP benchmark templates: DuckDB, Polars, PyArrow, Fastparquet, Wasmtime.
- Standard deviation and Median Absolute Deviation (MAD) duration analytics.
- Jenkins JUnit and Travis CI folding log export integrations.

## [1.0.0] - 2026-11-27
### Added
- Production-grade multi-tenant container isolation and cgroups v2 resource quotas.
- Extensive language diagnostics covering 20+ programming languages and fatal signals.
- 50+ benchmark templates for web, systems, database, AI/ML, and security evaluation.
- Enterprise CI/CD reporting formats (GitHub Summary, GitLab, CircleCI, Azure DevOps, Allure, TAP 14, Jenkins).
- Distributed telemetry, SLA latency percentiles, and SQLite high-performance WAL optimizations.

## [1.1.0] - 2026-11-28
### Added
- Extended language templates for Zig, Deno, Bun, and OCaml.
- Slack Block Kit and Discord Webhook alert exporters.
- Telemetry TPS, latency jitter, and EMA trackers.
- Ulimits parsing and security hardening validators.

## [1.2.0] - 2026-11-29
### Added
- Added language runner presets for Ruby (RSpec), PHP (PHPUnit), Elixir (ExUnit), Lua (Busted), Dart, and Swift.
- Added telemetry IQR and variance analysis.
- Added stop signal validators and CFS period normalizer.

## [1.2.1] - 2026-11-30
### Added
- Added Zig compiler error and Rust E0506 borrow checker detectors.
- Added telemetry distribution skewness calculator.
- Added query_runs_by_exit_code storage function.

## [1.3.0] - 2026-12-01
### Added
- Added linter templates (mypy, ruff, black, go vet, clippy).
- Added Python, Go panic, and Node.js rejection error detectors.
- Added Buildkite annotation and GitLab Code Quality JSON exporters.
- Added latency distribution endpoint (p50, CV, kurtosis) and slowest/fastest storage queries.

## [1.3.1] - 2026-12-02
### Added
- Added CPU quota, read-only mount path, and env blocklist security validators.
- Added ZeroDivisionError, FileNotFoundError, Java NPE, and segfault detectors.
- Added Bandit and Flake8 templates, plain text report exporter, p90 metric, and total runs query.

## [1.4.0] - 2026-12-03
### Added
- Added p95, p99, harmonic mean telemetry calculators and `/stats/percentiles` endpoint.
- Added linter templates for isort, pylint, eslint, prettier, tsc, and rustfmt.
- Added Python, Java OOM, Node.js, and Rust thread panic classifiers.
- Added memory limit parser, nano CPU validator, and sysctl validators.

## [1.5.0] - 2026-12-04
### Added
- Added cgroup v2 cpu.max/memory.high formatters and MAC/port/UID/log-driver validators.
- Added Python, Java, Go, Node.js, and Docker pull error classifiers.
- Added templates for coverage.py, tox, poetry, npm-audit, pnpm, golangci-lint, cargo-audit, maven, rubocop, and phpstan.
- Added `/stats/sla-compliance` and `/stats/images` endpoints and CLI subcommands.

## [1.6.0] - 2026-12-05
### Added
- Added 25 container security validators (cpuset, blkio, capabilities, image digest pinning, secret masking).
- Added 25 runtime/infra failure classifiers (Python OS/IO/Unicode, Java, Go, Node, Rust, C++, SQL, DNS, ENOSPC).
- Added 27 benchmark, SAST, and linter templates (Semgrep, Trivy, Gitleaks, Miri, Clang-Tidy, CMake).
- Added Mattermost, MS Teams, Opsgenie, GitLab/Azure CI exporters, Apdex/histogram telemetry, and 5 new API/CLI endpoints.

## [1.7.0] - 2026-12-06
### Added
- Added AppArmor, SELinux, shm-size, and device cgroup rule security validators.
- Added BrokenPipeError, IsADirectoryError, Rust slice bounds, Go deadline, and Node heap OOM detectors.
- Added templates for Hypothesis fuzzing, Python doctest, tsx, go-bench-allocs, and clippy pedantic.
- Added `GET /runs/{run_id}/children` lineage endpoint, p10/IQM telemetry, and Render/Linear/Jira exporters.

## [1.8.0] - 2026-12-09
### Added
- Added 40 container security validators (ulimits, cgroups v2, registry allowlist, IPv6/CIDR, clamps).
- Added 41 failure classifiers (Python, SQLAlchemy, HTTP 4xx/5xx, TLS, Docker, Git, npm/pip/Cargo, Go/TS/Java/POSIX).
- Added 42 benchmark, linter, SAST, and IaC templates.
- Added 39 observability/CI exporters (CloudWatch EMF, Loki, Splunk, InfluxDB, StatsD, Teams/PR comments).
- Added 25 telemetry metrics, 25 SQLite analytics queries, 10 API endpoints, and 10 CLI subcommands.

## [1.9.0] - 2026-12-10
### Added
- Added CPU period, memory soft limit, ulimit data/rss, and cgroup cpu.stat helpers.
- Added Python, Java, Go, and Rust E0499/E0505 error detectors.
- Added Raygun, Bugsnag, Rollbar, and Prometheus counter exporters.
- Added `/stats/stderr-runs` and `/stats/extended-percentiles` API endpoints and CLI subcommands.

## [2.0.0] - 2026-12-11
### Added
- Added cgroup v2 memory.min/low, seccomp arch, mount propagation, and exit code helpers.
- Added Python, Java, Go, Rust E0596/E0308, Node.js, and POSIX EPIPE classifiers.
- Added 12 profiling, SBOM, and security templates (Scalene, Memray, Flamegraph, Syft, Grype, TruffleHog).
- Added CycloneDX, SPDX, OTLP, CloudEvents v1.0 exporters, winsorized mean, tail ratio, and 3 API/CLI endpoints.

## [2.1.0] - 2026-12-12
### Added
- Added POSIX exit code checks, cgroup io.max/oom.group, and Docker CLI flag builders.
- Added Python, Java, Go channel, Rust E0425/E0433, Node.js, and ETIMEDOUT classifiers.
- Added 14 linter/infra templates (revive, rust-msrv, hadolint, kubeval, sqlcheck).
- Added SARIF driver, JUnit tags, Markdown helpers, quartile dispersion, and 4 API/CLI endpoints.
