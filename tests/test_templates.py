"""Tests for benchmark template catalog and template launcher endpoints."""

import pytest
from httpx import AsyncClient
from termbox_runner.templates_catalog import get_benchmark_template, list_benchmark_templates


def test_template_catalog_definitions():
    templates = list_benchmark_templates()
    assert len(templates) >= 5
    ids = [t.id for t in templates]
    assert "humaneval-py" in ids
    assert "swe-mini" in ids
    assert "memory-stress" in ids
    assert "wallclock-timeout" in ids

    tmpl = get_benchmark_template("humaneval-py")
    assert tmpl is not None
    assert "solution.py" in tmpl.task.files


@pytest.mark.asyncio
async def test_template_api_endpoints(async_client: AsyncClient):
    # List templates
    res = await async_client.get("/templates")
    assert res.status_code == 200
    data = res.json()
    assert len(data) >= 5

    # Get specific template
    res_one = await async_client.get("/templates/humaneval-py")
    assert res_one.status_code == 200
    assert res_one.json()["id"] == "humaneval-py"

    # Launch template
    res_launch = await async_client.post("/templates/humaneval-py/launch")
    assert res_launch.status_code == 201
    run = res_launch.json()
    assert run["run_id"].startswith("run_")

    # 404 for invalid template
    res_404 = await async_client.get("/templates/nonexistent_template")
    assert res_404.status_code == 404


def test_new_multilang_templates():
    from termbox_runner.templates_catalog import get_benchmark_template, get_templates_by_category
    
    assert get_benchmark_template("nodejs-jest") is not None
    assert get_benchmark_template("rust-cargo") is not None
    assert get_benchmark_template("bash-script") is not None

    js_templates = get_templates_by_category("javascript")
    assert len(js_templates) >= 1
    assert js_templates[0].id == "nodejs-jest"


def test_templates_part3_additions():
    from termbox_runner.templates_catalog import get_benchmark_template, search_templates_by_tag

    assert get_benchmark_template("ts-vitest") is not None
    assert get_benchmark_template("dotnet-xunit") is not None
    assert get_benchmark_template("rego-opa") is not None

    matches = search_templates_by_tag("Python")
    assert len(matches) >= 1

def test_swebench_and_security_templates():
    from termbox_runner.templates_catalog import TEMPLATES, filter_templates_by_timeout_range
    assert "django-orm" in TEMPLATES
    assert "sklearn-pipeline" in TEMPLATES
    assert "security-sqli" in TEMPLATES
    assert "network-ping" in TEMPLATES
    filtered = filter_templates_by_timeout_range(10.0, 30.0)
    assert len(filtered) > 5

def test_ruby_and_rust_templates():
    from termbox_runner.templates_catalog import TEMPLATES
    assert "ruby-rspec" in TEMPLATES
    assert "go-cpu-profile" in TEMPLATES
    assert "rust-clippy" in TEMPLATES

def test_functional_and_systems_templates():
    from termbox_runner.templates_catalog import TEMPLATES
    assert "haskell-cabal" in TEMPLATES
    assert "ocaml-dune" in TEMPLATES
    assert "zig-test" in TEMPLATES

def test_web_and_db_templates_batch1():
    from termbox_runner.templates_catalog import TEMPLATES, list_template_categories
    assert "express-api" in TEMPLATES
    assert "spring-boot" in TEMPLATES
    assert "security-jwt" in TEMPLATES
    assert "alembic-mig" in TEMPLATES
    assert len(list_template_categories()) >= 6

def test_systems_and_devops_templates_batch2():
    from termbox_runner.templates_catalog import TEMPLATES
    assert "lisp-sbcl" in TEMPLATES
    assert "fsharp-test" in TEMPLATES
    assert "nim-nimble" in TEMPLATES
    assert "openapi-validate" in TEMPLATES
    assert "terraform-validate" in TEMPLATES

def test_data_science_and_wasm_templates_batch3():
    from termbox_runner.templates_catalog import TEMPLATES
    assert "racket-test" in TEMPLATES
    assert "wasm-wasmtime" in TEMPLATES
    assert "duckdb-sql" in TEMPLATES
    assert "polars-df" in TEMPLATES
    assert "clickhouse-local" in TEMPLATES

def test_testing_and_performance_templates_batch4():
    from termbox_runner.templates_catalog import TEMPLATES, count_total_templates, get_templates_by_category
    assert "pytest-param" in TEMPLATES
    assert "hypothesis-fuzz" in TEMPLATES
    assert "googletest-cpp" in TEMPLATES
    assert "criterion-rust" in TEMPLATES
    assert count_total_templates() >= 50
    assert len(get_templates_by_category("Performance")) >= 3


def test_modern_templates_and_categories():
    from termbox_runner.templates_catalog import TEMPLATES, list_all_template_categories
    assert "zig-build" in TEMPLATES
    assert "deno-run" in TEMPLATES
    assert "bun-test" in TEMPLATES
    assert "vitest-run" in TEMPLATES
    assert "hadolint-check" in TEMPLATES
    categories = list_all_template_categories()
    assert "Systems" in categories
    assert "JavaScript" in categories
    assert "Performance" in categories


def test_linter_templates():
    from termbox_runner.templates_catalog import TEMPLATES, get_templates_by_category
    for tid in ("mypy-check", "ruff-lint", "black-check", "go-vet", "rust-clippy"):
        assert tid in TEMPLATES
    lints = get_templates_by_category("Linting")
    assert len(lints) >= 5


def test_bandit_and_flake8_templates():
    from termbox_runner.templates_catalog import TEMPLATES
    assert "bandit-sec" in TEMPLATES
    assert "flake8-lint" in TEMPLATES


def test_additional_linter_templates():
    from termbox_runner.templates_catalog import TEMPLATES
    for tid in ("isort-check", "pylint-check", "eslint-lint", "prettier-check", "tsc-typecheck", "rustfmt-check"):
        assert tid in TEMPLATES


def test_batch_54_templates():
    from termbox_runner.templates_catalog import TEMPLATES
    for tid in (
        "coverage-py",
        "tox-test",
        "poetry-check",
        "npm-audit",
        "pnpm-test",
        "golangci-lint",
        "cargo-audit",
        "maven-test",
        "rubocop-lint",
        "phpstan-check",
    ):
        assert tid in TEMPLATES


def test_batch_154_extended_templates():
    from termbox_runner.templates_catalog import TEMPLATES
    expected = (
        "pytest-cov", "pytest-xdist", "pytest-asyncio", "pyright-check",
        "vulture-deadcode", "radon-complexity", "pip-audit", "safety-check",
        "semgrep-scan", "trivy-fs", "gitleaks-scan", "yarn-test",
        "webpack-build", "vite-build", "esbuild-bundle", "go-race",
        "go-fuzz", "rust-miri", "rust-tarpaulin", "gradle-check",
        "spotbugs-java", "clang-tidy", "cppcheck-lint", "cmake-ctest",
        "meson-test", "yamllint-check", "sqlfluff-lint",
    )
    for tid in expected:
        assert tid in TEMPLATES


def test_batch_33_templates():
    from termbox_runner.templates_catalog import TEMPLATES
    for tid in ("hypothesis-fuzz", "doctest-py", "tsx-runner", "go-bench-allocs", "rust-clippy-pedantic"):
        assert tid in TEMPLATES


def test_batch_253_python_node_go_templates():
    from termbox_runner.templates_catalog import TEMPLATES
    for tid in (
        "pytest-randomly", "pytest-timeout", "pytest-mock", "pytest-freezegun", "pytest-httpx",
        "python-interrogate", "python-deptry", "python-refurb", "python-tryceratops", "python-pyupgrade",
        "node-biome", "node-oxlint", "node-knip", "node-depcheck", "node-swc-build",
        "go-staticcheck", "go-govulncheck", "go-gosec", "go-errcheck", "go-gofumpt",
    ):
        assert tid in TEMPLATES


def test_batch_253_rust_jvm_ruby_php_and_infra_templates():
    from termbox_runner.templates_catalog import TEMPLATES
    for tid in (
        "rust-deny", "rust-udeps", "rust-nextest", "rust-llvm-cov", "rust-semver-checks",
        "java-checkstyle", "java-pmd", "java-jacoco", "kotlin-ktlint", "kotlin-detekt",
        "ruby-brakeman", "ruby-bundler-audit", "php-psalm", "php-pint",
        "tf-fmt", "tf-validate", "tflint-check", "checkov-iac", "kubeconform-check", "helm-lint",
        "jsonlint-check", "toml-sort-check",
    ):
        assert tid in TEMPLATES


def test_batch_54_v19_templates():
    from termbox_runner.templates_catalog import TEMPLATES
    for tid in (
        "pytest-sugar", "pytest-clarity", "pytest-picked", "hypothesis-ghostwriter",
        "mutmut-py", "jest-coverage", "vitest-coverage", "go-test-json", "rust-expand", "rust-bloat",
    ):
        assert tid in TEMPLATES


def test_batch_78_v20_templates():
    from termbox_runner.templates_catalog import TEMPLATES
    for tid in (
        "pytest-rerunfailures", "pytest-benchmark-compare", "python-scalene", "python-memray",
        "node-clinic", "node-autocannon", "go-pprof-cpu", "rust-flamegraph",
        "rust-hyperfine", "trufflehog-scan", "syft-sbom", "grype-vuln",
    ):
        assert tid in TEMPLATES


def test_batch_89_v21_templates():
    from termbox_runner.templates_catalog import TEMPLATES
    for tid in (
        "pytest-env", "pytest-socket", "pytest-deadfixtures", "python-pydocstyle",
        "python-codespell", "node-tsx-test", "node-size-limit", "go-vet-shadow",
        "go-revive", "rust-outdated", "rust-msrv", "docker-hadolint",
        "k8s-kubeval", "sql-sqlcheck",
    ):
        assert tid in TEMPLATES
