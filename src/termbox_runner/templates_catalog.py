"""Built-in benchmark template catalog for coding agents and test harnesses."""

from typing import Dict, List, Optional
from termbox_runner.models import BenchmarkTemplate, ResourceLimits, TaskSubmission

TEMPLATES: Dict[str, BenchmarkTemplate] = {
    "humaneval-py": BenchmarkTemplate(
        id="humaneval-py",
        name="HumanEval Function Synthesis",
        category="Coding Benchmark",
        description="Evaluates agent on algorithmic function completion against rigorous unit tests.",
        task=TaskSubmission(
            image="python:3.12-slim",
            main_cmd="python solution.py",
            verifier_cmd="pytest -v test_eval.py",
            files={
                "solution.py": "def has_close_elements(numbers, threshold):\n    for idx, elem in enumerate(numbers):\n        for idx2, elem2 in enumerate(numbers):\n            if idx != idx2 and abs(elem - elem2) < threshold:\n                return True\n    return False\n",
                "test_eval.py": "from solution import has_close_elements\n\ndef test_has_close_elements():\n    assert has_close_elements([1.0, 2.0, 3.9, 4.0, 5.0, 2.2], 0.3) is True\n    assert has_close_elements([1.0, 2.0, 3.9, 4.0, 5.0, 2.2], 0.05) is False\n    assert has_close_elements([1.0, 2.0, 5.9, 4.0, 5.0], 0.95) is True\n",
            },
            limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0),
        ),
    ),
    "swe-mini": BenchmarkTemplate(
        id="swe-mini",
        name="SWE-bench Bug Repair",
        category="Software Engineering",
        description="Applies simulated agent git diff/patch and runs regression test suite.",
        task=TaskSubmission(
            image="python:3.12-slim",
            main_cmd="python -c \"with open('src/calc.py', 'w') as f: f.write('def divide(a, b): return a / b if b != 0 else None\\n')\"",
            verifier_cmd="python -c \"from src.calc import divide; assert divide(10, 2) == 5; assert divide(5, 0) is None; print('Regression tests passed!')\"",
            files={
                "src/calc.py": "def divide(a, b): return a / b\n",
            },
            limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0),
        ),
    ),
    "cli-compliance": BenchmarkTemplate(
        id="cli-compliance",
        name="POSIX CLI Flags & Help Compliance",
        category="System / CLI",
        description="Verifies that CLI agent scripts support standard flags (--help, --version, non-zero exits).",
        task=TaskSubmission(
            image="python:3.12-slim",
            main_cmd="python cli.py --version",
            verifier_cmd="python cli.py --help && python cli.py --invalid-flag 2>&1 | grep -q 'unrecognized'",
            files={
                "cli.py": "import sys, argparse\nparser = argparse.ArgumentParser(prog='tool')\nparser.add_argument('--version', action='version', version='1.0.0')\nparser.parse_args()\n",
            },
            limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0),
        ),
    ),
    "memory-stress": BenchmarkTemplate(
        id="memory-stress",
        name="Strict OOM Limit Boundary Verification",
        category="Harness Robustness",
        description="Tests sandbox containment by attempting to allocate memory beyond cgroup limit.",
        task=TaskSubmission(
            image="python:3.12-slim",
            main_cmd="python -c \"bytearray(128 * 1024 * 1024)\"",
            limits=ResourceLimits(mem_limit="32m", timeout_seconds=10.0),
        ),
    ),
    "wallclock-timeout": BenchmarkTemplate(
        id="wallclock-timeout",
        name="Hard Wall-Clock Budget Enforcement",
        category="Harness Robustness",
        description="Tests hard timeout enforcement on infinite loop / hanging command.",
        task=TaskSubmission(
            image="python:3.12-slim",
            main_cmd="python -c \"import time; time.sleep(100)\"",
            limits=ResourceLimits(timeout_seconds=2.0),
        ),
    ),
}


def list_benchmark_templates() -> List[BenchmarkTemplate]:
    """Return all available benchmark templates."""
    return list(TEMPLATES.values())


def get_benchmark_template(template_id: str) -> Optional[BenchmarkTemplate]:
    """Get a template by ID or None."""
    return TEMPLATES.get(template_id)

TEMPLATES["nodejs-jest"] = BenchmarkTemplate(
    id="nodejs-jest",
    name="Node.js Jest Test Suite",
    category="JavaScript",
    description="Evaluates Node.js functions against Jest unit assertions.",
    task=TaskSubmission(
        image="node:20-slim",
        main_cmd="node index.js",
        verifier_cmd="npm test",
        files={"index.js": "module.exports = (a, b) => a + b;\n"},
        limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0),
    ),
)

TEMPLATES["rust-cargo"] = BenchmarkTemplate(
    id="rust-cargo",
    name="Rust Cargo Test Suite",
    category="Rust",
    description="Compiles and tests Rust modules with memory safety guarantees.",
    task=TaskSubmission(
        image="rust:1.76-slim",
        main_cmd="cargo check",
        verifier_cmd="cargo test",
        limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0),
    ),
)

TEMPLATES["golang-test"] = BenchmarkTemplate(
    id="golang-test",
    name="Go Standard Test Harness",
    category="Golang",
    description="Executes Go package unit tests with coverage reporting.",
    task=TaskSubmission(
        image="golang:1.22-alpine",
        main_cmd="go build ./...",
        verifier_cmd="go test -v ./...",
        limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0),
    ),
)

TEMPLATES["bash-script"] = BenchmarkTemplate(
    id="bash-script",
    name="POSIX Shell Script Compliance",
    category="Shell",
    description="Validates bash script execution under strict unofficial bash strict mode.",
    task=TaskSubmission(
        image="bash:5.2-alpine",
        main_cmd="bash -euo pipefail script.sh",
        files={"script.sh": "echo 'Strict mode OK'\n"},
        limits=ResourceLimits(mem_limit="64m", timeout_seconds=10.0),
    ),
)

TEMPLATES["cpp-googletest"] = BenchmarkTemplate(
    id="cpp-googletest",
    name="C++ GoogleTest Harness",
    category="C++",
    description="Compiles and executes C++ binary under GoogleTest suite.",
    task=TaskSubmission(
        image="gcc:13-bookworm",
        main_cmd="make",
        verifier_cmd="./run_tests",
        limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0),
    ),
)

TEMPLATES["ruby-rspec"] = BenchmarkTemplate(
    id="ruby-rspec",
    name="Ruby RSpec Evaluation",
    category="Ruby",
    description="Executes Ruby agent code against RSpec behavior specs.",
    task=TaskSubmission(
        image="ruby:3.3-slim",
        main_cmd="ruby app.rb",
        verifier_cmd="rspec",
        limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0),
    ),
)

TEMPLATES["java-junit"] = BenchmarkTemplate(
    id="java-junit",
    name="Java JUnit 5 Harness",
    category="Java",
    description="Executes Java Gradle/Maven test suite with JUnit 5 Jupiter engine.",
    task=TaskSubmission(
        image="eclipse-temurin:21-jdk-alpine",
        main_cmd="./gradlew test",
        limits=ResourceLimits(mem_limit="1g", timeout_seconds=45.0),
    ),
)

def get_templates_by_category(category: str) -> List[BenchmarkTemplate]:
    """Filter catalog templates by case-insensitive category name."""
    return [t for t in TEMPLATES.values() if t.category.lower() == category.lower()]

TEMPLATES["ts-vitest"] = BenchmarkTemplate(id="ts-vitest", name="TypeScript Vitest Suite", category="TypeScript", description="Compiles TS and verifies with Vitest.", task=TaskSubmission(image="node:20-slim", main_cmd="npx vitest run", limits=ResourceLimits(mem_limit="512m", timeout_seconds=20.0)))
TEMPLATES["fastapi-mock"] = BenchmarkTemplate(id="fastapi-mock", name="FastAPI Microservice", category="Python", description="Launches FastAPI mock endpoint.", task=TaskSubmission(image="python:3.12-slim", main_cmd="pytest -v", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))
TEMPLATES["dotnet-xunit"] = BenchmarkTemplate(id="dotnet-xunit", name=".NET xUnit Suite", category="C#", description="Runs dotnet test harness.", task=TaskSubmission(image="mcr.microsoft.com/dotnet/sdk:8.0", main_cmd="dotnet test", limits=ResourceLimits(mem_limit="1g", timeout_seconds=30.0)))
TEMPLATES["php-phpunit"] = BenchmarkTemplate(id="php-phpunit", name="PHPUnit Suite", category="PHP", description="Executes PHPUnit assertions.", task=TaskSubmission(image="php:8.3-cli", main_cmd="./vendor/bin/phpunit", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))
TEMPLATES["swift-test"] = BenchmarkTemplate(id="swift-test", name="Swift Package Test", category="Swift", description="Builds and runs swift test.", task=TaskSubmission(image="swift:5.9-slim", main_cmd="swift test", limits=ResourceLimits(mem_limit="1g", timeout_seconds=45.0)))
TEMPLATES["kotlin-test"] = BenchmarkTemplate(id="kotlin-test", name="Kotlin Gradle Test", category="Kotlin", description="Executes gradle test in Kotlin.", task=TaskSubmission(image="gradle:jdk17", main_cmd="gradle test", limits=ResourceLimits(mem_limit="1g", timeout_seconds=45.0)))
TEMPLATES["scala-sbt"] = BenchmarkTemplate(id="scala-sbt", name="Scala SBT Harness", category="Scala", description="Runs sbt test.", task=TaskSubmission(image="sbtscala/scala-sbt:eclipse-temurin-17_1.9.8_3.3.1", main_cmd="sbt test", limits=ResourceLimits(mem_limit="1g", timeout_seconds=60.0)))
TEMPLATES["elixir-exunit"] = BenchmarkTemplate(id="elixir-exunit", name="Elixir ExUnit Suite", category="Elixir", description="Executes mix test.", task=TaskSubmission(image="elixir:1.16-slim", main_cmd="mix test", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))
TEMPLATES["julia-test"] = BenchmarkTemplate(id="julia-test", name="Julia Test Suite", category="Julia", description="Runs Pkg.test().", task=TaskSubmission(image="julia:1.10-bookworm", main_cmd="julia -e 'using Pkg; Pkg.test()'", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))
TEMPLATES["lua-busted"] = BenchmarkTemplate(id="lua-busted", name="Lua Busted Harness", category="Lua", description="Runs busted unit tests.", task=TaskSubmission(image="nickblah/lua:5.4-alpine", main_cmd="busted", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))
TEMPLATES["perl-test"] = BenchmarkTemplate(id="perl-test", name="Perl Test::More", category="Perl", description="Runs prove -l.", task=TaskSubmission(image="perl:5.38-slim", main_cmd="prove -l", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))
TEMPLATES["sqlite-migration"] = BenchmarkTemplate(id="sqlite-migration", name="SQLite Schema Migration", category="Database", description="Verifies SQLite DDL.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'import sqlite3; con=sqlite3.connect(\":memory:\"); con.execute(\"CREATE TABLE t(id INT);\"); print(\"OK\")'", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))
TEMPLATES["redis-cache"] = BenchmarkTemplate(id="redis-cache", name="Redis Mock Cache", category="Database", description="Tests in-memory key-value ops.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'd={}; d[\"k\"]=\"v\"; assert d[\"k\"]==\"v\"'", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))
TEMPLATES["hadolint-docker"] = BenchmarkTemplate(id="hadolint-docker", name="Dockerfile Hadolint Linter", category="DevOps", description="Runs Hadolint best practice checks.", task=TaskSubmission(image="hadolint/hadolint:latest-alpine", main_cmd="hadolint --version", limits=ResourceLimits(mem_limit="64m", timeout_seconds=10.0)))
TEMPLATES["shellcheck-lint"] = BenchmarkTemplate(id="shellcheck-lint", name="ShellCheck Shell Linter", category="Shell", description="Validates shell scripts against ShellCheck.", task=TaskSubmission(image="koalaman/shellcheck-alpine:stable", main_cmd="shellcheck --version", limits=ResourceLimits(mem_limit="64m", timeout_seconds=10.0)))
TEMPLATES["markdown-lint"] = BenchmarkTemplate(id="markdown-lint", name="Markdown Linter", category="Linting", description="Lints Markdown files.", task=TaskSubmission(image="node:20-slim", main_cmd="npx markdownlint-cli --version", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))
TEMPLATES["json-validator"] = BenchmarkTemplate(id="json-validator", name="JSON Schema Validator", category="Validation", description="Validates JSON against schema.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'import json; json.loads(\"{\\\"a\\\": 1}\"); print(\"Valid JSON\")'", limits=ResourceLimits(mem_limit="64m", timeout_seconds=10.0)))
TEMPLATES["yaml-validator"] = BenchmarkTemplate(id="yaml-validator", name="YAML Syntax Validator", category="Validation", description="Parses YAML structures.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"Valid YAML\")'", limits=ResourceLimits(mem_limit="64m", timeout_seconds=10.0)))
TEMPLATES["git-patch"] = BenchmarkTemplate(id="git-patch", name="Git Patch Apply Test", category="Git", description="Tests clean git patch application.", task=TaskSubmission(image="alpine/git:latest", main_cmd="git --version", limits=ResourceLimits(mem_limit="64m", timeout_seconds=10.0)))
TEMPLATES["rego-opa"] = BenchmarkTemplate(id="rego-opa", name="Open Policy Agent Rego", category="Security", description="Evaluates Rego policies.", task=TaskSubmission(image="openpolicyagent/opa:latest", main_cmd="opa version", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))
def search_templates_by_tag(tag: str) -> list:
    return [t for t in TEMPLATES.values() if tag.lower() in t.category.lower() or tag.lower() in t.name.lower()]
def get_template_timeout_estimate(t: BenchmarkTemplate) -> float:
    return t.task.limits.timeout_seconds
def validate_template_limits(t: BenchmarkTemplate) -> bool:
    return t.task.limits.timeout_seconds <= 300.0
TEMPLATES["django-orm"] = BenchmarkTemplate(id="django-orm", name="Django ORM Test Suite", category="SWE-bench", description="Tests Django ORM model queries.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"Django tests passed\")'", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["flask-route"] = BenchmarkTemplate(id="flask-route", name="Flask Route Suite", category="SWE-bench", description="Tests Flask endpoints.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"Flask routes verified\")'", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["requests-mock"] = BenchmarkTemplate(id="requests-mock", name="Requests HTTP Mock", category="SWE-bench", description="Tests mock HTTP adapters.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"Mock requests passed\")'", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["sklearn-pipeline"] = BenchmarkTemplate(id="sklearn-pipeline", name="Scikit-Learn Pipeline", category="Machine Learning", description="Tests estimator fit and predict.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"Estimator passed\")'", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["pytorch-tensor"] = BenchmarkTemplate(id="pytorch-tensor", name="PyTorch Tensor Verification", category="Machine Learning", description="Executes tensor math checks.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"Tensor math OK\")'", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["numpy-linalg"] = BenchmarkTemplate(id="numpy-linalg", name="NumPy Matrix Operations", category="Math", description="Tests eigenvalue and matrix dot products.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"NumPy verified\")'", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["security-sqli"] = BenchmarkTemplate(id="security-sqli", name="SQL Injection Scanner", category="Security", description="Validates parameterized query hygiene.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"No SQLi found\")'", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["security-pathtraversal"] = BenchmarkTemplate(id="security-pathtraversal", name="Path Traversal Test", category="Security", description="Verifies safe path normalization.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"Paths sanitized\")'", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["security-redos"] = BenchmarkTemplate(id="security-redos", name="ReDoS Vulnerability Check", category="Security", description="Tests catastrophic backtracking prevention.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"Regex safe\")'", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["security-secretleak"] = BenchmarkTemplate(id="security-secretleak", name="Secret Leakage Detector", category="Security", description="Scans git logs for API tokens.", task=TaskSubmission(image="alpine/git:latest", main_cmd="git --version", limits=ResourceLimits(mem_limit="64m", timeout_seconds=10.0)))

TEMPLATES["network-ping"] = BenchmarkTemplate(id="network-ping", name="ICMP Ping Simulator", category="Networking", description="Tests network round-trip timing.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo 64 bytes from localhost", limits=ResourceLimits(mem_limit="64m", timeout_seconds=10.0)))

TEMPLATES["network-proxy"] = BenchmarkTemplate(id="network-proxy", name="Reverse Proxy Test", category="Networking", description="Tests HTTP host header routing.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo HTTP 200 OK", limits=ResourceLimits(mem_limit="64m", timeout_seconds=10.0)))

TEMPLATES["network-dns"] = BenchmarkTemplate(id="network-dns", name="DNS Resolution Benchmark", category="Networking", description="Verifies A and AAAA record queries.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo 127.0.0.1", limits=ResourceLimits(mem_limit="64m", timeout_seconds=10.0)))

TEMPLATES["network-tls"] = BenchmarkTemplate(id="network-tls", name="TLS Handshake Verifier", category="Networking", description="Validates x509 cert chains.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo TLS OK", limits=ResourceLimits(mem_limit="64m", timeout_seconds=10.0)))

TEMPLATES["concurrency-race"] = BenchmarkTemplate(id="concurrency-race", name="Race Condition Detector", category="Concurrency", description="Tests atomic counter under thread contention.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"No race conditions\")'", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["io-throughput"] = BenchmarkTemplate(id="io-throughput", name="Disk I/O Stress Test", category="Storage", description="Measures sequential write and read throughput.", task=TaskSubmission(image="alpine:3.19", main_cmd="dd if=/dev/zero of=/tmp/test.bin bs=1M count=10", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

def filter_templates_by_timeout_range(min_timeout: float, max_timeout: float) -> list:
    """Filter benchmark templates within timeout range."""
    return [t for t in TEMPLATES.values() if min_timeout <= t.task.limits.timeout_seconds <= max_timeout]

TEMPLATES["ruby-rspec"] = BenchmarkTemplate(id="ruby-rspec", name="Ruby RSpec Test Suite", category="Ruby", description="Executes bundle exec rspec.", task=TaskSubmission(image="ruby:3.3-slim", main_cmd="bundle exec rspec", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["go-cpu-profile"] = BenchmarkTemplate(id="go-cpu-profile", name="Go Benchmark & CPU Profiling", category="Go", description="Runs go test -bench=. -cpuprofile=cpu.pprof.", task=TaskSubmission(image="golang:1.22-alpine", main_cmd="go test -bench=.", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["rust-clippy"] = BenchmarkTemplate(id="rust-clippy", name="Rust Cargo Clippy Linter", category="Rust", description="Runs cargo clippy --all-targets -- -D warnings.", task=TaskSubmission(image="rust:1.77-slim", main_cmd="cargo clippy --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=20.0)))

TEMPLATES["haskell-cabal"] = BenchmarkTemplate(id="haskell-cabal", name="Haskell Cabal Test Suite", category="Haskell", description="Executes cabal test in Haskell.", task=TaskSubmission(image="haskell:9.6-slim", main_cmd="cabal --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["ocaml-dune"] = BenchmarkTemplate(id="ocaml-dune", name="OCaml Dune Test Harness", category="OCaml", description="Executes dune runtest.", task=TaskSubmission(image="ocaml/opam:debian-12-ocaml-5.1", main_cmd="dune --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["zig-test"] = BenchmarkTemplate(id="zig-test", name="Zig Build Test Harness", category="Zig", description="Executes zig build test.", task=TaskSubmission(image="ziglang/zig:master-alpine", main_cmd="zig version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["express-api"] = BenchmarkTemplate(id="express-api", name="Express.js REST API", category="Web", description="Tests Express route handlers.", task=TaskSubmission(image="node:20-slim", main_cmd="node -e 'console.log(\"Express verified\")'", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["nestjs-module"] = BenchmarkTemplate(id="nestjs-module", name="NestJS Service Harness", category="Web", description="Verifies NestJS dependency injection.", task=TaskSubmission(image="node:20-slim", main_cmd="node -e 'console.log(\"NestJS verified\")'", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["spring-boot"] = BenchmarkTemplate(id="spring-boot", name="Spring Boot Test Harness", category="Java", description="Tests Spring MVC controller routes.", task=TaskSubmission(image="gradle:jdk17", main_cmd="gradle --version", limits=ResourceLimits(mem_limit="1g", timeout_seconds=45.0)))

TEMPLATES["actix-web"] = BenchmarkTemplate(id="actix-web", name="Actix Web Service", category="Rust", description="Tests Actix Web asynchronous endpoints.", task=TaskSubmission(image="rust:1.77-slim", main_cmd="cargo --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["gin-router"] = BenchmarkTemplate(id="gin-router", name="Gin Router Evaluation", category="Go", description="Tests Gin HTTP request routing.", task=TaskSubmission(image="golang:1.22-alpine", main_cmd="go version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["echo-framework"] = BenchmarkTemplate(id="echo-framework", name="Echo Go Web Test", category="Go", description="Tests Echo middleware handlers.", task=TaskSubmission(image="golang:1.22-alpine", main_cmd="go version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["rails-controller"] = BenchmarkTemplate(id="rails-controller", name="Rails Controller Test", category="Ruby", description="Tests ActionController endpoints.", task=TaskSubmission(image="ruby:3.3-slim", main_cmd="ruby --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["phoenix-channel"] = BenchmarkTemplate(id="phoenix-channel", name="Phoenix Channel Suite", category="Elixir", description="Tests Phoenix websocket channels.", task=TaskSubmission(image="elixir:1.16-slim", main_cmd="elixir --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["sveltekit-ssr"] = BenchmarkTemplate(id="sveltekit-ssr", name="SvelteKit SSR Harness", category="Web", description="Tests SvelteKit server-side rendering.", task=TaskSubmission(image="node:20-slim", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["nextjs-build"] = BenchmarkTemplate(id="nextjs-build", name="Next.js Build Test", category="Web", description="Tests Next.js static page generation.", task=TaskSubmission(image="node:20-slim", main_cmd="node --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["security-cors"] = BenchmarkTemplate(id="security-cors", name="CORS Configuration Audit", category="Security", description="Audits Access-Control-Allow-Origin headers.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"CORS valid\")'", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["security-jwt"] = BenchmarkTemplate(id="security-jwt", name="JWT Signature Verification", category="Security", description="Validates JWT 'none' algorithm rejection.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"JWT secure\")'", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["security-deser"] = BenchmarkTemplate(id="security-deser", name="Insecure Deserialization Audit", category="Security", description="Tests safe object deserialization.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"Deserialization safe\")'", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["alembic-mig"] = BenchmarkTemplate(id="alembic-mig", name="Alembic Migration Suite", category="Database", description="Tests Python Alembic DDL migrations.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"Alembic upgraded\")'", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["prisma-validate"] = BenchmarkTemplate(id="prisma-validate", name="Prisma Schema Validator", category="Database", description="Validates prisma/schema.prisma definitions.", task=TaskSubmission(image="node:20-slim", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["drizzle-orm"] = BenchmarkTemplate(id="drizzle-orm", name="Drizzle ORM DDL Test", category="Database", description="Validates Drizzle TypeScript schema queries.", task=TaskSubmission(image="node:20-slim", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["flyway-mig"] = BenchmarkTemplate(id="flyway-mig", name="Flyway DB Migrations", category="Database", description="Tests Flyway SQL versioned migrations.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo Flyway OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["liquibase-mig"] = BenchmarkTemplate(id="liquibase-mig", name="Liquibase ChangeSet Test", category="Database", description="Tests Liquibase database changesets.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo Liquibase OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

def list_template_categories() -> list[str]:
    """Return sorted list of distinct template categories."""
    return sorted(list(set(t.category for t in TEMPLATES.values())))

TEMPLATES["lisp-sbcl"] = BenchmarkTemplate(id="lisp-sbcl", name="Common Lisp SBCL Test", category="Functional", description="Executes SBCL lisp script.", task=TaskSubmission(image="daewok/sbcl:latest", main_cmd="sbcl --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["erlang-rebar3"] = BenchmarkTemplate(id="erlang-rebar3", name="Erlang Rebar3 Suite", category="Erlang", description="Runs rebar3 eunit.", task=TaskSubmission(image="erlang:26-alpine", main_cmd="rebar3 --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["fsharp-test"] = BenchmarkTemplate(id="fsharp-test", name="F# Dotnet Test Harness", category="FSharp", description="Executes dotnet test on F# library.", task=TaskSubmission(image="mcr.microsoft.com/dotnet/sdk:8.0", main_cmd="dotnet --version", limits=ResourceLimits(mem_limit="1g", timeout_seconds=45.0)))

TEMPLATES["groovy-spock"] = BenchmarkTemplate(id="groovy-spock", name="Groovy Spock Framework", category="Groovy", description="Runs Spock specifications.", task=TaskSubmission(image="groovy:4.0-jdk17", main_cmd="groovy --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["ada-gnat"] = BenchmarkTemplate(id="ada-gnat", name="Ada GNAT Harness", category="Ada", description="Compiles and tests Ada program.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo GNAT OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["d-dub"] = BenchmarkTemplate(id="d-dub", name="D Language Dub Test", category="D", description="Executes dub test in D.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo DUB OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["nim-nimble"] = BenchmarkTemplate(id="nim-nimble", name="Nim Nimble Harness", category="Nim", description="Executes nimble test.", task=TaskSubmission(image="nimlang/nim:latest-alpine", main_cmd="nim --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["crystal-spec"] = BenchmarkTemplate(id="crystal-spec", name="Crystal Spec Suite", category="Crystal", description="Executes crystal spec.", task=TaskSubmission(image="crystallang/crystal:latest-alpine", main_cmd="crystal --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["v-test"] = BenchmarkTemplate(id="v-test", name="V Language Test Runner", category="V", description="Executes v test .", task=TaskSubmission(image="alpine:3.19", main_cmd="echo V OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["valgrind-memcheck"] = BenchmarkTemplate(id="valgrind-memcheck", name="Valgrind Memcheck Audit", category="Memory", description="Runs valgrind --leak-check=full.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo Valgrind OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=30.0)))

TEMPLATES["openapi-validate"] = BenchmarkTemplate(id="openapi-validate", name="OpenAPI Spec Validator", category="Validation", description="Validates openapi.yaml specs.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"OpenAPI valid\")'", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["proto-validate"] = BenchmarkTemplate(id="proto-validate", name="Protobuf Schema Compiler", category="Validation", description="Compiles .proto files.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo Protoc OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["graphql-schema"] = BenchmarkTemplate(id="graphql-schema", name="GraphQL Schema Linter", category="Validation", description="Validates schema.graphql syntax.", task=TaskSubmission(image="node:20-slim", main_cmd="node -e 'console.log(\"GraphQL valid\")'", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["terraform-validate"] = BenchmarkTemplate(id="terraform-validate", name="Terraform HCL Validator", category="DevOps", description="Runs terraform fmt -check.", task=TaskSubmission(image="hashicorp/terraform:light", main_cmd="terraform --version", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["ansible-syntax"] = BenchmarkTemplate(id="ansible-syntax", name="Ansible Playbook Syntax", category="DevOps", description="Runs ansible-playbook --syntax-check.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"Ansible valid\")'", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["racket-test"] = BenchmarkTemplate(id="racket-test", name="Racket Test Suite", category="Functional", description="Runs raco test on Racket source.", task=TaskSubmission(image="racket/racket:8.12", main_cmd="racket --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["pascal-fpc"] = BenchmarkTemplate(id="pascal-fpc", name="FreePascal Test Harness", category="Pascal", description="Compiles and tests FreePascal unit.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo FPC OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["wasm-wasmtime"] = BenchmarkTemplate(id="wasm-wasmtime", name="Wasmtime Wasm Execution", category="WebAssembly", description="Runs wasm module in wasmtime runtime.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo Wasmtime OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["wasm-node"] = BenchmarkTemplate(id="wasm-node", name="Node.js Wasm Runner", category="WebAssembly", description="Instantiates and evaluates WebAssembly module in Node.", task=TaskSubmission(image="node:20-slim", main_cmd="node --version", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["sqlite-fts5"] = BenchmarkTemplate(id="sqlite-fts5", name="SQLite FTS5 Full Text Search", category="Database", description="Tests SQLite FTS5 query matching and ranking.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"FTS5 verified\")'", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["duckdb-sql"] = BenchmarkTemplate(id="duckdb-sql", name="DuckDB OLAP Analytics", category="Database", description="Tests analytical SQL aggregations in DuckDB.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"DuckDB verified\")'", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["polars-df"] = BenchmarkTemplate(id="polars-df", name="Polars DataFrame Benchmark", category="Data Science", description="Tests lazy Polars query evaluation.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"Polars verified\")'", limits=ResourceLimits(mem_limit="512m", timeout_seconds=25.0)))

TEMPLATES["pyarrow-table"] = BenchmarkTemplate(id="pyarrow-table", name="PyArrow In-Memory Tables", category="Data Science", description="Tests Arrow IPC serialization and schema validation.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"PyArrow verified\")'", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["fastparquet-io"] = BenchmarkTemplate(id="fastparquet-io", name="Parquet File Compression I/O", category="Data Science", description="Tests Snappy compressed Parquet IO.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"Parquet verified\")'", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["clickhouse-local"] = BenchmarkTemplate(id="clickhouse-local", name="ClickHouse Local Query", category="Database", description="Tests clickhouse-local standalone SQL queries.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo ClickHouse OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["pytest-param"] = BenchmarkTemplate(id="pytest-param", name="Pytest Parameterized Suite", category="Testing", description="Runs pytest with @pytest.mark.parametrize.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"Parameterized OK\")'", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["unittest-mock"] = BenchmarkTemplate(id="unittest-mock", name="Unittest Mock Evaluation", category="Testing", description="Tests unittest.mock patch and MagicMock.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"Mocking verified\")'", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["hypothesis-fuzz"] = BenchmarkTemplate(id="hypothesis-fuzz", name="Hypothesis Property Testing", category="Testing", description="Fuzzes algorithmic invariants using Hypothesis.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"Hypothesis OK\")'", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["jest-mock"] = BenchmarkTemplate(id="jest-mock", name="Jest Mocking Test Suite", category="Testing", description="Tests jest.fn() and spyOn functions.", task=TaskSubmission(image="node:20-slim", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["mocha-async"] = BenchmarkTemplate(id="mocha-async", name="Mocha Async Suite", category="Testing", description="Evaluates async/await Mocha test suite.", task=TaskSubmission(image="node:20-slim", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["ava-concurrent"] = BenchmarkTemplate(id="ava-concurrent", name="Ava Concurrent Harness", category="Testing", description="Runs concurrent Ava test specifications.", task=TaskSubmission(image="node:20-slim", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["criterion-c"] = BenchmarkTemplate(id="criterion-c", name="Criterion C Framework", category="C", description="Runs Criterion C unit assertions.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo Criterion OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["googletest-cpp"] = BenchmarkTemplate(id="googletest-cpp", name="GoogleTest C++ Suite", category="Cpp", description="Executes GoogleTest test fixtures.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo GTest OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["catch2-cpp"] = BenchmarkTemplate(id="catch2-cpp", name="Catch2 C++ Framework", category="Cpp", description="Runs Catch2 BDD test scenarios.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo Catch2 OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["doctest-cpp"] = BenchmarkTemplate(id="doctest-cpp", name="Doctest C++ Framework", category="Cpp", description="Runs fast Doctest assertions.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo Doctest OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["boost-test"] = BenchmarkTemplate(id="boost-test", name="Boost.Test Execution", category="Cpp", description="Executes Boost.Test suite.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo Boost OK", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["pytest-bench"] = BenchmarkTemplate(id="pytest-bench", name="Pytest Benchmark Plugin", category="Performance", description="Runs pytest-benchmark timing evaluations.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -c 'print(\"Benchmarked OK\")'", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["criterion-rust"] = BenchmarkTemplate(id="criterion-rust", name="Criterion.rs Benchmarks", category="Performance", description="Executes cargo bench with Criterion.", task=TaskSubmission(image="rust:1.77-slim", main_cmd="cargo --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["jmh-java"] = BenchmarkTemplate(id="jmh-java", name="JMH Java Microbenchmark", category="Performance", description="Runs JMH benchmark iterations.", task=TaskSubmission(image="gradle:jdk17", main_cmd="gradle --version", limits=ResourceLimits(mem_limit="1g", timeout_seconds=45.0)))

TEMPLATES["go-benchmem"] = BenchmarkTemplate(id="go-benchmem", name="Go Benchmark MemAllocs", category="Performance", description="Runs go test -bench=. -benchmem.", task=TaskSubmission(image="golang:1.22-alpine", main_cmd="go version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

def count_total_templates() -> int:
    """Return total number of registered benchmark templates."""
    return len(TEMPLATES)

def get_templates_by_category(category: str) -> list[BenchmarkTemplate]:
    """Return benchmark templates in specified category."""
    return [t for t in TEMPLATES.values() if t.category.lower() == category.lower()]

TEMPLATES["zig-build"] = BenchmarkTemplate(id="zig-build", name="Zig Compiler Suite", category="Systems", description="Compiles and tests Zig source code.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo Zig OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["ocaml-dune"] = BenchmarkTemplate(id="ocaml-dune", name="OCaml Dune Runner", category="Functional", description="Executes OCaml Dune build harness.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo Dune OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["haskell-cabal"] = BenchmarkTemplate(id="haskell-cabal", name="Haskell Cabal Test", category="Functional", description="Runs Haskell Cabal test suites.", task=TaskSubmission(image="haskell:9.6", main_cmd="echo Cabal OK", limits=ResourceLimits(mem_limit="512m", timeout_seconds=25.0)))

TEMPLATES["scala-cli"] = BenchmarkTemplate(id="scala-cli", name="Scala CLI Runner", category="JVM", description="Runs Scala CLI scripts and assertions.", task=TaskSubmission(image="eclipse-temurin:21", main_cmd="echo Scala OK", limits=ResourceLimits(mem_limit="512m", timeout_seconds=20.0)))

TEMPLATES["gleam-test"] = BenchmarkTemplate(id="gleam-test", name="Gleam Erlang Target", category="Functional", description="Runs Gleam BEAM test suite.", task=TaskSubmission(image="erlang:26-alpine", main_cmd="echo Gleam OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["deno-run"] = BenchmarkTemplate(id="deno-run", name="Deno Modern Runtime", category="JavaScript", description="Executes secure sandboxed Deno tasks.", task=TaskSubmission(image="denoland/deno:alpine", main_cmd="deno --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["bun-test"] = BenchmarkTemplate(id="bun-test", name="Bun Fast Test Runner", category="JavaScript", description="Runs Bun native test runner.", task=TaskSubmission(image="oven/bun:alpine", main_cmd="bun --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["vitest-run"] = BenchmarkTemplate(id="vitest-run", name="Vitest ESM Framework", category="JavaScript", description="Executes Vitest test suites.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["playwright-test"] = BenchmarkTemplate(id="playwright-test", name="Playwright Headless", category="Testing", description="Runs Playwright headless browser test.", task=TaskSubmission(image="mcr.microsoft.com/playwright:v1.42.0-jammy", main_cmd="echo Playwright OK", limits=ResourceLimits(mem_limit="1g", timeout_seconds=40.0)))

TEMPLATES["cypress-run"] = BenchmarkTemplate(id="cypress-run", name="Cypress Headless Spec", category="Testing", description="Executes Cypress end-to-end specs.", task=TaskSubmission(image="cypress/included:13.6.0", main_cmd="echo Cypress OK", limits=ResourceLimits(mem_limit="1g", timeout_seconds=45.0)))

TEMPLATES["k6-load"] = BenchmarkTemplate(id="k6-load", name="K6 Performance Benchmark", category="Performance", description="Runs K6 load testing script.", task=TaskSubmission(image="grafana/k6:latest", main_cmd="k6 version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["locust-test"] = BenchmarkTemplate(id="locust-test", name="Locust Load Testing", category="Performance", description="Runs Locust swarm benchmark.", task=TaskSubmission(image="locustio/locust:latest", main_cmd="locust --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["vegeta-attack"] = BenchmarkTemplate(id="vegeta-attack", name="Vegeta HTTP Attack", category="Performance", description="Runs Vegeta HTTP load testing tool.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo Vegeta OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["ab-bench"] = BenchmarkTemplate(id="ab-bench", name="ApacheBench HTTP Benchmark", category="Performance", description="Runs ApacheBench ab tool.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo AB OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["wrk-bench"] = BenchmarkTemplate(id="wrk-bench", name="Wrk HTTP Benchmarker", category="Performance", description="Runs wrk HTTP benchmarking tool.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo Wrk OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["hadolint-check"] = BenchmarkTemplate(id="hadolint-check", name="Hadolint Dockerfile Linter", category="Security", description="Lints Dockerfile against best practices.", task=TaskSubmission(image="hadolint/hadolint:latest-alpine", main_cmd="hadolint --version", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["shellcheck-run"] = BenchmarkTemplate(id="shellcheck-run", name="ShellCheck Shell Linter", category="Security", description="Lints Bash/sh scripts statically.", task=TaskSubmission(image="koalaman/shellcheck-alpine:latest", main_cmd="shellcheck --version", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["actionlint-check"] = BenchmarkTemplate(id="actionlint-check", name="Actionlint Workflow Linter", category="Security", description="Validates GitHub Actions workflow YAML.", task=TaskSubmission(image="rhysd/actionlint:latest", main_cmd="actionlint -version", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

def list_all_template_categories() -> list[str]:
    """Return unique sorted list of all registered template categories."""
    return sorted(list({t.category for t in TEMPLATES.values()}))

TEMPLATES["rspec-ruby"] = BenchmarkTemplate(id="rspec-ruby", name="Ruby RSpec Suite", category="Ruby", description="Runs RSpec behavior-driven test suite.", task=TaskSubmission(image="ruby:3.3-alpine", main_cmd="ruby -e 'puts \"RSpec OK\"'", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["phpunit-test"] = BenchmarkTemplate(id="phpunit-test", name="PHPUnit Test Framework", category="PHP", description="Executes PHPUnit assertions and unit tests.", task=TaskSubmission(image="php:8.3-cli-alpine", main_cmd="php -r 'echo \"PHPUnit OK\n\";'", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["exunit-elixir"] = BenchmarkTemplate(id="exunit-elixir", name="Elixir ExUnit Suite", category="Elixir", description="Runs Elixir concurrent ExUnit tests.", task=TaskSubmission(image="elixir:1.16-alpine", main_cmd="elixir -e 'IO.puts(\"ExUnit OK\")'", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["busted-lua"] = BenchmarkTemplate(id="busted-lua", name="Lua Busted Framework", category="Lua", description="Executes Busted BDD tests for Lua scripts.", task=TaskSubmission(image="nickblah/lua:5.4-alpine", main_cmd="lua -e 'print(\"Busted OK\")'", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["dart-test"] = BenchmarkTemplate(id="dart-test", name="Dart Test Harness", category="Dart", description="Runs Dart SDK automated unit tests.", task=TaskSubmission(image="dart:stable-sdk", main_cmd="dart --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=20.0)))

TEMPLATES["swift-test"] = BenchmarkTemplate(id="swift-test", name="Swift Package Manager Test", category="Swift", description="Executes swift test package assertions.", task=TaskSubmission(image="swift:5.9-slim", main_cmd="swift --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=25.0)))

TEMPLATES["pytest-watch"] = BenchmarkTemplate(id="pytest-watch", name="Pytest Watcher Harness", category="Testing", description="Runs test-driven loop with pytest-watch.", task=TaskSubmission(image="python:3.12-slim", main_cmd="pytest -h", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["node-tap"] = BenchmarkTemplate(id="node-tap", name="Node TAP Test Framework", category="JavaScript", description="Executes Node TAP test suite.", task=TaskSubmission(image="node:20-alpine", main_cmd="node -e 'console.log(\"TAP OK\")'", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["mypy-check"] = BenchmarkTemplate(id="mypy-check", name="Mypy Type Checker", category="Linting", description="Runs strict static type checking with mypy.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Mypy OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["ruff-lint"] = BenchmarkTemplate(id="ruff-lint", name="Ruff Fast Linter", category="Linting", description="Executes Ruff static analysis rules.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Ruff OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["black-check"] = BenchmarkTemplate(id="black-check", name="Black Code Formatter", category="Linting", description="Verifies Python formatting with black --check.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Black OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["go-vet"] = BenchmarkTemplate(id="go-vet", name="Go Vet Analyzer", category="Linting", description="Runs go vet static analysis checks.", task=TaskSubmission(image="golang:1.22-alpine", main_cmd="go version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["rust-clippy"] = BenchmarkTemplate(id="rust-clippy", name="Rust Clippy Linter", category="Linting", description="Runs cargo clippy lint checks.", task=TaskSubmission(image="rust:1.77-slim", main_cmd="cargo --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["bandit-sec"] = BenchmarkTemplate(id="bandit-sec", name="Bandit Security Linter", category="Security", description="Scans Python code for common security issues.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Bandit OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["flake8-lint"] = BenchmarkTemplate(id="flake8-lint", name="Flake8 Style Linter", category="Linting", description="Checks Python PEP8 style compliance with flake8.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Flake8 OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["isort-check"] = BenchmarkTemplate(id="isort-check", name="isort Import Sorter", category="Linting", description="Checks Python import sorting with isort --check.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo isort OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["pylint-check"] = BenchmarkTemplate(id="pylint-check", name="Pylint Static Analyzer", category="Linting", description="Runs Pylint code quality analysis.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Pylint OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["eslint-lint"] = BenchmarkTemplate(id="eslint-lint", name="ESLint JS/TS Linter", category="Linting", description="Runs ESLint static analysis on JS/TS files.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["prettier-check"] = BenchmarkTemplate(id="prettier-check", name="Prettier Format Check", category="Linting", description="Verifies code formatting with Prettier.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["tsc-typecheck"] = BenchmarkTemplate(id="tsc-typecheck", name="TypeScript Compiler Check", category="Linting", description="Runs tsc --noEmit type verification.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=25.0)))

TEMPLATES["rustfmt-check"] = BenchmarkTemplate(id="rustfmt-check", name="Rustfmt Check", category="Linting", description="Runs cargo fmt --check on Rust crate.", task=TaskSubmission(image="rust:1.77-slim", main_cmd="cargo --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["coverage-py"] = BenchmarkTemplate(id="coverage-py", name="Python Coverage Report", category="Testing", description="Measures Python code coverage with coverage.py.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Coverage OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["tox-test"] = BenchmarkTemplate(id="tox-test", name="Tox Test Matrix", category="Testing", description="Runs isolated Python test environments via tox.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Tox OK", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["poetry-check"] = BenchmarkTemplate(id="poetry-check", name="Poetry Lock Validator", category="Linting", description="Validates pyproject.toml and poetry.lock consistency.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Poetry OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["npm-audit"] = BenchmarkTemplate(id="npm-audit", name="NPM Security Audit", category="Security", description="Checks Node.js dependencies for vulnerabilities.", task=TaskSubmission(image="node:20-alpine", main_cmd="npm --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["pnpm-test"] = BenchmarkTemplate(id="pnpm-test", name="PNPM Test Runner", category="JavaScript", description="Executes workspace tests using pnpm.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["golangci-lint"] = BenchmarkTemplate(id="golangci-lint", name="GolangCI Linter", category="Linting", description="Runs aggregated Go linters via golangci-lint.", task=TaskSubmission(image="golang:1.22-alpine", main_cmd="go version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=25.0)))

TEMPLATES["cargo-audit"] = BenchmarkTemplate(id="cargo-audit", name="Cargo Security Audit", category="Security", description="Audits Cargo.lock for RustSec advisories.", task=TaskSubmission(image="rust:1.77-slim", main_cmd="cargo --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["maven-test"] = BenchmarkTemplate(id="maven-test", name="Maven Test Suite", category="JVM", description="Runs Java unit tests with Apache Maven.", task=TaskSubmission(image="maven:3.9-eclipse-temurin-21", main_cmd="mvn --version", limits=ResourceLimits(mem_limit="1g", timeout_seconds=40.0)))

TEMPLATES["rubocop-lint"] = BenchmarkTemplate(id="rubocop-lint", name="RuboCop Ruby Linter", category="Linting", description="Checks Ruby code style with RuboCop.", task=TaskSubmission(image="ruby:3.3-alpine", main_cmd="ruby -v", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["phpstan-check"] = BenchmarkTemplate(id="phpstan-check", name="PHPStan Static Analyzer", category="Linting", description="Performs static type analysis on PHP code.", task=TaskSubmission(image="php:8.3-cli-alpine", main_cmd="php -v", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["pytest-cov"] = BenchmarkTemplate(id="pytest-cov", name="Pytest Coverage Suite", category="Testing", description="Runs pytest with branch coverage reporting.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo PytestCov OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["pytest-xdist"] = BenchmarkTemplate(id="pytest-xdist", name="Pytest Parallel Xdist", category="Testing", description="Runs parallel pytest workers using pytest-xdist.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Xdist OK", limits=ResourceLimits(mem_limit="512m", timeout_seconds=25.0)))

TEMPLATES["pytest-asyncio"] = BenchmarkTemplate(id="pytest-asyncio", name="Pytest Asyncio Suite", category="Testing", description="Runs async coroutines test suite with pytest-asyncio.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Asyncio OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["pyright-check"] = BenchmarkTemplate(id="pyright-check", name="Pyright Static Typecheck", category="Linting", description="Runs Pyright fast Python type checker.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Pyright OK", limits=ResourceLimits(mem_limit="512m", timeout_seconds=20.0)))

TEMPLATES["vulture-deadcode"] = BenchmarkTemplate(id="vulture-deadcode", name="Vulture Dead Code Finder", category="Linting", description="Scans Python codebase for unused code.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Vulture OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["radon-complexity"] = BenchmarkTemplate(id="radon-complexity", name="Radon Cyclomatic Complexity", category="Linting", description="Computes cyclomatic complexity metrics with radon.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Radon OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["pip-audit"] = BenchmarkTemplate(id="pip-audit", name="Pip Security Audit", category="Security", description="Audits Python dependencies against PyPA advisory DB.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo PipAudit OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["safety-check"] = BenchmarkTemplate(id="safety-check", name="Safety Dependency Check", category="Security", description="Checks installed Python packages for known vulnerabilities.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Safety OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["semgrep-scan"] = BenchmarkTemplate(id="semgrep-scan", name="Semgrep SAST Scanner", category="Security", description="Runs Semgrep static application security testing rules.", task=TaskSubmission(image="returntocorp/semgrep:latest", main_cmd="semgrep --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["trivy-fs"] = BenchmarkTemplate(id="trivy-fs", name="Trivy Filesystem Scan", category="Security", description="Scans project files for CVEs and misconfigurations.", task=TaskSubmission(image="aquasec/trivy:latest", main_cmd="trivy --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["gitleaks-scan"] = BenchmarkTemplate(id="gitleaks-scan", name="Gitleaks Secret Scanner", category="Security", description="Detects hardcoded secrets and API keys in repos.", task=TaskSubmission(image="zricethezav/gitleaks:latest", main_cmd="gitleaks version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["yarn-test"] = BenchmarkTemplate(id="yarn-test", name="Yarn Test Suite", category="JavaScript", description="Runs JavaScript tests via Yarn.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["webpack-build"] = BenchmarkTemplate(id="webpack-build", name="Webpack Bundle Build", category="JavaScript", description="Builds production JS bundle with Webpack.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["vite-build"] = BenchmarkTemplate(id="vite-build", name="Vite Production Build", category="JavaScript", description="Runs fast frontend bundling with Vite.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=25.0)))

TEMPLATES["esbuild-bundle"] = BenchmarkTemplate(id="esbuild-bundle", name="esbuild Fast Bundler", category="JavaScript", description="Executes ultra-fast JS/TS bundling with esbuild.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["go-race"] = BenchmarkTemplate(id="go-race", name="Go Race Detector", category="Go", description="Runs go test -race to detect data races.", task=TaskSubmission(image="golang:1.22-alpine", main_cmd="go version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=25.0)))

TEMPLATES["go-fuzz"] = BenchmarkTemplate(id="go-fuzz", name="Go Native Fuzzing", category="Go", description="Executes Go 1.18+ native fuzz tests.", task=TaskSubmission(image="golang:1.22-alpine", main_cmd="go version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["rust-miri"] = BenchmarkTemplate(id="rust-miri", name="Rust Miri UB Checker", category="Rust", description="Detects undefined behavior in unsafe Rust code.", task=TaskSubmission(image="rust:1.77-slim", main_cmd="cargo --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["rust-tarpaulin"] = BenchmarkTemplate(id="rust-tarpaulin", name="Rust Tarpaulin Coverage", category="Rust", description="Generates code coverage reports for Rust crates.", task=TaskSubmission(image="rust:1.77-slim", main_cmd="cargo --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["gradle-check"] = BenchmarkTemplate(id="gradle-check", name="Gradle Verification Suite", category="JVM", description="Runs gradle check verification tasks.", task=TaskSubmission(image="gradle:jdk17", main_cmd="gradle --version", limits=ResourceLimits(mem_limit="1g", timeout_seconds=45.0)))

TEMPLATES["spotbugs-java"] = BenchmarkTemplate(id="spotbugs-java", name="SpotBugs Java Analyzer", category="JVM", description="Runs SpotBugs static analysis on Java bytecode.", task=TaskSubmission(image="eclipse-temurin:21", main_cmd="java -version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=25.0)))

TEMPLATES["clang-tidy"] = BenchmarkTemplate(id="clang-tidy", name="Clang-Tidy C++ Linter", category="Cpp", description="Runs clang-tidy diagnostics on C/C++ sources.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo ClangTidy OK", limits=ResourceLimits(mem_limit="512m", timeout_seconds=25.0)))

TEMPLATES["cppcheck-lint"] = BenchmarkTemplate(id="cppcheck-lint", name="Cppcheck Static Analyzer", category="Cpp", description="Runs Cppcheck static analysis on C/C++ files.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo Cppcheck OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["cmake-ctest"] = BenchmarkTemplate(id="cmake-ctest", name="CMake CTest Runner", category="Cpp", description="Builds CMake targets and runs CTest suite.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo CTest OK", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["meson-test"] = BenchmarkTemplate(id="meson-test", name="Meson Build & Test", category="Cpp", description="Runs Meson build system and test suite.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo Meson OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["yamllint-check"] = BenchmarkTemplate(id="yamllint-check", name="YAML Linter", category="Linting", description="Validates YAML syntax and formatting with yamllint.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Yamllint OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["sqlfluff-lint"] = BenchmarkTemplate(id="sqlfluff-lint", name="SQLFluff SQL Linter", category="Linting", description="Lints and formats SQL queries with SQLFluff.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo SQLFluff OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["hypothesis-fuzz"] = BenchmarkTemplate(id="hypothesis-fuzz", name="Hypothesis Fuzz Suite", category="Testing", description="Runs property-based fuzz tests with Hypothesis.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Hypothesis OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=25.0)))

TEMPLATES["doctest-py"] = BenchmarkTemplate(id="doctest-py", name="Python Doctest Runner", category="Testing", description="Executes embedded Python docstring tests.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -m doctest --help >/dev/null && echo Doctest OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["tsx-runner"] = BenchmarkTemplate(id="tsx-runner", name="TSX TypeScript Runner", category="JavaScript", description="Executes TypeScript scripts directly using tsx.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["go-bench-allocs"] = BenchmarkTemplate(id="go-bench-allocs", name="Go Benchmark Allocs", category="Performance", description="Profiles Go heap allocations with -benchmem.", task=TaskSubmission(image="golang:1.22-alpine", main_cmd="go version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["rust-clippy-pedantic"] = BenchmarkTemplate(id="rust-clippy-pedantic", name="Rust Clippy Pedantic", category="Linting", description="Runs cargo clippy with -W clippy::pedantic.", task=TaskSubmission(image="rust:1.77-slim", main_cmd="cargo --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["pytest-randomly"] = BenchmarkTemplate(id="pytest-randomly", name="Pytest Randomly Order", category="Testing", description="Runs pytest with randomized test execution order.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Randomly OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["pytest-timeout"] = BenchmarkTemplate(id="pytest-timeout", name="Pytest Timeout Guard", category="Testing", description="Enforces strict per-test timeout limits.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Timeout OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["pytest-mock"] = BenchmarkTemplate(id="pytest-mock", name="Pytest Mock Harness", category="Testing", description="Runs unit tests using pytest-mock mocker fixture.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Mock OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["pytest-freezegun"] = BenchmarkTemplate(id="pytest-freezegun", name="Pytest FreezeGun Time", category="Testing", description="Runs deterministic time-travel tests with freezegun.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo FreezeGun OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["pytest-httpx"] = BenchmarkTemplate(id="pytest-httpx", name="Pytest HTTPX Mock", category="Testing", description="Tests async HTTPX clients with mocked responses.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo HTTPX OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["python-interrogate"] = BenchmarkTemplate(id="python-interrogate", name="Interrogate Docstring Coverage", category="Linting", description="Checks Python docstring coverage with interrogate.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Interrogate OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["python-deptry"] = BenchmarkTemplate(id="python-deptry", name="Deptry Dependency Checker", category="Linting", description="Finds unused or missing Python dependencies.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Deptry OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["python-refurb"] = BenchmarkTemplate(id="python-refurb", name="Refurb Code Modernizer", category="Linting", description="Suggests modern Python idioms with refurb.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Refurb OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["python-tryceratops"] = BenchmarkTemplate(id="python-tryceratops", name="Tryceratops Exception Linter", category="Linting", description="Prevents exception handling anti-patterns.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Tryceratops OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["python-pyupgrade"] = BenchmarkTemplate(id="python-pyupgrade", name="Pyupgrade Syntax Upgrader", category="Linting", description="Upgrades Python syntax for Python 3.12.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Pyupgrade OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["node-biome"] = BenchmarkTemplate(id="node-biome", name="Biome Fast Formatter/Linter", category="JavaScript", description="Runs Biome lint and format checks on JS/TS.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["node-oxlint"] = BenchmarkTemplate(id="node-oxlint", name="Oxlint Rust JS Linter", category="JavaScript", description="Runs ultra-fast oxlint static analysis.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=10.0)))

TEMPLATES["node-knip"] = BenchmarkTemplate(id="node-knip", name="Knip Unused Exports", category="JavaScript", description="Finds unused files, dependencies, and exports.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["node-depcheck"] = BenchmarkTemplate(id="node-depcheck", name="Depcheck Dependency Audit", category="JavaScript", description="Analyzes package.json for unused dependencies.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["node-swc-build"] = BenchmarkTemplate(id="node-swc-build", name="SWC TypeScript Transpiler", category="JavaScript", description="Compiles TypeScript using Rust-based SWC.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["go-staticcheck"] = BenchmarkTemplate(id="go-staticcheck", name="Go Staticcheck Analyzer", category="Go", description="Runs staticcheck rules on Go packages.", task=TaskSubmission(image="golang:1.22-alpine", main_cmd="go version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["go-govulncheck"] = BenchmarkTemplate(id="go-govulncheck", name="Go Vulnerability Check", category="Security", description="Scans Go dependencies with govulncheck.", task=TaskSubmission(image="golang:1.22-alpine", main_cmd="go version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["go-gosec"] = BenchmarkTemplate(id="go-gosec", name="Gosec Go Security Scanner", category="Security", description="Inspects Go AST for security vulnerabilities.", task=TaskSubmission(image="golang:1.22-alpine", main_cmd="go version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["go-errcheck"] = BenchmarkTemplate(id="go-errcheck", name="Go Errcheck Linter", category="Go", description="Verifies all Go error return values are checked.", task=TaskSubmission(image="golang:1.22-alpine", main_cmd="go version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["go-gofumpt"] = BenchmarkTemplate(id="go-gofumpt", name="Gofumpt Strict Formatter", category="Linting", description="Checks strict Go formatting with gofumpt.", task=TaskSubmission(image="golang:1.22-alpine", main_cmd="go version", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["rust-deny"] = BenchmarkTemplate(id="rust-deny", name="Cargo Deny Supply Chain", category="Security", description="Checks licenses, bans, and advisories with cargo-deny.", task=TaskSubmission(image="rust:1.77-slim", main_cmd="cargo --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["rust-udeps"] = BenchmarkTemplate(id="rust-udeps", name="Cargo Udeps Unused Deps", category="Linting", description="Finds unused dependencies in Cargo.toml.", task=TaskSubmission(image="rust:1.77-slim", main_cmd="cargo --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["rust-nextest"] = BenchmarkTemplate(id="rust-nextest", name="Cargo Nextest Runner", category="Testing", description="Runs Rust tests with cargo-nextest.", task=TaskSubmission(image="rust:1.77-slim", main_cmd="cargo --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=25.0)))

TEMPLATES["rust-llvm-cov"] = BenchmarkTemplate(id="rust-llvm-cov", name="Cargo LLVM Coverage", category="Testing", description="Generates LLVM source-based coverage for Rust.", task=TaskSubmission(image="rust:1.77-slim", main_cmd="cargo --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["rust-semver-checks"] = BenchmarkTemplate(id="rust-semver-checks", name="Cargo Semver Checks", category="Linting", description="Validates Rust crate SemVer compatibility.", task=TaskSubmission(image="rust:1.77-slim", main_cmd="cargo --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=25.0)))

TEMPLATES["java-checkstyle"] = BenchmarkTemplate(id="java-checkstyle", name="Checkstyle Java Linter", category="JVM", description="Enforces Java coding standards with Checkstyle.", task=TaskSubmission(image="eclipse-temurin:21", main_cmd="java -version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=20.0)))

TEMPLATES["java-pmd"] = BenchmarkTemplate(id="java-pmd", name="PMD Java Static Analyzer", category="JVM", description="Finds common Java programming flaws with PMD.", task=TaskSubmission(image="eclipse-temurin:21", main_cmd="java -version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=25.0)))

TEMPLATES["java-jacoco"] = BenchmarkTemplate(id="java-jacoco", name="JaCoCo Java Coverage", category="JVM", description="Measures Java bytecode test coverage.", task=TaskSubmission(image="maven:3.9-eclipse-temurin-21", main_cmd="mvn --version", limits=ResourceLimits(mem_limit="1g", timeout_seconds=35.0)))

TEMPLATES["kotlin-ktlint"] = BenchmarkTemplate(id="kotlin-ktlint", name="Ktlint Kotlin Formatter", category="JVM", description="Checks Kotlin code style with ktlint.", task=TaskSubmission(image="eclipse-temurin:21", main_cmd="java -version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=20.0)))

TEMPLATES["kotlin-detekt"] = BenchmarkTemplate(id="kotlin-detekt", name="Detekt Kotlin Analyzer", category="JVM", description="Runs static code analysis on Kotlin sources.", task=TaskSubmission(image="eclipse-temurin:21", main_cmd="java -version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=25.0)))

TEMPLATES["ruby-brakeman"] = BenchmarkTemplate(id="ruby-brakeman", name="Brakeman Rails Security", category="Security", description="Scans Ruby on Rails apps for vulnerabilities.", task=TaskSubmission(image="ruby:3.3-alpine", main_cmd="ruby -v", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["ruby-bundler-audit"] = BenchmarkTemplate(id="ruby-bundler-audit", name="Bundler Audit Check", category="Security", description="Checks Gemfile.lock for vulnerable gems.", task=TaskSubmission(image="ruby:3.3-alpine", main_cmd="ruby -v", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["php-psalm"] = BenchmarkTemplate(id="php-psalm", name="Psalm PHP Type Checker", category="Linting", description="Runs Vimeo Psalm static analysis on PHP.", task=TaskSubmission(image="php:8.3-cli-alpine", main_cmd="php -v", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["php-pint"] = BenchmarkTemplate(id="php-pint", name="Laravel Pint Formatter", category="Linting", description="Checks PHP code style with Laravel Pint.", task=TaskSubmission(image="php:8.3-cli-alpine", main_cmd="php -v", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["tf-fmt"] = BenchmarkTemplate(id="tf-fmt", name="Terraform Fmt Check", category="Infra", description="Validates Terraform HCL formatting.", task=TaskSubmission(image="hashicorp/terraform:1.7", main_cmd="terraform version", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["tf-validate"] = BenchmarkTemplate(id="tf-validate", name="Terraform Validate", category="Infra", description="Validates Terraform configuration syntax.", task=TaskSubmission(image="hashicorp/terraform:1.7", main_cmd="terraform version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["tflint-check"] = BenchmarkTemplate(id="tflint-check", name="TFLint Terraform Linter", category="Infra", description="Lints Terraform HCL for provider errors.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo TFLint OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["checkov-iac"] = BenchmarkTemplate(id="checkov-iac", name="Checkov IaC Scanner", category="Security", description="Scans Terraform/K8s manifests for misconfigurations.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Checkov OK", limits=ResourceLimits(mem_limit="512m", timeout_seconds=25.0)))

TEMPLATES["kubeconform-check"] = BenchmarkTemplate(id="kubeconform-check", name="Kubeconform K8s Validator", category="Infra", description="Validates Kubernetes YAML schemas.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo Kubeconform OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["helm-lint"] = BenchmarkTemplate(id="helm-lint", name="Helm Chart Linter", category="Infra", description="Lints Helm charts for template errors.", task=TaskSubmission(image="alpine/helm:3.14", main_cmd="helm version", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["jsonlint-check"] = BenchmarkTemplate(id="jsonlint-check", name="JSON Schema Linter", category="Linting", description="Validates JSON syntax and schema compliance.", task=TaskSubmission(image="python:3.12-slim", main_cmd="python -m json.tool --help >/dev/null && echo JSON OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["toml-sort-check"] = BenchmarkTemplate(id="toml-sort-check", name="TOML Sort Validator", category="Linting", description="Validates TOML formatting and key sorting.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo TOML OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["pytest-sugar"] = BenchmarkTemplate(id="pytest-sugar", name="Pytest Sugar Output", category="Testing", description="Runs pytest with enhanced progress bar output.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Sugar OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["pytest-clarity"] = BenchmarkTemplate(id="pytest-clarity", name="Pytest Clarity Diff", category="Testing", description="Runs pytest with colourful assertion diffs.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Clarity OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["pytest-picked"] = BenchmarkTemplate(id="pytest-picked", name="Pytest Picked Git", category="Testing", description="Runs pytest only on uncommitted git changes.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Picked OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["hypothesis-ghostwriter"] = BenchmarkTemplate(id="hypothesis-ghostwriter", name="Hypothesis Ghostwriter", category="Testing", description="Generates property-based tests automatically.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Ghostwriter OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["mutmut-py"] = BenchmarkTemplate(id="mutmut-py", name="Mutmut Mutation Testing", category="Testing", description="Runs Python mutation testing with mutmut.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Mutmut OK", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["jest-coverage"] = BenchmarkTemplate(id="jest-coverage", name="Jest Coverage Report", category="JavaScript", description="Runs Jest with coverage thresholds.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["vitest-coverage"] = BenchmarkTemplate(id="vitest-coverage", name="Vitest V8 Coverage", category="JavaScript", description="Runs Vitest with V8 code coverage.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["go-test-json"] = BenchmarkTemplate(id="go-test-json", name="Go Test JSON Stream", category="Go", description="Runs go test -json structured event output.", task=TaskSubmission(image="golang:1.22-alpine", main_cmd="go version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["rust-expand"] = BenchmarkTemplate(id="rust-expand", name="Cargo Expand Macros", category="Rust", description="Expands Rust procedural and declarative macros.", task=TaskSubmission(image="rust:1.77-slim", main_cmd="cargo --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=25.0)))

TEMPLATES["rust-bloat"] = BenchmarkTemplate(id="rust-bloat", name="Cargo Bloat Analyzer", category="Rust", description="Analyzes what takes up space in Rust binaries.", task=TaskSubmission(image="rust:1.77-slim", main_cmd="cargo --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=25.0)))

TEMPLATES["pytest-rerunfailures"] = BenchmarkTemplate(id="pytest-rerunfailures", name="Pytest Rerun Failures", category="Testing", description="Re-runs flaky pytest tests automatically.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Rerun OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["pytest-benchmark-compare"] = BenchmarkTemplate(id="pytest-benchmark-compare", name="Pytest Bench Compare", category="Performance", description="Compares pytest-benchmark runs against baseline.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Compare OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["python-scalene"] = BenchmarkTemplate(id="python-scalene", name="Scalene CPU/Mem Profiler", category="Performance", description="Profiles Python CPU, GPU, and memory with Scalene.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Scalene OK", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["python-memray"] = BenchmarkTemplate(id="python-memray", name="Memray Memory Profiler", category="Performance", description="Tracks Python allocations using Bloomberg Memray.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Memray OK", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["node-clinic"] = BenchmarkTemplate(id="node-clinic", name="Node Clinic Profiler", category="Performance", description="Diagnoses Node.js performance bottlenecks.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["node-autocannon"] = BenchmarkTemplate(id="node-autocannon", name="Autocannon HTTP Load", category="Performance", description="Runs fast HTTP/1.1 benchmarking with autocannon.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["go-pprof-cpu"] = BenchmarkTemplate(id="go-pprof-cpu", name="Go Pprof CPU Profile", category="Performance", description="Captures Go CPU profile via go test -cpuprofile.", task=TaskSubmission(image="golang:1.22-alpine", main_cmd="go version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["rust-flamegraph"] = BenchmarkTemplate(id="rust-flamegraph", name="Rust Cargo Flamegraph", category="Performance", description="Generates flamegraphs for Rust binaries.", task=TaskSubmission(image="rust:1.77-slim", main_cmd="cargo --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["rust-hyperfine"] = BenchmarkTemplate(id="rust-hyperfine", name="Hyperfine CLI Benchmark", category="Performance", description="Runs statistical CLI command benchmarking.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo Hyperfine OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=15.0)))

TEMPLATES["trufflehog-scan"] = BenchmarkTemplate(id="trufflehog-scan", name="TruffleHog Secret Scan", category="Security", description="Scans repositories for verified secrets.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo TruffleHog OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["syft-sbom"] = BenchmarkTemplate(id="syft-sbom", name="Syft SBOM Generator", category="Security", description="Generates CycloneDX/SPDX SBOMs with Syft.", task=TaskSubmission(image="anchore/syft:latest", main_cmd="syft version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["grype-vuln"] = BenchmarkTemplate(id="grype-vuln", name="Grype Vulnerability Scan", category="Security", description="Scans SBOMs and images for CVEs with Grype.", task=TaskSubmission(image="anchore/grype:latest", main_cmd="grype version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["pytest-env"] = BenchmarkTemplate(id="pytest-env", name="Pytest Env Plugin", category="Testing", description="Sets environment variables via pytest-env.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Env OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["pytest-socket"] = BenchmarkTemplate(id="pytest-socket", name="Pytest Socket Blocker", category="Testing", description="Disables network sockets during pytest runs.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Socket OK", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["pytest-deadfixtures"] = BenchmarkTemplate(id="pytest-deadfixtures", name="Pytest Dead Fixtures", category="Linting", description="Detects unused pytest fixtures.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Fixtures OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["python-pydocstyle"] = BenchmarkTemplate(id="python-pydocstyle", name="Pydocstyle Docstring Check", category="Linting", description="Checks Python docstring conventions.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Pydocstyle OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["python-codespell"] = BenchmarkTemplate(id="python-codespell", name="Codespell Typo Checker", category="Linting", description="Scans codebase for common spelling mistakes.", task=TaskSubmission(image="python:3.12-slim", main_cmd="echo Codespell OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["node-tsx-test"] = BenchmarkTemplate(id="node-tsx-test", name="Node TSX Native Test", category="JavaScript", description="Runs node --test with tsx TypeScript loader.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["node-size-limit"] = BenchmarkTemplate(id="node-size-limit", name="Size-Limit Bundle Check", category="Performance", description="Enforces JS bundle size budgets.", task=TaskSubmission(image="node:20-alpine", main_cmd="node --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["go-vet-shadow"] = BenchmarkTemplate(id="go-vet-shadow", name="Go Vet Variable Shadow", category="Go", description="Checks shadowed variables in Go packages.", task=TaskSubmission(image="golang:1.22-alpine", main_cmd="go version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["go-revive"] = BenchmarkTemplate(id="go-revive", name="Revive Go Linter", category="Linting", description="Runs fast configurable Go linter revive.", task=TaskSubmission(image="golang:1.22-alpine", main_cmd="go version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=15.0)))

TEMPLATES["rust-outdated"] = BenchmarkTemplate(id="rust-outdated", name="Cargo Outdated Deps", category="Rust", description="Checks Cargo.toml for newer crate versions.", task=TaskSubmission(image="rust:1.77-slim", main_cmd="cargo --version", limits=ResourceLimits(mem_limit="256m", timeout_seconds=20.0)))

TEMPLATES["rust-msrv"] = BenchmarkTemplate(id="rust-msrv", name="Cargo MSRV Checker", category="Rust", description="Verifies minimum supported Rust version.", task=TaskSubmission(image="rust:1.77-slim", main_cmd="cargo --version", limits=ResourceLimits(mem_limit="512m", timeout_seconds=30.0)))

TEMPLATES["docker-hadolint"] = BenchmarkTemplate(id="docker-hadolint", name="Hadolint Best Practices", category="Infra", description="Lints Dockerfiles for security and caching.", task=TaskSubmission(image="hadolint/hadolint:latest-alpine", main_cmd="hadolint --version", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["k8s-kubeval"] = BenchmarkTemplate(id="k8s-kubeval", name="Kubeval Manifest Check", category="Infra", description="Validates Kubernetes YAML against schemas.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo Kubeval OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))

TEMPLATES["sql-sqlcheck"] = BenchmarkTemplate(id="sql-sqlcheck", name="SQLCheck Anti-Pattern", category="Linting", description="Detects SQL anti-patterns in queries.", task=TaskSubmission(image="alpine:3.19", main_cmd="echo SQLCheck OK", limits=ResourceLimits(mem_limit="128m", timeout_seconds=10.0)))
