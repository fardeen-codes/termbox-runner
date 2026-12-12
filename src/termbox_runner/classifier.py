"""Deterministic failure-mode classification for sandboxed executions."""

from typing import List, Optional, Tuple
from termbox_runner.models import CommandStep, FailureMode, StepResult


def extract_diagnostic_summary(output: str, max_lines: int = 4) -> str:
    """Extract a concise diagnostic summary from output logs."""
    if not output:
        return ""
    lines = [line.strip() for line in output.strip().splitlines() if line.strip()]
    if not lines:
        return ""
    # Return last few non-empty lines which typically contain the root error or assertion
    summary = " | ".join(lines[-max_lines:])
    if len(summary) > 240:
        summary = summary[:237] + "..."
    return summary


def detect_jvm_exception(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Detect Java / JVM fatal errors such as OutOfMemoryError or NullPointerException."""
    lowered = combined_output.lower()
    if "java.lang.outofmemoryerror" in lowered:
        return FailureMode.OOM_KILLED, "JVM heap exhausted (java.lang.OutOfMemoryError)."
    if "java.lang.stackoverflowerror" in lowered:
        return FailureMode.RUNTIME_ERROR, "JVM stack overflow (java.lang.StackOverflowError)."
    if "java.lang.nullpointerexception" in lowered:
        return FailureMode.RUNTIME_ERROR, "Java NullPointerException encountered."
    return None


def classify_run(
    steps: List[StepResult],
    container_oom: bool = False,
    run_timed_out: bool = False,
    timeout_seconds: Optional[float] = None,
) -> Tuple[FailureMode, str]:
    """Deterministically classify the outcome of a sandboxed execution.

    Classification precedence (highest to lowest):
    1. TIMEOUT: Wall-clock timeout exceeded or step timeout detected (exit code 124 or timed_out flag).
    2. OOM_KILLED: Container OOM signal, oom_killed flag, or exit code 137 (SIGKILL) under memory pressure.
    3. SETUP_ERROR: Setup command failed with non-zero exit code.
    4. ASSERTION_FAILED: Verifier command failed (e.g. pytest assertion failure) or explicit assertion failure.
    5. RUNTIME_ERROR: Main command failed with non-zero exit code.
    6. PASSED: All executed steps completed with exit code 0.
    """
    # 1. TIMEOUT Check
    if run_timed_out:
        t_msg = f" after {timeout_seconds}s" if timeout_seconds else ""
        return FailureMode.TIMEOUT, f"Execution exceeded hard wall-clock timeout{t_msg}."

    for step in steps:
        if step.timed_out or step.exit_code == 124:
            return (
                FailureMode.TIMEOUT,
                f"Step '{step.step.value}' timed out during execution.",
            )

    # 2. OOM_KILLED Check
    if container_oom:
        return FailureMode.OOM_KILLED, "Container was terminated by Docker Out-Of-Memory (OOM) killer."

    for step in steps:
        if step.exit_code == 139:
            return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' crashed with Segmentation Fault (SIGSEGV, exit code 139)."
        if step.exit_code == 132:
            return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' crashed with Illegal Instruction (SIGILL, exit code 132)."
        if step.exit_code == 135:
            return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' crashed with Bus Error (SIGBUS, exit code 135)."
        if step.exit_code == 136:
            return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' crashed with Floating Point Exception (SIGFPE, exit code 136)."
        if step.exit_code == 126:
            mode = FailureMode.SETUP_ERROR if step.step == CommandStep.SETUP else FailureMode.RUNTIME_ERROR
            return mode, f"Step '{step.step.value}' permission denied or command not executable (exit code 126)."
        if step.exit_code == 127:
            mode = FailureMode.SETUP_ERROR if step.step == CommandStep.SETUP else FailureMode.RUNTIME_ERROR
            return mode, f"Step '{step.step.value}' command not found or binary missing (exit code 127)."

    for step in steps:
        if step.oom_killed:
            return (
                FailureMode.OOM_KILLED,
                f"Step '{step.step.value}' terminated due to out-of-memory (OOM) condition.",
            )
        # Check for Python recursion limit
        if "recursionerror: maximum recursion depth exceeded" in (step.stderr + " " + step.stdout).lower():
            return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' exceeded maximum recursion depth (RecursionError)."

        # Check for missing Python module
        if "modulenotfounderror: no module named" in (step.stderr + " " + step.stdout).lower():
            diag = extract_diagnostic_summary(step.stderr or step.stdout)
            mode = FailureMode.SETUP_ERROR if step.step == CommandStep.SETUP else FailureMode.RUNTIME_ERROR
            return mode, f"Step '{step.step.value}' missing dependency: {diag}"

        # Check for division by zero
        if "zerodivisionerror: division by zero" in (step.stderr + " " + step.stdout).lower():
            return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' crashed with ZeroDivisionError: division by zero."

        # Check for index or key lookup error
        if "indexerror: list index out of range" in (step.stderr + " " + step.stdout).lower() or "keyerror:" in (step.stderr + " " + step.stdout).lower():
            return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' crashed with Index or Key lookup failure."

        # Check for syntax error in Python code
        if "syntaxerror: invalid syntax" in (step.stderr + " " + step.stdout).lower():
            mode = FailureMode.SETUP_ERROR if step.step == CommandStep.SETUP else FailureMode.RUNTIME_ERROR
            return mode, f"Step '{step.step.value}' failed with Python SyntaxError."

        # Check for indentation error
        if "indentationerror:" in (step.stderr + " " + step.stdout).lower():
            mode = FailureMode.SETUP_ERROR if step.step == CommandStep.SETUP else FailureMode.RUNTIME_ERROR
            return mode, f"Step '{step.step.value}' failed with IndentationError."

        # Check for type error
        if "typeerror:" in (step.stderr + " " + step.stdout).lower():
            return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' failed with TypeError."

        # Check for subprocess timeout
        if "timeoutexpired:" in (step.stderr + " " + step.stdout).lower():
            return FailureMode.TIMEOUT, f"Step '{step.step.value}' subprocess timed out (TimeoutExpired)."

        # Check for git merge conflict markers
        if "conflict (content): merge conflict in" in (step.stderr + " " + step.stdout).lower():
            return FailureMode.SETUP_ERROR, "Git merge conflict encountered while preparing patch."

        if 'cannot borrow' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' failed with Rust borrow checker error."
        if 'error[e0425]' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' failed with Rust unresolved name error (E0425)."
        if 'error[e0308]' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' failed with Rust mismatched types error (E0308)."
        if 'panic: runtime error: invalid memory address or nil pointer' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' crashed with Go nil pointer dereference panic."
        if 'fatal error: concurrent map read and map write' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' crashed with Go concurrent map access panic."
        if 'panic: runtime error: index out of range' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' crashed with Go slice index out of range panic."
        if 'unhandledpromiserejection' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' crashed with Node.js UnhandledPromiseRejection."
        if 'cannot find module' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.SETUP_ERROR if step.step == CommandStep.SETUP else FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' failed with Node.js module resolution failure."
        if 'rangeerror: maximum call stack size exceeded' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' crashed with Node.js call stack overflow."
        if 'std::bad_alloc' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.OOM_KILLED, f"Step '{step.step.value}' threw C++ std::bad_alloc exception."
        if 'std::out_of_range' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' threw C++ std::out_of_range exception."
        if 'assertion failed:' in (step.stderr + ' ' + step.stdout).lower() or 'assert(' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.ASSERTION_FAILED, f"Step '{step.step.value}' failed C/C++ assertion."
        if step.exit_code == 130: return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' terminated by user interrupt (SIGINT, exit 130)."
        if step.exit_code == 141: return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' broken pipe (SIGPIPE, exit 141)."
        if step.exit_code == 143: return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' received graceful termination (SIGTERM, exit 143)."
        if 'errors during collection' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.SETUP_ERROR, f"Step '{step.step.value}' failed during Pytest test collection."
        if 'fixture' in (step.stderr + ' ' + step.stdout).lower() and 'not found' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.SETUP_ERROR, f"Step '{step.step.value}' failed resolving Pytest test fixture."
        if 'unrecognized arguments:' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.SETUP_ERROR, f"Step '{step.step.value}' failed with CLI argument parsing error."
        if 'no space left on device' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' failed with disk quota exceeded (ENOSPC)."
        if 'cannot allocate memory' in (step.stderr + ' ' + step.stdout).lower() or 'resource temporarily unavailable' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' failed with process/fork resource limit (EAGAIN)."
        if 'connection refused' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' network connection refused (ECONNREFUSED)."
        if 'network is unreachable' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' network unreachable (ENETUNREACH)."
        if 'exec format error' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.SETUP_ERROR, f"Step '{step.step.value}' binary architecture incompatible (Exec format error)."
        if 'error while loading shared libraries:' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.SETUP_ERROR, f"Step '{step.step.value}' missing dynamically linked library (.so)."
        if 'core dumped' in (step.stderr + ' ' + step.stdout).lower(): return FailureMode.RUNTIME_ERROR, f"Step '{step.step.value}' process dumped core."
        if 'killed' in (step.stderr + ' ' + step.stdout).lower() and step.exit_code == 137: return FailureMode.OOM_KILLED, f"Step '{step.step.value}' was killed by host kernel (SIGKILL 137)."
        jvm_diag = detect_jvm_exception(step.stderr + " " + step.stdout)
        if jvm_diag:
            mode, msg = jvm_diag
            return mode, f"Step '{step.step.value}' {msg}"
        # Exit code 137 = 128 + 9 (SIGKILL), often OOM when not explicitly timed out
        if step.exit_code == 137:
            combined = (step.stderr + " " + step.stdout).lower()
            if "killed" in combined or "out of memory" in combined or "oom" in combined or not step.timed_out:
                return (
                    FailureMode.OOM_KILLED,
                    f"Step '{step.step.value}' received SIGKILL (exit code 137), likely OOM killed.",
                )

    # Find step results by type
    step_map = {step.step: step for step in steps}

    # 3. SETUP_ERROR Check
    setup_step = step_map.get(CommandStep.SETUP)
    if setup_step and setup_step.exit_code not in (0, None):
        err = extract_diagnostic_summary(setup_step.stderr or setup_step.stdout)
        reason = f"Setup command failed with exit code {setup_step.exit_code}."
        if err:
            reason += f" Details: {err}"
        return FailureMode.SETUP_ERROR, reason

    # 4. ASSERTION_FAILED Check
    # Priority: Verifier step failure represents test / assertion failure
    verifier_step = step_map.get(CommandStep.VERIFIER)
    if verifier_step and verifier_step.exit_code not in (0, None):
        diag = extract_diagnostic_summary(verifier_step.stdout or verifier_step.stderr)
        reason = f"Verifier assertion/evaluation failed with exit code {verifier_step.exit_code}."
        if diag:
            reason += f" Details: {diag}"
        return FailureMode.ASSERTION_FAILED, reason

    # 5. RUNTIME_ERROR Check
    main_step = step_map.get(CommandStep.MAIN)
    if main_step and main_step.exit_code not in (0, None):
        output = main_step.stderr or main_step.stdout
        # If no separate verifier was provided and main step failed with AssertionError or pytest failure
        lower_out = output.lower()
        if (
            not verifier_step
            and ("assertionerror" in lower_out or "assert " in lower_out or "failed (" in lower_out or "pytest" in main_step.command.lower())
        ):
            diag = extract_diagnostic_summary(output)
            reason = f"Task assertion failed in main command with exit code {main_step.exit_code}."
            if diag:
                reason += f" Details: {diag}"
            return FailureMode.ASSERTION_FAILED, reason

        diag = extract_diagnostic_summary(output)
        reason = f"Main command terminated with runtime error (exit code {main_step.exit_code})."
        if diag:
            reason += f" Details: {diag}"
        return FailureMode.RUNTIME_ERROR, reason

    # If any other step had non-zero exit code
    for step in steps:
        if step.exit_code not in (0, None):
            diag = extract_diagnostic_summary(step.stderr or step.stdout)
            return (
                FailureMode.RUNTIME_ERROR,
                f"Step '{step.step.value}' failed with exit code {step.exit_code}. Details: {diag}",
            )

    # 6. PASSED
    return FailureMode.PASSED, "All sandbox commands completed successfully."


def describe_signal(exit_code: int) -> Optional[str]:
    """Return the human-readable POSIX signal name for exit codes > 128."""
    if exit_code <= 128:
        return None
    sig = exit_code - 128
    signals = {
        1: "SIGHUP", 2: "SIGINT", 3: "SIGQUIT", 4: "SIGILL", 6: "SIGABRT",
        8: "SIGFPE", 9: "SIGKILL", 11: "SIGSEGV", 13: "SIGPIPE", 14: "SIGALRM", 15: "SIGTERM"
    }
    return signals.get(sig, f"SIG#{sig}")

def get_failure_severity(failure_mode: Optional[FailureMode]) -> str:
    """Assign alert severity (CRITICAL, HIGH, MEDIUM, LOW, INFO) to failure mode."""
    if not failure_mode or failure_mode == FailureMode.PASSED:
        return "INFO"
    severities = {
        FailureMode.OOM_KILLED: "CRITICAL",
        FailureMode.TIMEOUT: "HIGH",
        FailureMode.SETUP_ERROR: "MEDIUM",
        FailureMode.ASSERTION_FAILED: "LOW",
        FailureMode.RUNTIME_ERROR: "LOW",
    }
    return severities.get(failure_mode, "MEDIUM")

def extract_stacktrace_snippet(stderr_text: str, max_lines: int = 6) -> str:
    """Extract innermost Python stacktrace frames from stderr."""
    lines = stderr_text.splitlines()
    frames = [line for line in lines if "File \"" in line or "line " in line]
    return "\n".join(frames[-max_lines:]) if frames else ""

def get_diagnostic_action_hint(mode: FailureMode) -> str:
    hints = {FailureMode.OOM_KILLED: 'Increase container mem_limit in limits', FailureMode.TIMEOUT: 'Increase timeout_seconds in limits', FailureMode.SETUP_ERROR: 'Check dependency installation in setup_cmd'}
    return hints.get(mode, 'Inspect command execution logs')
def get_failure_mode_doc_url(mode: FailureMode) -> str:
    return f'https://github.com/fardeen-codes/termbox-runner/docs/failures#{mode.value.lower()}'
def clean_error_prefix(text: str) -> str:
    return text.lstrip(' \t\n')


def format_fatal_signal_summary(exit_code: Optional[int]) -> Optional[str]:
    """Return a descriptive explanation of standard Linux fatal signals."""
    if not exit_code or exit_code <= 128:
        return None
    sig = exit_code - 128
    descriptions = {
        6: "Aborted (SIGABRT): Process called abort() or assertion failed.",
        8: "Floating Point Exception (SIGFPE): Arithmetic overflow or divide by zero.",
        9: "Killed (SIGKILL): Hard termination by OS kernel (often OOM killer).",
        11: "Segmentation Fault (SIGSEGV): Invalid memory reference or memory corruption.",
        13: "Broken Pipe (SIGPIPE): Write to pipe with no readers.",
        14: "Alarm Clock (SIGALRM): Timed out waiting for timer signal.",
        15: "Terminated (SIGTERM): Graceful termination request received.",
    }
    return descriptions.get(sig, f"Signal {sig} terminated process.")

def detect_ruby_exception(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Ruby runtime exceptions such as NameError, NoMethodError, or LoadError."""
    lowered = combined_output.lower()
    if "nomethoderror" in lowered:
        return FailureMode.RUNTIME_ERROR, "Ruby NoMethodError encountered."
    if "nameerror" in lowered:
        return FailureMode.RUNTIME_ERROR, "Ruby NameError uninitialized constant."
    if "loaderror" in lowered:
        return FailureMode.SETUP_ERROR, "Ruby LoadError missing gem or dependency."
    return None

def detect_php_fatal_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract PHP fatal runtime errors and parse errors."""
    lowered = combined_output.lower()
    if "fatal error: uncaught error:" in lowered or "fatal error: uncaught exception" in lowered:
        return FailureMode.RUNTIME_ERROR, "PHP uncaught fatal exception."
    if "parse error: syntax error" in lowered:
        return FailureMode.RUNTIME_ERROR, "PHP parse syntax error."
    return None

def extract_rust_panic_message(stderr_text: str) -> Optional[str]:
    """Extract panic location and message from Rust backtrace output."""
    for line in stderr_text.splitlines():
        if "panicked at " in line:
            return line.strip()
    return None

def detect_go_deadlock(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Detect Go fatal runtime deadlock where all goroutines are asleep."""
    if "fatal error: all goroutines are asleep - deadlock!" in combined_output.lower():
        return FailureMode.RUNTIME_ERROR, "Go concurrency deadlock (all goroutines asleep)."
    return None

def detect_haskell_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Detect Haskell GHC type or syntax errors."""
    lowered = combined_output.lower()
    if "couldn't match expected type" in lowered:
        return FailureMode.RUNTIME_ERROR, "Haskell type mismatch error."
    if "parse error on input" in lowered:
        return FailureMode.RUNTIME_ERROR, "Haskell syntax parse error."
    return None

def detect_ocaml_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Detect OCaml fatal runtime exceptions."""
    lowered = combined_output.lower()
    if "fatal error: exception" in lowered:
        return FailureMode.RUNTIME_ERROR, "OCaml unhandled fatal exception."
    if "syntax error" in lowered and "ocaml" in lowered:
        return FailureMode.RUNTIME_ERROR, "OCaml syntax error."
    return None

def detect_zig_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Detect Zig panic or compiler error."""
    lowered = combined_output.lower()
    if "panic: reached unreachable code" in lowered or "thread panicked" in lowered and "zig" in lowered:
        return FailureMode.RUNTIME_ERROR, "Zig unreachable code reached panic."
    if "error: expected type" in lowered and ".zig:" in lowered:
        return FailureMode.RUNTIME_ERROR, "Zig type mismatch compile error."
    return None

def detect_asan_violation(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Detect LLVM AddressSanitizer (ASan) memory safety violations."""
    lowered = combined_output.lower()
    if "addresssanitizer: heap-buffer-overflow" in lowered:
        return FailureMode.RUNTIME_ERROR, "AddressSanitizer: heap-buffer-overflow detected."
    if "addresssanitizer: use-after-free" in lowered:
        return FailureMode.RUNTIME_ERROR, "AddressSanitizer: use-after-free detected."
    if "leakspan: detected memory leaks" in lowered or "detected memory leaks" in lowered:
        return FailureMode.RUNTIME_ERROR, "AddressSanitizer: memory leak detected."
    return None

def detect_perl_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Perl runtime die or compilation errors."""
    lowered = combined_output.lower()
    if "syntax error at " in lowered and ".pl line" in lowered:
        return FailureMode.RUNTIME_ERROR, "Perl syntax error encountered."
    if "can't locate " in lowered and ".pm in @inc" in lowered:
        return FailureMode.SETUP_ERROR, "Perl missing module dependency."
    if "died at " in lowered:
        return FailureMode.RUNTIME_ERROR, "Perl fatal die exception."
    return None

def detect_r_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract R runtime errors such as subscript out of bounds or stop()."""
    lowered = combined_output.lower()
    if "error: subscript out of bounds" in lowered:
        return FailureMode.RUNTIME_ERROR, "R subscript out of bounds error."
    if "error in " in lowered and "could not find function" in lowered:
        return FailureMode.RUNTIME_ERROR, "R undefined function error."
    return None

def detect_julia_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Julia BoundsError, MethodError, or UndefVarError."""
    lowered = combined_output.lower()
    if "boundserror: attempt to access" in lowered:
        return FailureMode.RUNTIME_ERROR, "Julia BoundsError encountered."
    if "methoderror: no method matching" in lowered:
        return FailureMode.RUNTIME_ERROR, "Julia MethodError encountered."
    if "undefvarerror:" in lowered:
        return FailureMode.RUNTIME_ERROR, "Julia UndefVarError encountered."
    return None

def detect_scala_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Scala pattern matching errors."""
    lowered = combined_output.lower()
    if "scala.matcherror" in lowered:
        return FailureMode.RUNTIME_ERROR, "Scala MatchError pattern mismatch."
    if "java.lang.classcastexception" in lowered:
        return FailureMode.RUNTIME_ERROR, "Scala/JVM ClassCastException."
    return None

def detect_kotlin_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Kotlin specific runtime exceptions."""
    lowered = combined_output.lower()
    if "kotlinnullpointerexception" in lowered:
        return FailureMode.RUNTIME_ERROR, "KotlinNullPointerException encountered."
    if "uninitializedpropertyaccessexception" in lowered:
        return FailureMode.RUNTIME_ERROR, "Kotlin UninitializedPropertyAccessException."
    return None

def detect_swift_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Swift runtime fatalErrors."""
    lowered = combined_output.lower()
    if "fatal error: index out of range" in lowered:
        return FailureMode.RUNTIME_ERROR, "Swift fatal error: index out of range."
    if "fatal error: unexpectedly found nil" in lowered:
        return FailureMode.RUNTIME_ERROR, "Swift unwrapping optional nil value."
    return None

def detect_dart_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Dart runtime exceptions."""
    lowered = combined_output.lower()
    if "nosuchmethoderror:" in lowered:
        return FailureMode.RUNTIME_ERROR, "Dart NoSuchMethodError."
    if "rangeerror (index):" in lowered:
        return FailureMode.RUNTIME_ERROR, "Dart RangeError index out of range."
    return None

def detect_lua_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Lua table nil index runtime error."""
    lowered = combined_output.lower()
    if "attempt to index a nil value" in lowered:
        return FailureMode.RUNTIME_ERROR, "Lua attempt to index nil value."
    if "attempt to call a nil value" in lowered:
        return FailureMode.RUNTIME_ERROR, "Lua attempt to call nil value."
    return None

def detect_elixir_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Elixir function clause and match errors."""
    lowered = combined_output.lower()
    if "functionclauseerror" in lowered:
        return FailureMode.RUNTIME_ERROR, "Elixir FunctionClauseError no matching clause."
    if "matcherror" in lowered and "no match of right hand side" in lowered:
        return FailureMode.RUNTIME_ERROR, "Elixir MatchError pattern mismatch."
    return None

def detect_clojure_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Clojure argument count mismatch error."""
    lowered = combined_output.lower()
    if "clojure.lang.arityexception: wrong number of args" in lowered:
        return FailureMode.RUNTIME_ERROR, "Clojure ArityException wrong number of arguments."
    return None

def is_sigxcpu_signal(exit_code: Optional[int]) -> bool:
    """Check if exit code corresponds to SIGXCPU (128 + 24 = 152)."""
    return exit_code in (152, 24)

def is_sigxfsz_signal(exit_code: Optional[int]) -> bool:
    """Check if exit code corresponds to SIGXFSZ (128 + 25 = 153)."""
    return exit_code in (153, 25)

def is_sigsys_signal(exit_code: Optional[int]) -> bool:
    """Check if exit code corresponds to SIGSYS (128 + 31 = 159)."""
    return exit_code in (159, 31)

def detect_erlang_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Erlang crash reports and server terminations."""
    lowered = combined_output.lower()
    if "** generic server " in lowered and " terminating" in lowered:
        return FailureMode.RUNTIME_ERROR, "Erlang gen_server crash termination."
    if "** reason for termination ==" in lowered:
        return FailureMode.RUNTIME_ERROR, "Erlang process crash termination."
    return None

def detect_lisp_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Common Lisp runtime conditions."""
    lowered = combined_output.lower()
    if "the variable " in lowered and " is unbound" in lowered:
        return FailureMode.RUNTIME_ERROR, "Common Lisp UNBOUND-VARIABLE condition."
    if "undefined-function" in lowered:
        return FailureMode.RUNTIME_ERROR, "Common Lisp UNDEFINED-FUNCTION condition."
    return None

def detect_fsharp_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract F# match failure exceptions."""
    lowered = combined_output.lower()
    if "matchfailureexception" in lowered:
        return FailureMode.RUNTIME_ERROR, "F# MatchFailureException."
    if "system.invalidoperationexception" in lowered:
        return FailureMode.RUNTIME_ERROR, "F# System.InvalidOperationException."
    return None

def detect_groovy_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Groovy missing method runtime errors."""
    lowered = combined_output.lower()
    if "groovy.lang.missingmethodexception" in lowered:
        return FailureMode.RUNTIME_ERROR, "Groovy MissingMethodException."
    if "groovy.lang.missingpropertyexception" in lowered:
        return FailureMode.RUNTIME_ERROR, "Groovy MissingPropertyException."
    return None

def detect_ada_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Ada GNAT runtime exceptions."""
    lowered = combined_output.lower()
    if "raised constraint_error" in lowered:
        return FailureMode.RUNTIME_ERROR, "Ada CONSTRAINT_ERROR out of range."
    if "raised program_error" in lowered:
        return FailureMode.RUNTIME_ERROR, "Ada PROGRAM_ERROR exception."
    return None

def detect_d_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract D runtime exceptions."""
    lowered = combined_output.lower()
    if "core.exception.rangeerror" in lowered:
        return FailureMode.RUNTIME_ERROR, "D core.exception.RangeError."
    if "core.exception.asserterror" in lowered:
        return FailureMode.ASSERTION_FAILED, "D core.exception.AssertError."
    return None

def detect_nim_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Nim defects and runtime errors."""
    lowered = combined_output.lower()
    if "indexdefect: index out of bounds" in lowered:
        return FailureMode.RUNTIME_ERROR, "Nim IndexDefect out of bounds."
    if "nilaccessdefect" in lowered:
        return FailureMode.RUNTIME_ERROR, "Nim NilAccessDefect."
    return None

def detect_crystal_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Crystal runtime exceptions."""
    lowered = combined_output.lower()
    if "indexoutofboundserror" in lowered:
        return FailureMode.RUNTIME_ERROR, "Crystal IndexOutOfBoundsError."
    return None

def detect_v_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract V language panic output."""
    lowered = combined_output.lower()
    if "v panic:" in lowered:
        return FailureMode.RUNTIME_ERROR, "V language runtime panic."
    return None

def detect_valgrind_violation(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Valgrind Memcheck memory access violations."""
    lowered = combined_output.lower()
    if "invalid read of size" in lowered or "invalid write of size" in lowered:
        return FailureMode.RUNTIME_ERROR, "Valgrind Memcheck invalid memory read/write."
    if "definitely lost in loss record" in lowered:
        return FailureMode.RUNTIME_ERROR, "Valgrind definitely lost memory leak."
    return None

def detect_fortran_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Fortran runtime IO and subscript errors."""
    lowered = combined_output.lower()
    if "fortran runtime error: end of file" in lowered:
        return FailureMode.RUNTIME_ERROR, "Fortran EOF runtime error."
    if "fortran runtime error: index" in lowered and "out of bounds" in lowered:
        return FailureMode.RUNTIME_ERROR, "Fortran array index out of bounds."
    return None

def is_sigtrap_signal(exit_code: Optional[int]) -> bool:
    """Check if exit code corresponds to SIGTRAP (128 + 5 = 133)."""
    return exit_code in (133, 5)

def is_sigabrt_signal(exit_code: Optional[int]) -> bool:
    """Check if exit code corresponds to SIGABRT (128 + 6 = 134)."""
    return exit_code in (134, 6)

def detect_racket_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Racket contract and type violations."""
    lowered = combined_output.lower()
    if "contract violation" in lowered and "expected:" in lowered:
        return FailureMode.RUNTIME_ERROR, "Racket contract violation."
    if "hash-ref: no value found for key" in lowered:
        return FailureMode.RUNTIME_ERROR, "Racket hash-ref key not found."
    return None

def detect_guile_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract Guile Scheme runtime argument errors."""
    lowered = combined_output.lower()
    if "wrong type argument in position" in lowered:
        return FailureMode.RUNTIME_ERROR, "Guile Scheme wrong type argument."
    if "unbound variable:" in lowered:
        return FailureMode.RUNTIME_ERROR, "Guile Scheme unbound variable."
    return None

def detect_pascal_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract FreePascal runtime errors (201 range check, 216 general protection)."""
    lowered = combined_output.lower()
    if "runtime error 201 at" in lowered or "range check error" in lowered:
        return FailureMode.RUNTIME_ERROR, "FreePascal Range check error (Error 201)."
    if "runtime error 216 at" in lowered:
        return FailureMode.RUNTIME_ERROR, "FreePascal Access violation (Error 216)."
    return None

def detect_cobol_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract GnuCOBOL runtime subscript errors."""
    lowered = combined_output.lower()
    if "subscript out of range" in lowered:
        return FailureMode.RUNTIME_ERROR, "COBOL subscript out of range."
    return None

def detect_gas_assembler_error(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract GNU Assembler syntax and operand errors."""
    lowered = combined_output.lower()
    if "assembler messages:" in lowered and "error:" in lowered:
        return FailureMode.RUNTIME_ERROR, "GNU Assembler compilation error."
    return None

def detect_llvm_crash(combined_output: str) -> Optional[Tuple[FailureMode, str]]:
    """Extract LLVM internal fatal compiler errors."""
    lowered = combined_output.lower()
    if "llvm error:" in lowered or "please submit a full bug report" in lowered:
        return FailureMode.RUNTIME_ERROR, "LLVM internal compiler fatal error."
    return None

def has_gdb_stacktrace(combined_output: str) -> bool:
    """Check if output contains GDB stacktrace frames (#0, #1)."""
    return "#0 " in combined_output and ("in main" in combined_output or "0x" in combined_output)

def detect_strace_permission_denied(combined_output: str) -> bool:
    """Check if strace log recorded EPERM or EACCES error."""
    return "= -1 eperm" in combined_output.lower() or "= -1 eacces" in combined_output.lower()

def has_jvm_thread_dump(combined_output: str) -> bool:
    """Check if output contains JVM thread dump dump."""
    return "prio=" in combined_output and "tid=" in combined_output and "nid=" in combined_output

def has_python_warning(combined_output: str) -> bool:
    """Check if output contains standard Python warnings."""
    lowered = combined_output.lower()
    return "deprecationwarning:" in lowered or "userwarning:" in lowered

def extract_typescript_error_code(output: str) -> Optional[str]:
    """Extract TS error codes (e.g. TS2304, TS2322)."""
    import re
    match = re.search(r'error (TS[0-9]+):', output)
    return match.group(1) if match else None

def extract_csharp_error_code(output: str) -> Optional[str]:
    """Extract C# Roslyn error codes (e.g. CS0103, CS0246)."""
    import re
    match = re.search(r'error (CS[0-9]+):', output)
    return match.group(1) if match else None

def detect_javac_cannot_find_symbol(output: str) -> bool:
    """Check if javac reported cannot find symbol error."""
    return "cannot find symbol" in output.lower() and "symbol:" in output.lower()

def detect_rust_use_of_moved_value(output: str) -> bool:
    """Check if rustc reported borrow of moved value (E0382)."""
    return "error[e0382]: use of moved value" in output.lower()

def detect_rust_mutable_borrow_error(output: str) -> bool:
    """Check if rustc reported cannot borrow as mutable (E0502)."""
    return "error[e0502]: cannot borrow" in output.lower()

def detect_go_type_mismatch(output: str) -> bool:
    """Check if go build reported cannot use type error."""
    return "cannot use " in output.lower() and " as type " in output.lower()

def detect_clang_header_not_found(output: str) -> bool:
    """Check if clang reported missing include file."""
    return "fatal error:" in output.lower() and "file not found" in output.lower()

def detect_gcc_undefined_reference(output: str) -> bool:
    """Check if GNU ld reported undefined reference."""
    return "undefined reference to `" in output.lower() or "undefined reference to '" in output.lower()

def detect_docker_build_failure(output: str) -> bool:
    """Check if docker build returned a non-zero code."""
    return "returned a non-zero code:" in output.lower()

def detect_k8s_oom_killed(output: str) -> bool:
    """Check if container termination was marked OOMKilled."""
    return "oomkilled" in output.lower() or "reason: oomkilled" in output.lower()

def detect_k8s_crash_loop(output: str) -> bool:
    """Check if pod entered CrashLoopBackOff status."""
    return "crashloopbackoff" in output.lower()

def extract_pytest_assertion_line(output: str) -> Optional[str]:
    """Extract failed assert line from pytest trace."""
    for line in output.splitlines():
        if line.strip().startswith(">") and "assert " in line:
            return line.strip()
    return None

def detect_unbound_local_error(output: str) -> bool:
    """Check if Python raised UnboundLocalError."""
    return "unboundlocalerror: local variable" in output.lower()

def detect_attribute_error(output: str) -> bool:
    """Check if Python raised AttributeError."""
    return "attributeerror: " in output.lower() and "object has no attribute" in output.lower()

def detect_stop_iteration_error(output: str) -> bool:
    """Check if Python generator raised unhandled StopIteration."""
    return "stopiteration" in output.lower()

def detect_permission_error(output: str) -> bool:
    """Check if Python raised PermissionError."""
    return "permissionerror: [errno 13] permission denied" in output.lower()

def detect_zig_panic(output: str) -> bool:
    """Detect Zig runtime panic error messages."""
    return "panic: " in output.lower() and ".zig:" in output.lower()

def detect_ocaml_uncaught_exception(output: str) -> bool:
    """Detect OCaml fatal uncaught exception."""
    return "fatal error: exception " in output.lower() or "uncaught_exception" in output.lower()

def detect_haskell_undefined_exception(output: str) -> bool:
    """Detect Haskell Prelude.undefined or empty list head error."""
    return "prelude.undefined" in output.lower() or "prelude.head: empty list" in output.lower()

def detect_deno_permission_denied(output: str) -> bool:
    """Detect Deno security sandbox permission rejection."""
    return "permissiondenied: requires " in output.lower() and "run again with --allow-" in output.lower()

def detect_bun_out_of_memory(output: str) -> bool:
    """Detect Bun runtime out-of-memory crash."""
    return "bun: out of memory" in output.lower() or "javascriptcore::outofmemory" in output.lower()

def detect_vitest_assertion_error(output: str) -> bool:
    """Detect Vitest test assertion error."""
    return "assertionerror: " in output.lower() and "failed |" in output.lower()

def detect_playwright_page_crashed(output: str) -> bool:
    """Detect Playwright page/browser target crash."""
    return "targetpagecrashed" in output.lower() or "page.gotourl: target closed" in output.lower()

def extract_cypress_failed_count(output: str) -> int:
    """Extract number of failing specs from Cypress summary."""
    import re
    match = re.search(r"(\d+)\s+failed", output, re.IGNORECASE)
    return int(match.group(1)) if match else 0

def count_shellcheck_findings(output: str) -> int:
    """Count SC code violations in Shellcheck output."""
    import re
    return len(re.findall(r"\^-- SC\d{4}", output))

def detect_ruby_syntax_error(output: str) -> bool:
    """Detect syntax error in Ruby output."""
    return "syntax error, unexpected" in output.lower()

def detect_php_fatal_error(output: str) -> bool:
    """Detect PHP fatal runtime error."""
    return "fatal error: uncaught" in output.lower() or "php fatal error:" in output.lower()

def detect_perl_compilation_error(output: str) -> bool:
    """Detect Perl script compilation failure."""
    return "aborted due to compilation errors" in output.lower()

def detect_elixir_compile_error(output: str) -> bool:
    """Detect Elixir compiler failure."""
    return "** (compileerror)" in output.lower()

def detect_lua_runtime_error(output: str) -> bool:
    """Detect Lua script runtime error."""
    low = output.lower()
    return "attempt to index" in low or "attempt to call" in low or ("lua: " in low and "assertion failed" in low)

def detect_recursion_error(output: str) -> bool:
    """Detect Python RecursionError."""
    return "recursionerror: maximum recursion depth exceeded" in output.lower()

def detect_zig_compile_error(output: str) -> bool:
    """Detect Zig compilation failure messages."""
    return ".zig:" in output and ": error: " in output

def detect_rust_e0506_error(output: str) -> bool:
    """Detect Rust cannot assign because borrowed [E0506] error."""
    return "cannot assign to" in output.lower() and "because it is borrowed" in output.lower()

def detect_python_memory_error(output: str) -> bool:
    """Detect Python MemoryError exception."""
    return "memoryerror" in output.lower()

def detect_python_key_error(output: str) -> bool:
    """Detect Python KeyError lookup failure."""
    return "keyerror:" in output.lower()

def detect_python_value_error(output: str) -> bool:
    """Detect Python ValueError exception."""
    return "valueerror:" in output.lower()

def detect_python_type_error(output: str) -> bool:
    """Detect Python TypeError exception."""
    return "typeerror:" in output.lower()

def detect_python_import_error(output: str) -> bool:
    """Detect Python ImportError or ModuleNotFoundError."""
    low = output.lower()
    return "importerror:" in low or "modulenotfounderror:" in low

def detect_go_panic(output: str) -> bool:
    """Detect Go runtime panic stack trace."""
    low = output.lower()
    return "panic:" in low and ("goroutine " in low or "runtime error:" in low)

def detect_node_unhandled_rejection(output: str) -> bool:
    """Detect Node.js UnhandledPromiseRejection error."""
    low = output.lower()
    return "unhandledpromiserejection" in low or "unhandled promise rejection" in low

def detect_python_zero_division_error(output: str) -> bool:
    """Detect Python ZeroDivisionError exception."""
    return "zerodivisionerror:" in output.lower()

def detect_python_file_not_found_error(output: str) -> bool:
    """Detect Python FileNotFoundError exception."""
    return "filenotfounderror:" in output.lower()

def detect_java_null_pointer_exception(output: str) -> bool:
    """Detect Java NullPointerException stack trace."""
    return "java.lang.nullpointerexception" in output.lower()

def detect_segfault_message(output: str) -> bool:
    """Detect segmentation fault message in C/C++ or native runtime output."""
    low = output.lower()
    return "segmentation fault" in low or "sigsegv" in low

def detect_python_index_error(output: str) -> bool:
    """Detect Python IndexError exception."""
    return "indexerror:" in output.lower()

def detect_python_syntax_error(output: str) -> bool:
    """Detect Python SyntaxError exception."""
    return "syntaxerror:" in output.lower()

def detect_python_indentation_error(output: str) -> bool:
    """Detect Python IndentationError exception."""
    return "indentationerror:" in output.lower()

def detect_java_oom_error(output: str) -> bool:
    """Detect Java OutOfMemoryError in JVM logs."""
    return "java.lang.outofmemoryerror" in output.lower()

def detect_node_reference_error(output: str) -> bool:
    """Detect Node.js ReferenceError exception."""
    return "referenceerror:" in output.lower()

def detect_node_type_error(output: str) -> bool:
    """Detect Node.js TypeError exception."""
    low = output.lower()
    return "typeerror:" in low and ("is not a function" in low or "cannot read propert" in low or "cannot set propert" in low)

def detect_rust_thread_panic(output: str) -> bool:
    """Detect Rust thread panicked runtime error."""
    return "thread '" in output.lower() and "panicked at" in output.lower()

def detect_python_name_error(output: str) -> bool:
    """Detect Python NameError exception."""
    return "nameerror:" in output.lower()

def detect_python_lookup_error(output: str) -> bool:
    """Detect Python LookupError exception."""
    return "lookuperror:" in output.lower()

def detect_python_runtime_error(output: str) -> bool:
    """Detect Python RuntimeError exception."""
    return "runtimeerror:" in output.lower()

def detect_python_timeout_error(output: str) -> bool:
    """Detect Python TimeoutError exception."""
    return "timeouterror:" in output.lower()

def detect_java_class_not_found(output: str) -> bool:
    """Detect Java ClassNotFoundException."""
    return "java.lang.classnotfoundexception" in output.lower()

def detect_java_illegal_argument(output: str) -> bool:
    """Detect Java IllegalArgumentException."""
    return "java.lang.illegalargumentexception" in output.lower()

def detect_go_nil_pointer(output: str) -> bool:
    """Detect Go nil pointer dereference runtime panic."""
    return "invalid memory address or nil pointer dereference" in output.lower()

def is_go_deadlock_fatal_error(output: str) -> bool:
    """Detect Go runtime goroutine deadlock."""
    return "fatal error: all goroutines are asleep - deadlock!" in output.lower()

def detect_node_syntax_error(output: str) -> bool:
    """Detect Node.js V8 SyntaxError."""
    low = output.lower()
    return "syntaxerror:" in low and ("unexpected token" in low or "unexpected identifier" in low)

def detect_docker_pull_denied(output: str) -> bool:
    """Detect Docker image pull access denied error."""
    low = output.lower()
    return "pull access denied" in low or "requested access to the resource is denied" in low

def detect_python_os_error(output: str) -> bool:
    """Detect Python OSError exception."""
    return "oserror:" in output.lower()

def detect_python_io_error(output: str) -> bool:
    """Detect Python IOError exception."""
    return "ioerror:" in output.lower()

def detect_python_eof_error(output: str) -> bool:
    """Detect Python EOFError exception."""
    return "eoferror:" in output.lower()

def detect_python_overflow_error(output: str) -> bool:
    """Detect Python OverflowError exception."""
    return "overflowerror:" in output.lower()

def detect_python_unicode_decode_error(output: str) -> bool:
    """Detect Python UnicodeDecodeError exception."""
    return "unicodedecodeerror:" in output.lower()

def detect_python_unicode_encode_error(output: str) -> bool:
    """Detect Python UnicodeEncodeError exception."""
    return "unicodeencodeerror:" in output.lower()

def detect_python_not_implemented_error(output: str) -> bool:
    """Detect Python NotImplementedError exception."""
    return "notimplementederror" in output.lower()

def detect_python_assertion_error_text(output: str) -> bool:
    """Detect Python AssertionError in stderr traceback."""
    return "assertionerror" in output.lower()

def detect_java_stack_overflow(output: str) -> bool:
    """Detect Java StackOverflowError."""
    return "java.lang.stackoverflowerror" in output.lower()

def detect_java_index_out_of_bounds(output: str) -> bool:
    """Detect Java IndexOutOfBoundsException or ArrayIndexOutOfBoundsException."""
    return "indexoutofboundsexception" in output.lower()

def detect_java_concurrent_modification(output: str) -> bool:
    """Detect Java ConcurrentModificationException."""
    return "concurrentmodificationexception" in output.lower()

def detect_go_index_out_of_range(output: str) -> bool:
    """Detect Go runtime index out of range panic."""
    return "runtime error: index out of range" in output.lower()

def detect_go_concurrent_map_write(output: str) -> bool:
    """Detect Go fatal concurrent map writes error."""
    return "fatal error: concurrent map writes" in output.lower()

def detect_go_stack_overflow(output: str) -> bool:
    """Detect Go runtime stack overflow."""
    return "runtime: goroutine stack exceeds" in output.lower() or "fatal error: stack overflow" in output.lower()

def detect_node_range_error(output: str) -> bool:
    """Detect Node.js RangeError (e.g. Maximum call stack size exceeded)."""
    return "rangeerror:" in output.lower()

def detect_node_module_not_found(output: str) -> bool:
    """Detect Node.js ERR_MODULE_NOT_FOUND or Cannot find module."""
    low = output.lower()
    return "cannot find module" in low or "err_module_not_found" in low

def detect_rust_unwrap_panic(output: str) -> bool:
    """Detect Rust unwrap() on None or Err panic."""
    low = output.lower()
    return "called `option::unwrap()` on a `none` value" in low or "called `result::unwrap()` on an `err` value" in low

def detect_rust_lifetime_error(output: str) -> bool:
    """Detect Rust lifetime mismatch or borrowed value does not live long enough."""
    low = output.lower()
    return "does not live long enough" in low or "lifetime may not live long enough" in low

def detect_cpp_std_bad_alloc(output: str) -> bool:
    """Detect C++ std::bad_alloc exception."""
    return "std::bad_alloc" in output.lower()

def detect_cpp_pure_virtual_call(output: str) -> bool:
    """Detect C++ pure virtual method called abort."""
    return "pure virtual method called" in output.lower()

def detect_sql_syntax_error(output: str) -> bool:
    """Detect SQL syntax error in database logs."""
    low = output.lower()
    return "syntax error at or near" in low or "you have an error in your sql syntax" in low

def detect_sqlite_locked_error(output: str) -> bool:
    """Detect SQLite database is locked error."""
    return "database is locked" in output.lower()

def detect_network_connection_refused(output: str) -> bool:
    """Detect ECONNREFUSED or ConnectionRefusedError in logs."""
    low = output.lower()
    return "connection refused" in low or "econnrefused" in low

def detect_dns_resolution_failure(output: str) -> bool:
    """Detect DNS resolution failure (NXDOMAIN, EAI_AGAIN, NameResolutionError)."""
    low = output.lower()
    return "name or service not known" in low or "eai_again" in low or "temporary failure in name resolution" in low

def detect_disk_space_exhausted(output: str) -> bool:
    """Detect ENOSPC no space left on device error."""
    low = output.lower()
    return "no space left on device" in low or "enospc" in low

def detect_python_broken_pipe_error(output: str) -> bool:
    """Detect Python BrokenPipeError exception."""
    return "brokenpipeerror:" in output.lower()

def detect_python_is_a_directory_error(output: str) -> bool:
    """Detect Python IsADirectoryError exception."""
    return "isadirectoryerror:" in output.lower()

def detect_python_blocking_io_error(output: str) -> bool:
    """Detect Python BlockingIOError exception."""
    return "blockingioerror:" in output.lower()

def detect_rust_index_out_of_bounds(output: str) -> bool:
    """Detect Rust slice/Vec index out of bounds panic."""
    return "index out of bounds: the len is" in output.lower()

def detect_go_context_deadline_exceeded(output: str) -> bool:
    """Detect Go context.DeadlineExceeded error."""
    return "context deadline exceeded" in output.lower()

def detect_node_heap_oom(output: str) -> bool:
    """Detect Node.js V8 JavaScript heap out of memory."""
    return "javascript heap out of memory" in output.lower()

def extract_python_missing_module(output: str) -> Optional[str]:
    """Extract missing module name from ModuleNotFoundError."""
    import re
    m = re.search(r"No module named ['\"]([^'\"]+)['\"]", output)
    return m.group(1) if m else None

def extract_python_missing_file(output: str) -> Optional[str]:
    """Extract missing file path from FileNotFoundError."""
    import re
    m = re.search(r"No such file or directory:\s*['\"]([^'\"]+)['\"]", output)
    return m.group(1) if m else None

def detect_python_connection_error(output: str) -> bool:
    """Detect Python ConnectionError or ConnectionResetError."""
    low = output.lower()
    return "connectionerror:" in low or "connectionreseterror:" in low

def detect_python_broken_resource_error(output: str) -> bool:
    """Detect anyio BrokenResourceError."""
    return "brokenresourceerror" in output.lower()

def detect_python_cancelled_error(output: str) -> bool:
    """Detect asyncio.CancelledError in output."""
    return "cancellederror" in output.lower()

def detect_python_deprecation_warning(output: str) -> bool:
    """Detect Python DeprecationWarning."""
    return "deprecationwarning:" in output.lower()

def detect_python_resource_warning(output: str) -> bool:
    """Detect Python ResourceWarning (e.g. unclosed file or socket)."""
    return "resourcewarning:" in output.lower()

def detect_python_json_decode_error(output: str) -> bool:
    """Detect Python json.decoder.JSONDecodeError."""
    return "jsondecodeerror:" in output.lower()

def detect_pydantic_validation_error(output: str) -> bool:
    """Detect Pydantic ValidationError in logs."""
    return "validationerror:" in output.lower() or "validation error for " in output.lower()

def detect_fastapi_http_exception(output: str) -> bool:
    """Detect FastAPI HTTPException traceback."""
    return "fastapi.exceptions.httpexception" in output.lower()

def detect_sqlalchemy_operational_error(output: str) -> bool:
    """Detect SQLAlchemy OperationalError."""
    return "sqlalchemy.exc.operationalerror" in output.lower()

def detect_sqlalchemy_integrity_error(output: str) -> bool:
    """Detect SQLAlchemy IntegrityError."""
    return "sqlalchemy.exc.integrityerror" in output.lower()

def detect_http_429_rate_limit(output: str) -> bool:
    """Detect HTTP 429 Too Many Requests in logs."""
    low = output.lower()
    return "429 too many requests" in low or "status_code=429" in low or "http 429" in low

def detect_http_502_bad_gateway(output: str) -> bool:
    """Detect HTTP 502 Bad Gateway error."""
    low = output.lower()
    return "502 bad gateway" in low or "status_code=502" in low

def detect_http_503_unavailable(output: str) -> bool:
    """Detect HTTP 503 Service Unavailable error."""
    low = output.lower()
    return "503 service unavailable" in low or "status_code=503" in low

def detect_http_504_gateway_timeout(output: str) -> bool:
    """Detect HTTP 504 Gateway Timeout error."""
    low = output.lower()
    return "504 gateway timeout" in low or "status_code=504" in low

def detect_ssl_cert_verify_failed(output: str) -> bool:
    """Detect SSL: CERTIFICATE_VERIFY_FAILED error."""
    low = output.lower()
    return "certificate_verify_failed" in low or "unable to verify the first certificate" in low

def detect_tls_handshake_timeout(output: str) -> bool:
    """Detect TLS handshake timeout."""
    return "tls handshake timeout" in output.lower()

def detect_docker_daemon_unreachable(output: str) -> bool:
    """Detect unreachable Docker daemon socket error."""
    low = output.lower()
    return "cannot connect to the docker daemon" in low or "is the docker daemon running" in low

def detect_docker_oom_killed_flag(output: str) -> bool:
    """Detect OOMKilled=true in container inspection logs."""
    return "oomkilled=true" in output.lower() or "oomkilled: true" in output.lower()

def detect_docker_no_such_image(output: str) -> bool:
    """Detect Docker No such image error."""
    return "no such image:" in output.lower()

def detect_docker_port_allocated(output: str) -> bool:
    """Detect Docker port is already allocated error."""
    return "port is already allocated" in output.lower()

def detect_git_merge_conflict_markers(output: str) -> bool:
    """Detect unresolved Git conflict markers."""
    return "<<<<<<< HEAD" in output and ">>>>>>>" in output

def detect_git_detached_head(output: str) -> bool:
    """Detect Git detached HEAD state notice."""
    return "you are in 'detached head' state" in output.lower()

def detect_npm_eresolve_conflict(output: str) -> bool:
    """Detect npm ERR! code ERESOLVE dependency tree conflict."""
    return "eresolve unable to resolve dependency tree" in output.lower() or "code eresolve" in output.lower()

def detect_npm_missing_package_json(output: str) -> bool:
    """Detect npm ENOENT missing package.json."""
    low = output.lower()
    return "enoent" in low and "package.json" in low

def detect_pip_resolution_impossible(output: str) -> bool:
    """Detect pip ResolutionImpossible dependency conflict."""
    return "resolutionimpossible" in output.lower() or "conflicting dependencies" in output.lower()

def detect_cargo_lock_outdated(output: str) -> bool:
    """Detect Cargo --locked failure."""
    return "needs to be updated but --locked was passed" in output.lower()

def detect_rust_trait_not_satisfied(output: str) -> bool:
    """Detect Rust E0277 trait bound not satisfied."""
    return "the trait bound" in output.lower() and "is not satisfied" in output.lower()

def detect_go_undefined_symbol(output: str) -> bool:
    """Detect Go compiler undefined: symbol error."""
    import re
    return bool(re.search(r"\.go:\d+:\d+: undefined:", output))

def detect_go_unused_import(output: str) -> bool:
    """Detect Go compiler imported and not used error."""
    return "imported and not used" in output.lower()

def detect_go_unused_variable(output: str) -> bool:
    """Detect Go compiler declared and not used error."""
    return "declared and not used" in output.lower()

def detect_ts_property_missing(output: str) -> bool:
    """Detect TypeScript TS2339 error."""
    return "ts2339" in output.lower() or "does not exist on type" in output.lower()

def detect_ts_implicit_any(output: str) -> bool:
    """Detect TypeScript TS7006 implicit any parameter error."""
    return "ts7006" in output.lower() or "implicitly has an 'any' type" in output.lower()

def detect_java_no_such_method(output: str) -> bool:
    """Detect Java NoSuchMethodError."""
    return "java.lang.nosuchmethoderror" in output.lower()

def detect_java_no_class_def_found(output: str) -> bool:
    """Detect Java NoClassDefFoundError."""
    return "java.lang.noclassdeffounderror" in output.lower()

def detect_sigbus_error(output: str) -> bool:
    """Detect SIGBUS bus error in native execution."""
    low = output.lower()
    return "bus error" in low or "sigbus" in low

def detect_sigfpe_error(output: str) -> bool:
    """Detect SIGFPE floating point exception."""
    low = output.lower()
    return "floating point exception" in low or "sigfpe" in low

def detect_eacces_error(output: str) -> bool:
    """Detect POSIX EACCES permission denied."""
    low = output.lower()
    return "eacces" in low or "permission denied" in low

def detect_emfile_too_many_open_files(output: str) -> bool:
    """Detect EMFILE too many open files error."""
    low = output.lower()
    return "too many open files" in low or "emfile" in low

def detect_eaddrinuse_error(output: str) -> bool:
    """Detect EADDRINUSE address already in use."""
    low = output.lower()
    return "address already in use" in low or "eaddrinuse" in low

def detect_python_memory_traceback(output: str) -> bool:
    """Detect Python MemoryError inside a traceback."""
    low = output.lower()
    return "traceback" in low and "memoryerror" in low

def count_recursion_frames(output: str) -> int:
    """Count repeated stack frames in Python traceback output."""
    return sum(1 for line in output.splitlines() if line.strip().startswith("File "))

def detect_python_system_exit(output: str) -> bool:
    """Detect Python SystemExit exception."""
    return "systemexit:" in output.lower()

def detect_python_keyboard_interrupt(output: str) -> bool:
    """Detect Python KeyboardInterrupt exception."""
    return "keyboardinterrupt" in output.lower()

def detect_python_generator_exit(output: str) -> bool:
    """Detect Python GeneratorExit exception."""
    return "generatorexit" in output.lower()

def detect_java_illegal_state(output: str) -> bool:
    """Detect Java IllegalStateException."""
    return "java.lang.illegalstateexception" in output.lower()

def detect_java_arithmetic_exception(output: str) -> bool:
    """Detect Java ArithmeticException (e.g. / by zero)."""
    return "java.lang.arithmeticexception" in output.lower()

def detect_go_fatal_throw(output: str) -> bool:
    """Detect Go runtime fatal error: throw."""
    return "fatal error:" in output.lower() and "runtime." in output.lower()

def detect_rust_e0499_error(output: str) -> bool:
    """Detect Rust E0499 cannot borrow as mutable more than once at a time."""
    low = output.lower()
    return "e0499" in low or "cannot borrow" in low and "as mutable more than once" in low

def detect_rust_e0505_error(output: str) -> bool:
    """Detect Rust E0505 cannot move out because it is borrowed."""
    low = output.lower()
    return "e0505" in low or ("cannot move out of" in low and "because it is borrowed" in low)

def detect_python_stop_async_iteration(output: str) -> bool:
    """Detect Python StopAsyncIteration exception."""
    return "stopasynciteration" in output.lower()

def detect_python_buffer_error(output: str) -> bool:
    """Detect Python BufferError exception."""
    return "buffererror:" in output.lower()

def detect_python_arithmetic_error(output: str) -> bool:
    """Detect Python ArithmeticError or FloatingPointError."""
    low = output.lower()
    return "arithmeticerror:" in low or "floatingpointerror:" in low

def detect_python_weakref_error(output: str) -> bool:
    """Detect Python weakref ReferenceError."""
    return "referenceerror: weakly-referenced object no longer exists" in output.lower()

def detect_python_tab_error(output: str) -> bool:
    """Detect Python TabError inconsistent use of tabs and spaces."""
    return "taberror:" in output.lower()

def detect_java_unsupported_operation(output: str) -> bool:
    """Detect Java UnsupportedOperationException."""
    return "java.lang.unsupportedoperationexception" in output.lower()

def detect_java_number_format(output: str) -> bool:
    """Detect Java NumberFormatException."""
    return "java.lang.numberformatexception" in output.lower()

def detect_go_divide_by_zero(output: str) -> bool:
    """Detect Go runtime integer divide by zero panic."""
    return "runtime error: integer divide by zero" in output.lower()

def detect_go_slice_bounds_panic(output: str) -> bool:
    """Detect Go runtime slice bounds out of range panic."""
    return "runtime error: slice bounds out of range" in output.lower()

def detect_rust_e0596_error(output: str) -> bool:
    """Detect Rust E0596 cannot borrow as mutable."""
    low = output.lower()
    return "e0596" in low or "cannot borrow" in low and "as mutable, as it is not declared as mutable" in low

def detect_rust_e0308_error(output: str) -> bool:
    """Detect Rust E0308 mismatched types compiler error."""
    low = output.lower()
    return "e0308" in low or "mismatched types" in low

def detect_node_uri_error(output: str) -> bool:
    """Detect Node.js URIError."""
    return "urierror:" in output.lower()

def detect_node_ipc_closed(output: str) -> bool:
    """Detect Node.js ERR_IPC_CHANNEL_CLOSED error."""
    return "err_ipc_channel_closed" in output.lower()

def detect_posix_epipe_error(output: str) -> bool:
    """Detect POSIX EPIPE broken pipe error."""
    low = output.lower()
    return "epipe" in low or "broken pipe" in low

def detect_python_child_process_error(output: str) -> bool:
    """Detect Python ChildProcessError exception."""
    return "childprocesserror:" in output.lower()

def detect_python_process_lookup_error(output: str) -> bool:
    """Detect Python ProcessLookupError exception."""
    return "processlookuperror:" in output.lower()

def detect_python_file_exists_error(output: str) -> bool:
    """Detect Python FileExistsError exception."""
    return "fileexistserror:" in output.lower()

def detect_python_not_a_directory_error(output: str) -> bool:
    """Detect Python NotADirectoryError exception."""
    return "notadirectoryerror:" in output.lower()

def detect_python_interrupted_error(output: str) -> bool:
    """Detect Python InterruptedError exception."""
    return "interruptederror:" in output.lower()

def detect_python_future_warning(output: str) -> bool:
    """Detect Python FutureWarning."""
    return "futurewarning:" in output.lower()

def detect_python_syntax_warning(output: str) -> bool:
    """Detect Python SyntaxWarning."""
    return "syntaxwarning:" in output.lower()

def detect_java_security_exception(output: str) -> bool:
    """Detect Java SecurityException."""
    return "java.lang.securityexception" in output.lower()

def detect_java_interrupted_exception(output: str) -> bool:
    """Detect Java InterruptedException."""
    return "java.lang.interruptedexception" in output.lower()

def detect_go_closed_channel_send(output: str) -> bool:
    """Detect Go runtime panic: send on closed channel."""
    return "send on closed channel" in output.lower()

def detect_go_close_closed_channel(output: str) -> bool:
    """Detect Go runtime panic: close of closed channel."""
    return "close of closed channel" in output.lower()

def detect_rust_e0425_error(output: str) -> bool:
    """Detect Rust E0425 cannot find value in this scope."""
    low = output.lower()
    return "e0425" in low or "cannot find value" in low

def detect_rust_e0433_error(output: str) -> bool:
    """Detect Rust E0433 failed to resolve module or crate."""
    low = output.lower()
    return "e0433" in low or "failed to resolve:" in low

def detect_node_eval_error(output: str) -> bool:
    """Detect Node.js EvalError exception."""
    return "evalerror:" in output.lower()

def detect_node_headers_sent_error(output: str) -> bool:
    """Detect Node.js ERR_HTTP_HEADERS_SENT error."""
    return "err_http_headers_sent" in output.lower()

def detect_posix_etimedout_error(output: str) -> bool:
    """Detect POSIX ETIMEDOUT connection timed out error."""
    low = output.lower()
    return "etimedout" in low or "connection timed out" in low
