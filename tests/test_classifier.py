"""Unit tests for deterministic failure-mode classification."""

from termbox_runner.classifier import classify_run, extract_diagnostic_summary
from termbox_runner.models import CommandStep, FailureMode, StepResult


def test_classify_passed():
    steps = [
        StepResult(step=CommandStep.SETUP, command="pip install pytest", exit_code=0),
        StepResult(step=CommandStep.MAIN, command="python solution.py", exit_code=0, stdout="Success"),
        StepResult(step=CommandStep.VERIFIER, command="pytest", exit_code=0, stdout="1 passed"),
    ]
    mode, reason = classify_run(steps)
    assert mode == FailureMode.PASSED
    assert "completed successfully" in reason.lower()


def test_classify_timeout_wall_clock():
    steps = [
        StepResult(step=CommandStep.MAIN, command="sleep 100", exit_code=None),
    ]
    mode, reason = classify_run(steps, run_timed_out=True, timeout_seconds=30.0)
    assert mode == FailureMode.TIMEOUT
    assert "timeout after 30.0s" in reason.lower() or "timeout" in reason.lower()


def test_classify_timeout_step():
    steps = [
        StepResult(step=CommandStep.MAIN, command="sleep 100", exit_code=124, timed_out=True),
    ]
    mode, reason = classify_run(steps)
    assert mode == FailureMode.TIMEOUT
    assert "timed out" in reason.lower()


def test_classify_oom_container_flag():
    steps = [
        StepResult(step=CommandStep.MAIN, command="alloc_mem", exit_code=137),
    ]
    mode, reason = classify_run(steps, container_oom=True)
    assert mode == FailureMode.OOM_KILLED
    assert "out-of-memory" in reason.lower() or "oom" in reason.lower()


def test_classify_oom_step_flag():
    steps = [
        StepResult(step=CommandStep.MAIN, command="alloc_mem", exit_code=137, oom_killed=True),
    ]
    mode, reason = classify_run(steps)
    assert mode == FailureMode.OOM_KILLED


def test_classify_oom_exit_code_137():
    steps = [
        StepResult(step=CommandStep.MAIN, command="python -c mem", exit_code=137, stderr="Killed"),
    ]
    mode, reason = classify_run(steps)
    assert mode == FailureMode.OOM_KILLED


def test_classify_setup_error():
    steps = [
        StepResult(
            step=CommandStep.SETUP,
            command="apt-get install nonexistent",
            exit_code=100,
            stderr="E: Unable to locate package nonexistent",
        ),
    ]
    mode, reason = classify_run(steps)
    assert mode == FailureMode.SETUP_ERROR
    assert "exit code 100" in reason
    assert "nonexistent" in reason


def test_classify_assertion_failed_verifier():
    steps = [
        StepResult(step=CommandStep.MAIN, command="python agent.py", exit_code=0),
        StepResult(
            step=CommandStep.VERIFIER,
            command="pytest",
            exit_code=1,
            stdout="FAILED test_solution.py::test_eval - AssertionError: expected 42",
        ),
    ]
    mode, reason = classify_run(steps)
    assert mode == FailureMode.ASSERTION_FAILED
    assert "AssertionError" in reason or "failed with exit code 1" in reason


def test_classify_assertion_failed_main_without_verifier():
    steps = [
        StepResult(
            step=CommandStep.MAIN,
            command="python -m unittest",
            exit_code=1,
            stdout="FAIL: test_run\nAssertionError: False is not true",
        ),
    ]
    mode, reason = classify_run(steps)
    assert mode == FailureMode.ASSERTION_FAILED


def test_classify_runtime_error():
    steps = [
        StepResult(
            step=CommandStep.MAIN,
            command="python -c '1/0'",
            exit_code=1,
            stderr="ZeroDivisionError: division by zero",
        ),
    ]
    mode, reason = classify_run(steps)
    assert mode == FailureMode.RUNTIME_ERROR
    assert "ZeroDivisionError" in reason


def test_extract_diagnostic_summary():
    traceback_log = """
Traceback (most recent call last):
  File "main.py", line 12, in <module>
    calculate_score()
  File "main.py", line 8, in calculate_score
    raise ValueError("Score calculation exploded")
ValueError: Score calculation exploded
"""
    summary = extract_diagnostic_summary(traceback_log, max_lines=2)
    assert "ValueError: Score calculation exploded" in summary


def test_classify_signals_and_exit_codes():
    from termbox_runner.classifier import describe_signal

    step_segv = StepResult(step=CommandStep.MAIN, command="c_app", exit_code=139)
    mode, reason = classify_run([step_segv])
    assert mode == FailureMode.RUNTIME_ERROR
    assert "Segmentation Fault" in reason

    step_ill = StepResult(step=CommandStep.MAIN, command="bad_ins", exit_code=132)
    mode, reason = classify_run([step_ill])
    assert mode == FailureMode.RUNTIME_ERROR
    assert "Illegal Instruction" in reason

    step_127 = StepResult(step=CommandStep.MAIN, command="nonexistent", exit_code=127)
    mode, reason = classify_run([step_127])
    assert mode == FailureMode.RUNTIME_ERROR
    assert "not found" in reason

    assert describe_signal(137) == "SIGKILL"
    assert describe_signal(139) == "SIGSEGV"
    assert describe_signal(0) is None


def test_classifier_python_exceptions():
    from termbox_runner.classifier import get_failure_severity, extract_stacktrace_snippet

    step_div = StepResult(step=CommandStep.MAIN, command="calc.py", exit_code=1, stderr="ZeroDivisionError: division by zero")
    mode, reason = classify_run([step_div])
    assert mode == FailureMode.RUNTIME_ERROR
    assert "ZeroDivisionError" in reason

    assert get_failure_severity(FailureMode.OOM_KILLED) == "CRITICAL"
    assert get_failure_severity(FailureMode.PASSED) == "INFO"

    trace = 'File "test.py", line 12, in <module>\nZeroDivisionError'
    snippet = extract_stacktrace_snippet(trace)
    assert 'line 12' in snippet


def test_classifier_multilang_detections():
    from termbox_runner.classifier import get_diagnostic_action_hint, get_failure_mode_doc_url

    step_rust = StepResult(step=CommandStep.MAIN, command="cargo build", exit_code=1, stderr="error[E0425]: cannot find value in this scope")
    mode, reason = classify_run([step_rust])
    assert mode == FailureMode.RUNTIME_ERROR
    assert "E0425" in reason

    assert "mem_limit" in get_diagnostic_action_hint(FailureMode.OOM_KILLED)
    assert "failures#" in get_failure_mode_doc_url(FailureMode.TIMEOUT)


def test_classifier_jvm_and_fatal_signals():
    from termbox_runner.classifier import (
        detect_jvm_exception,
        format_fatal_signal_summary,
    )

    # JVM OOM detection
    diag = detect_jvm_exception("Exception in thread \"main\" java.lang.OutOfMemoryError: Java heap space")
    assert diag is not None
    assert diag[0] == FailureMode.OOM_KILLED
    assert "heap exhausted" in diag[1]

    # JVM NPE detection
    step_npe = StepResult(step=CommandStep.MAIN, command="mvn test", exit_code=1, stderr="java.lang.NullPointerException at com.example.App.main")
    mode, reason = classify_run([step_npe])
    assert mode == FailureMode.RUNTIME_ERROR
    assert "NullPointerException" in reason

    # Fatal signal formatting
    assert "SIGSEGV" in format_fatal_signal_summary(139)
    assert "SIGABRT" in format_fatal_signal_summary(134)
    assert format_fatal_signal_summary(0) is None


def test_multilang_diagnostics_extended():
    from termbox_runner.classifier import (
        detect_ruby_exception,
        detect_php_fatal_error,
        extract_rust_panic_message,
        detect_go_deadlock,
    )
    from termbox_runner.models import FailureMode

    ruby_res = detect_ruby_exception("undefined method 'foo' for nil:NilClass (NoMethodError)")
    assert ruby_res is not None
    assert ruby_res[0] == FailureMode.RUNTIME_ERROR

    php_res = detect_php_fatal_error("Fatal error: Uncaught Error: Call to undefined function")
    assert php_res is not None

    rust_msg = extract_rust_panic_message("thread 'main' panicked at src/main.rs:10:5:\nexplicit panic")
    assert rust_msg is not None
    assert "panicked at" in rust_msg

    go_res = detect_go_deadlock("fatal error: all goroutines are asleep - deadlock!")
    assert go_res is not None
    assert "deadlock" in go_res[1]

def test_classifier_functional_and_asan_diagnostics():
    from termbox_runner.classifier import (
        detect_haskell_error,
        detect_ocaml_error,
        detect_zig_error,
        detect_asan_violation,
    )
    from termbox_runner.models import FailureMode

    hask = detect_haskell_error("Couldn't match expected type 'Int' with actual type 'Bool'")
    assert hask is not None and hask[0] == FailureMode.RUNTIME_ERROR

    ocaml = detect_ocaml_error('Fatal error: exception Failure("empty list")')
    assert ocaml is not None and ocaml[0] == FailureMode.RUNTIME_ERROR

    zig = detect_zig_error("main.zig:12:5: error: expected type 'u32', found 'bool'")
    assert zig is not None and zig[0] == FailureMode.RUNTIME_ERROR

    asan = detect_asan_violation("==1234==ERROR: AddressSanitizer: heap-buffer-overflow on address 0x00")
    assert asan is not None and "heap-buffer-overflow" in asan[1]

def test_multilang_batch1_diagnostics():
    from termbox_runner.classifier import (
        detect_perl_error,
        detect_r_error,
        detect_julia_error,
        detect_scala_error,
        detect_kotlin_error,
        detect_swift_error,
        detect_dart_error,
        detect_lua_error,
        detect_elixir_error,
        detect_clojure_error,
        is_sigxcpu_signal,
        is_sigxfsz_signal,
        is_sigsys_signal,
    )
    assert detect_perl_error("syntax error at test.pl line 5") is not None
    assert detect_r_error("Error: subscript out of bounds") is not None
    assert detect_julia_error("BoundsError: attempt to access 3-element") is not None
    assert detect_scala_error("scala.MatchError: 42") is not None
    assert detect_kotlin_error("KotlinNullPointerException") is not None
    assert detect_swift_error("Fatal error: Index out of range") is not None
    assert detect_dart_error("NoSuchMethodError: method not found") is not None
    assert detect_lua_error("attempt to index a nil value") is not None
    assert detect_elixir_error("FunctionClauseError") is not None
    assert detect_clojure_error("clojure.lang.ArityException: Wrong number of args") is not None
    assert is_sigxcpu_signal(152) is True
    assert is_sigxfsz_signal(153) is True
    assert is_sigsys_signal(159) is True

def test_multilang_batch2_diagnostics():
    from termbox_runner.classifier import (
        detect_erlang_error,
        detect_lisp_error,
        detect_fsharp_error,
        detect_groovy_error,
        detect_ada_error,
        detect_d_error,
        detect_nim_error,
        detect_crystal_error,
        detect_v_error,
        detect_valgrind_violation,
        detect_fortran_error,
        is_sigtrap_signal,
        is_sigabrt_signal,
    )
    assert detect_erlang_error("** Generic server foo terminating") is not None
    assert detect_lisp_error("The variable x is unbound") is not None
    assert detect_fsharp_error("MatchFailureException") is not None
    assert detect_groovy_error("groovy.lang.MissingMethodException") is not None
    assert detect_ada_error("raised CONSTRAINT_ERROR : index out of range") is not None
    assert detect_d_error("core.exception.RangeError") is not None
    assert detect_nim_error("IndexDefect: index out of bounds") is not None
    assert detect_crystal_error("IndexOutOfBoundsError") is not None
    assert detect_v_error("V panic: array index out of range") is not None
    assert detect_valgrind_violation("Invalid read of size 4") is not None
    assert detect_fortran_error("Fortran runtime error: End of file") is not None
    assert is_sigtrap_signal(133) is True
    assert is_sigabrt_signal(134) is True

def test_multilang_batch3_diagnostics():
    from termbox_runner.classifier import (
        detect_racket_error,
        detect_guile_error,
        detect_pascal_error,
        detect_cobol_error,
        detect_gas_assembler_error,
        detect_llvm_crash,
        has_gdb_stacktrace,
        detect_strace_permission_denied,
        has_jvm_thread_dump,
        has_python_warning,
    )
    assert detect_racket_error("contract violation expected: number?") is not None
    assert detect_guile_error("Wrong type argument in position 1") is not None
    assert detect_pascal_error("Runtime error 201 at $00000000") is not None
    assert detect_cobol_error("Subscript out of range") is not None
    assert detect_gas_assembler_error("Assembler messages: Error: junk at end of line") is not None
    assert detect_llvm_crash("LLVM ERROR: out of memory") is not None
    assert has_gdb_stacktrace("#0 0x00000001 in main ()") is True
    assert detect_strace_permission_denied("openat(AT_FDCWD, \"/root\", O_RDONLY) = -1 EPERM (Operation not permitted)") is True
    assert has_jvm_thread_dump('"main" prio=5 tid=0x01 nid=0x02') is True
    assert has_python_warning("UserWarning: experimental feature") is True

def test_classifier_part4_diagnostics():
    from termbox_runner.classifier import (
        extract_typescript_error_code,
        extract_csharp_error_code,
        detect_javac_cannot_find_symbol,
        detect_rust_use_of_moved_value,
        detect_clang_header_not_found,
        detect_gcc_undefined_reference,
        detect_docker_build_failure,
        detect_k8s_oom_killed,
        extract_pytest_assertion_line,
        detect_unbound_local_error,
        detect_attribute_error,
    )
    assert extract_typescript_error_code("app.ts(1,2): error TS2304: Cannot find name 'x'.") == "TS2304"
    assert extract_csharp_error_code("Program.cs(5,10): error CS0103: The name 'foo' does not exist") == "CS0103"
    assert detect_javac_cannot_find_symbol("error: cannot find symbol\n  symbol:   variable x") is True
    assert detect_rust_use_of_moved_value("error[E0382]: use of moved value: `v`") is True
    assert detect_clang_header_not_found("fatal error: 'stdio.h' file not found") is True
    assert detect_gcc_undefined_reference("undefined reference to `main'") is True
    assert detect_docker_build_failure("returned a non-zero code: 1") is True
    assert detect_k8s_oom_killed("Reason: OOMKilled") is True
    assert extract_pytest_assertion_line("  >       assert 1 == 2") == ">       assert 1 == 2"
    assert detect_unbound_local_error("UnboundLocalError: local variable 'x' referenced before assignment") is True
    assert detect_attribute_error("AttributeError: 'NoneType' object has no attribute 'val'") is True


def test_modern_detectors_and_extractors():
    from termbox_runner.classifier import (
        detect_zig_panic,
        detect_ocaml_uncaught_exception,
        detect_haskell_undefined_exception,
        detect_deno_permission_denied,
        detect_bun_out_of_memory,
        detect_vitest_assertion_error,
        detect_playwright_page_crashed,
        extract_cypress_failed_count,
        count_shellcheck_findings,
    )
    assert detect_zig_panic("src/main.zig:12:4: error: panic: integer overflow") is True
    assert detect_ocaml_uncaught_exception("Fatal error: exception Failure(\"not found\")") is True
    assert detect_haskell_undefined_exception("*** Exception: Prelude.undefined") is True
    assert detect_deno_permission_denied("error: PermissionDenied: requires read access to \"file.txt\", run again with --allow-read") is True
    assert detect_bun_out_of_memory("bun: out of memory allocating 1048576 bytes") is True
    assert detect_vitest_assertion_error("FAIL tests/app.test.ts > suite > test\nAssertionError: expected 1 to be 2\n 1 failed | 0 passed") is True
    assert detect_playwright_page_crashed("playwright.TargetPageCrashed: Target crashed") is True
    assert extract_cypress_failed_count("Spec execution finished: 3 failed, 12 passed") == 3
    assert count_shellcheck_findings("line 2:\n  ^-- SC2086 (info): Double quote to prevent globbing") == 1


def test_classifier_scripting_languages():
    from termbox_runner.classifier import (
        detect_ruby_syntax_error,
        detect_php_fatal_error,
        detect_perl_compilation_error,
        detect_elixir_compile_error,
        detect_lua_runtime_error,
        detect_recursion_error,
    )
    assert detect_ruby_syntax_error("test.rb:5: syntax error, unexpected end-of-input") is True
    assert detect_php_fatal_error("PHP Fatal error: Uncaught Error: Call to undefined function") is True
    assert detect_perl_compilation_error("Execution of script.pl aborted due to compilation errors.") is True
    assert detect_elixir_compile_error("** (CompileError) lib/foo.ex: undefined function") is True
    assert detect_lua_runtime_error("lua: test.lua:10: attempt to index a nil value") is True
    assert detect_recursion_error("RecursionError: maximum recursion depth exceeded while calling a Python object") is True


def test_zig_and_rust_e0506():
    from termbox_runner.classifier import detect_zig_compile_error, detect_rust_e0506_error
    assert detect_zig_compile_error("src/main.zig:15:9: error: expected ';' after statement") is True
    assert detect_rust_e0506_error("error[E0506]: cannot assign to `x` because it is borrowed") is True


def test_python_go_and_node_detectors():
    from termbox_runner.classifier import (
        detect_python_memory_error,
        detect_python_key_error,
        detect_python_value_error,
        detect_python_type_error,
        detect_python_import_error,
        detect_go_panic,
        detect_node_unhandled_rejection,
    )
    assert detect_python_memory_error("MemoryError: unable to allocate array") is True
    assert detect_python_key_error("KeyError: 'missing_key'") is True
    assert detect_python_value_error("ValueError: invalid literal for int()") is True
    assert detect_python_type_error("TypeError: unsupported operand type(s)") is True
    assert detect_python_import_error("ModuleNotFoundError: No module named 'foo'") is True
    assert detect_go_panic("panic: runtime error: index out of range\ngoroutine 1 [running]:") is True
    assert detect_node_unhandled_rejection("UnhandledPromiseRejection: Promise rejected") is True


def test_zero_div_file_not_found_npe_and_segfault():
    from termbox_runner.classifier import (
        detect_python_zero_division_error,
        detect_python_file_not_found_error,
        detect_java_null_pointer_exception,
        detect_segfault_message,
    )
    assert detect_python_zero_division_error("ZeroDivisionError: division by zero") is True
    assert detect_python_file_not_found_error("FileNotFoundError: [Errno 2] No such file") is True
    assert detect_java_null_pointer_exception("Exception in thread main java.lang.NullPointerException") is True
    assert detect_segfault_message("Segmentation fault (core dumped)") is True


def test_index_syntax_java_oom_and_rust_panic():
    from termbox_runner.classifier import (
        detect_python_index_error,
        detect_python_syntax_error,
        detect_python_indentation_error,
        detect_java_oom_error,
        detect_node_reference_error,
        detect_node_type_error,
        detect_rust_thread_panic,
    )
    assert detect_python_index_error("IndexError: list index out of range") is True
    assert detect_python_syntax_error("SyntaxError: invalid syntax") is True
    assert detect_python_indentation_error("IndentationError: unexpected indent") is True
    assert detect_java_oom_error("java.lang.OutOfMemoryError: Java heap space") is True
    assert detect_node_reference_error("ReferenceError: x is not defined") is True
    assert detect_node_type_error("TypeError: foo is not a function") is True
    assert detect_rust_thread_panic("thread 'main' panicked at 'index out of bounds'") is True


def test_batch_54_error_detectors():
    from termbox_runner.classifier import (
        detect_python_name_error,
        detect_python_lookup_error,
        detect_python_runtime_error,
        detect_python_timeout_error,
        detect_java_class_not_found,
        detect_java_illegal_argument,
        detect_go_nil_pointer,
        is_go_deadlock_fatal_error,
        detect_node_syntax_error,
        detect_docker_pull_denied,
    )
    assert detect_python_name_error("NameError: name 'x' is not defined") is True
    assert detect_python_lookup_error("LookupError: unknown encoding") is True
    assert detect_python_runtime_error("RuntimeError: event loop is closed") is True
    assert detect_python_timeout_error("TimeoutError: operation timed out") is True
    assert detect_java_class_not_found("java.lang.ClassNotFoundException: com.Main") is True
    assert detect_java_illegal_argument("java.lang.IllegalArgumentException: bad arg") is True
    assert detect_go_nil_pointer("panic: runtime error: invalid memory address or nil pointer dereference") is True
    assert is_go_deadlock_fatal_error("fatal error: all goroutines are asleep - deadlock!") is True
    assert detect_node_syntax_error("SyntaxError: Unexpected token '}'") is True
    assert detect_docker_pull_denied("Error response from daemon: pull access denied for secret/img") is True


def test_batch_154_python_and_java_detectors():
    from termbox_runner.classifier import (
        detect_python_os_error,
        detect_python_io_error,
        detect_python_eof_error,
        detect_python_overflow_error,
        detect_python_unicode_decode_error,
        detect_python_unicode_encode_error,
        detect_python_not_implemented_error,
        detect_python_assertion_error_text,
        detect_java_stack_overflow,
        detect_java_index_out_of_bounds,
        detect_java_concurrent_modification,
    )
    assert detect_python_os_error("OSError: [Errno 22] Invalid argument") is True
    assert detect_python_io_error("IOError: stream closed") is True
    assert detect_python_eof_error("EOFError: EOF when reading a line") is True
    assert detect_python_overflow_error("OverflowError: math range error") is True
    assert detect_python_unicode_decode_error("UnicodeDecodeError: 'utf-8' codec") is True
    assert detect_python_unicode_encode_error("UnicodeEncodeError: 'ascii' codec") is True
    assert detect_python_not_implemented_error("NotImplementedError") is True
    assert detect_python_assertion_error_text("AssertionError: mismatch") is True
    assert detect_java_stack_overflow("java.lang.StackOverflowError") is True
    assert detect_java_index_out_of_bounds("java.lang.ArrayIndexOutOfBoundsException: 5") is True
    assert detect_java_concurrent_modification("java.util.ConcurrentModificationException") is True


def test_batch_154_go_node_rust_cpp_and_infra_detectors():
    from termbox_runner.classifier import (
        detect_go_index_out_of_range,
        detect_go_concurrent_map_write,
        detect_go_stack_overflow,
        detect_node_range_error,
        detect_node_module_not_found,
        detect_rust_unwrap_panic,
        detect_rust_lifetime_error,
        detect_cpp_std_bad_alloc,
        detect_cpp_pure_virtual_call,
        detect_sql_syntax_error,
        detect_sqlite_locked_error,
        detect_network_connection_refused,
        detect_dns_resolution_failure,
        detect_disk_space_exhausted,
    )
    assert detect_go_index_out_of_range("panic: runtime error: index out of range [3] with length 2") is True
    assert detect_go_concurrent_map_write("fatal error: concurrent map writes") is True
    assert detect_go_stack_overflow("runtime: goroutine stack exceeds 1000000000-byte limit") is True
    assert detect_node_range_error("RangeError: Maximum call stack size exceeded") is True
    assert detect_node_module_not_found("Error: Cannot find module 'express'") is True
    assert detect_rust_unwrap_panic("called `Option::unwrap()` on a `None` value") is True
    assert detect_rust_lifetime_error("`x` does not live long enough") is True
    assert detect_cpp_std_bad_alloc("terminate called after throwing an instance of 'std::bad_alloc'") is True
    assert detect_cpp_pure_virtual_call("pure virtual method called") is True
    assert detect_sql_syntax_error("ERROR: syntax error at or near \"FROM\"") is True
    assert detect_sqlite_locked_error("sqlite3.OperationalError: database is locked") is True
    assert detect_network_connection_refused("ConnectionRefusedError: [Errno 111] Connection refused") is True
    assert detect_dns_resolution_failure("Temporary failure in name resolution") is True
    assert detect_disk_space_exhausted("OSError: [Errno 28] No space left on device") is True


def test_batch_33_error_detectors():
    from termbox_runner.classifier import (
        detect_python_broken_pipe_error,
        detect_python_is_a_directory_error,
        detect_python_blocking_io_error,
        detect_rust_index_out_of_bounds,
        detect_go_context_deadline_exceeded,
        detect_node_heap_oom,
    )
    assert detect_python_broken_pipe_error("BrokenPipeError: [Errno 32] Broken pipe") is True
    assert detect_python_is_a_directory_error("IsADirectoryError: [Errno 21] Is a directory") is True
    assert detect_python_blocking_io_error("BlockingIOError: [Errno 11] Resource temporarily unavailable") is True
    assert detect_rust_index_out_of_bounds("index out of bounds: the len is 3 but the index is 5") is True
    assert detect_go_context_deadline_exceeded("Get http://localhost: context deadline exceeded") is True
    assert detect_node_heap_oom("FATAL ERROR: Reached heap limit Allocation failed - JavaScript heap out of memory") is True


def test_batch_253_python_http_and_docker_detectors():
    from termbox_runner.classifier import (
        extract_python_missing_module,
        extract_python_missing_file,
        detect_python_connection_error,
        detect_python_broken_resource_error,
        detect_python_cancelled_error,
        detect_python_deprecation_warning,
        detect_python_resource_warning,
        detect_python_json_decode_error,
        detect_pydantic_validation_error,
        detect_fastapi_http_exception,
        detect_sqlalchemy_operational_error,
        detect_sqlalchemy_integrity_error,
        detect_http_429_rate_limit,
        detect_http_502_bad_gateway,
        detect_http_503_unavailable,
        detect_http_504_gateway_timeout,
        detect_ssl_cert_verify_failed,
        detect_tls_handshake_timeout,
        detect_docker_daemon_unreachable,
        detect_docker_oom_killed_flag,
        detect_docker_no_such_image,
        detect_docker_port_allocated,
    )
    assert extract_python_missing_module("ModuleNotFoundError: No module named 'pydantic'") == "pydantic"
    assert extract_python_missing_file("FileNotFoundError: [Errno 2] No such file or directory: 'cfg.yaml'") == "cfg.yaml"
    assert detect_python_connection_error("ConnectionResetError: [Errno 104]") is True
    assert detect_python_broken_resource_error("anyio.BrokenResourceError") is True
    assert detect_python_cancelled_error("asyncio.exceptions.CancelledError") is True
    assert detect_python_deprecation_warning("DeprecationWarning: deprecated") is True
    assert detect_python_resource_warning("ResourceWarning: unclosed file") is True
    assert detect_python_json_decode_error("json.decoder.JSONDecodeError: Expecting value") is True
    assert detect_pydantic_validation_error("1 validation error for TaskSubmission") is True
    assert detect_fastapi_http_exception("fastapi.exceptions.HTTPException: 404") is True
    assert detect_sqlalchemy_operational_error("sqlalchemy.exc.OperationalError: no such table") is True
    assert detect_sqlalchemy_integrity_error("sqlalchemy.exc.IntegrityError: UNIQUE constraint") is True
    assert detect_http_429_rate_limit("HTTP 429 Too Many Requests") is True
    assert detect_http_502_bad_gateway("502 Bad Gateway") is True
    assert detect_http_503_unavailable("503 Service Unavailable") is True
    assert detect_http_504_gateway_timeout("504 Gateway Timeout") is True
    assert detect_ssl_cert_verify_failed("[SSL: CERTIFICATE_VERIFY_FAILED]") is True
    assert detect_tls_handshake_timeout("net/http: TLS handshake timeout") is True
    assert detect_docker_daemon_unreachable("Cannot connect to the Docker daemon at unix:///var/run/docker.sock") is True
    assert detect_docker_oom_killed_flag("State: OOMKilled=true") is True
    assert detect_docker_no_such_image("Error: No such image: missing:1.0") is True
    assert detect_docker_port_allocated("Bind for 0.0.0.0:8000 failed: port is already allocated") is True


def test_batch_253_git_pkg_rust_go_ts_and_posix_detectors():
    from termbox_runner.classifier import (
        detect_git_merge_conflict_markers,
        detect_git_detached_head,
        detect_npm_eresolve_conflict,
        detect_npm_missing_package_json,
        detect_pip_resolution_impossible,
        detect_cargo_lock_outdated,
        detect_rust_trait_not_satisfied,
        detect_go_undefined_symbol,
        detect_go_unused_import,
        detect_go_unused_variable,
        detect_ts_property_missing,
        detect_ts_implicit_any,
        detect_java_no_such_method,
        detect_java_no_class_def_found,
        detect_sigbus_error,
        detect_sigfpe_error,
        detect_eacces_error,
        detect_emfile_too_many_open_files,
        detect_eaddrinuse_error,
    )
    assert detect_git_merge_conflict_markers("<<<<<<< HEAD\na\n=======\nb\n>>>>>>> feat") is True
    assert detect_git_detached_head("Note: You are in 'detached HEAD' state.") is True
    assert detect_npm_eresolve_conflict("npm ERR! code ERESOLVE") is True
    assert detect_npm_missing_package_json("npm ERR! enoent Could not read package.json") is True
    assert detect_pip_resolution_impossible("ERROR: ResolutionImpossible") is True
    assert detect_cargo_lock_outdated("error: the lock file Cargo.lock needs to be updated but --locked was passed") is True
    assert detect_rust_trait_not_satisfied("the trait bound `Foo: Clone` is not satisfied") is True
    assert detect_go_undefined_symbol("main.go:12:5: undefined: foo") is True
    assert detect_go_unused_import("main.go:4:2: \"fmt\" imported and not used") is True
    assert detect_go_unused_variable("x declared and not used") is True
    assert detect_ts_property_missing("error TS2339: Property 'x' does not exist on type 'Y'") is True
    assert detect_ts_implicit_any("error TS7006: Parameter 'x' implicitly has an 'any' type") is True
    assert detect_java_no_such_method("java.lang.NoSuchMethodError: main") is True
    assert detect_java_no_class_def_found("java.lang.NoClassDefFoundError: App") is True
    assert detect_sigbus_error("Bus error (core dumped)") is True
    assert detect_sigfpe_error("Floating point exception (core dumped)") is True
    assert detect_eacces_error("EACCES: permission denied") is True
    assert detect_emfile_too_many_open_files("OSError: [Errno 24] Too many open files") is True
    assert detect_eaddrinuse_error("OSError: [Errno 98] Address already in use") is True


def test_batch_54_v19_classifiers():
    from termbox_runner.classifier import (
        detect_python_memory_traceback,
        count_recursion_frames,
        detect_python_system_exit,
        detect_python_keyboard_interrupt,
        detect_python_generator_exit,
        detect_java_illegal_state,
        detect_java_arithmetic_exception,
        detect_go_fatal_throw,
        detect_rust_e0499_error,
        detect_rust_e0505_error,
    )
    assert detect_python_memory_traceback("Traceback (most recent call last):\nMemoryError") is True
    assert count_recursion_frames('  File "a.py", line 1\n  File "b.py", line 2') == 2
    assert detect_python_system_exit("SystemExit: 1") is True
    assert detect_python_keyboard_interrupt("KeyboardInterrupt") is True
    assert detect_python_generator_exit("GeneratorExit") is True
    assert detect_java_illegal_state("java.lang.IllegalStateException: closed") is True
    assert detect_java_arithmetic_exception("java.lang.ArithmeticException: / by zero") is True
    assert detect_go_fatal_throw("fatal error: runtime.throw called") is True
    assert detect_rust_e0499_error("error[E0499]: cannot borrow `x` as mutable more than once") is True
    assert detect_rust_e0505_error("error[E0505]: cannot move out of `x` because it is borrowed") is True


def test_batch_78_v20_classifiers():
    from termbox_runner.classifier import (
        detect_python_stop_async_iteration,
        detect_python_buffer_error,
        detect_python_arithmetic_error,
        detect_python_weakref_error,
        detect_python_tab_error,
        detect_java_unsupported_operation,
        detect_java_number_format,
        detect_go_divide_by_zero,
        detect_go_slice_bounds_panic,
        detect_rust_e0596_error,
        detect_rust_e0308_error,
        detect_node_uri_error,
        detect_node_ipc_closed,
        detect_posix_epipe_error,
    )
    assert detect_python_stop_async_iteration("StopAsyncIteration") is True
    assert detect_python_buffer_error("BufferError: existing exports") is True
    assert detect_python_arithmetic_error("FloatingPointError: invalid") is True
    assert detect_python_weakref_error("ReferenceError: weakly-referenced object no longer exists") is True
    assert detect_python_tab_error("TabError: inconsistent use of tabs and spaces") is True
    assert detect_java_unsupported_operation("java.lang.UnsupportedOperationException") is True
    assert detect_java_number_format("java.lang.NumberFormatException: For input") is True
    assert detect_go_divide_by_zero("panic: runtime error: integer divide by zero") is True
    assert detect_go_slice_bounds_panic("panic: runtime error: slice bounds out of range") is True
    assert detect_rust_e0596_error("error[E0596]: cannot borrow `x` as mutable") is True
    assert detect_rust_e0308_error("error[E0308]: mismatched types") is True
    assert detect_node_uri_error("URIError: URI malformed") is True
    assert detect_node_ipc_closed("Error [ERR_IPC_CHANNEL_CLOSED]: Channel closed") is True
    assert detect_posix_epipe_error("BrokenPipeError: [Errno 32] Broken pipe") is True


def test_batch_89_v21_classifiers():
    from termbox_runner.classifier import (
        detect_python_child_process_error,
        detect_python_process_lookup_error,
        detect_python_file_exists_error,
        detect_python_not_a_directory_error,
        detect_python_interrupted_error,
        detect_python_future_warning,
        detect_python_syntax_warning,
        detect_java_security_exception,
        detect_java_interrupted_exception,
        detect_go_closed_channel_send,
        detect_go_close_closed_channel,
        detect_rust_e0425_error,
        detect_rust_e0433_error,
        detect_node_eval_error,
        detect_node_headers_sent_error,
        detect_posix_etimedout_error,
    )
    assert detect_python_child_process_error("ChildProcessError: failed") is True
    assert detect_python_process_lookup_error("ProcessLookupError: [Errno 3]") is True
    assert detect_python_file_exists_error("FileExistsError: [Errno 17]") is True
    assert detect_python_not_a_directory_error("NotADirectoryError: [Errno 20]") is True
    assert detect_python_interrupted_error("InterruptedError: [Errno 4]") is True
    assert detect_python_future_warning("FutureWarning: behavior will change") is True
    assert detect_python_syntax_warning("SyntaxWarning: invalid escape sequence") is True
    assert detect_java_security_exception("java.lang.SecurityException: denied") is True
    assert detect_java_interrupted_exception("java.lang.InterruptedException") is True
    assert detect_go_closed_channel_send("panic: send on closed channel") is True
    assert detect_go_close_closed_channel("panic: close of closed channel") is True
    assert detect_rust_e0425_error("error[E0425]: cannot find value `x` in this scope") is True
    assert detect_rust_e0433_error("error[E0433]: failed to resolve: use of undeclared crate") is True
    assert detect_node_eval_error("EvalError: illegal eval") is True
    assert detect_node_headers_sent_error("Error [ERR_HTTP_HEADERS_SENT]: Cannot set headers") is True
    assert detect_posix_etimedout_error("Error: connect ETIMEDOUT") is True
