"""Run the complete, pinned regression inventory and collect every failure.

The Colab deployment gate must run all 55 tests (40 non-SDL + 15 Pygame/SDL).
--skip-sdl is a local diagnostic mode only and always returns a blocking status.
"""
from pathlib import Path
import argparse
import ast
import json
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_TEST_COUNT = 55
EXPECTED_NON_SDL_COUNT = 40
EXPECTED_SDL_COUNT = 15
TEST_TIMEOUT_SECONDS = 240

# Explicit inventory prevents a deleted/renamed test from silently shrinking the suite.
EXPECTED_TEST_FILES = (
    'test_equipment_v7.py',
    'test_guard_ai_v7.py',
    'test_npc_entrance_v4.py',
    'test_project_integrity.py',
    'test_segmented_shelves.py',
    'test_shop_logic.py',
    'test_v6_assets.py',
    'test_v8.py',
    'test_v8_pygame_smoke.py',
    'test_v9_1_hall_entry.py',
    'test_v9_2_hall_input.py',
    'test_v9_4_1_key_preservation.py',
    'test_v9_4_2_hall_runtime.py',
    'test_v9_4_2_hall_streaming.py',
    'test_v9_4_3_decals.py',
    'test_v9_4_input.py',
    'test_v9_5_1_error_recovery.py',
    'test_v9_5_1_full_pygame_smoke.py',
    'test_v9_5_1_project_audit.py',
    'test_v9_5_collision_and_npc_art.py',
    'test_v9_5_library_passages.py',
    'test_v9_5_pygame_runtime.py',
    'test_v9_6_1_chair_display.py',
    'test_v9_6_2_npc_ui.py',
    'test_v9_6_3_geometry_and_menu.py',
    'test_v9_6_3_visual_runtime.py',
    'test_v9_6_4_classroom_and_all_npc_audit.py',
    'test_v9_6_5_classroom_front_chairs.py',
    'test_v9_6_6_seats_and_library.py',
    'test_v9_6_7_chair_pixel_and_split_geometry.py',
    'test_v9_6_7_runtime_collider_bridge_without_sdl.py',
    'test_v9_6_8_seated_fullbody_and_all_npc.py',
    'test_v9_6_9_real_pygame_seated.py',
    'test_v9_6_9_seated_scale_and_ui.py',
    'test_v9_6_map_and_character_regression.py',
    'test_v9_6_no_airwalls.py',
    'test_v9_6_pygame_runtime.py',
    'test_v9_7_0_modular_static.py',
    'test_v9_7_0_real_pygame.py',
    'test_v9_7_1_real_gameplay_render.py',
    'test_v9_7_1_seat_alignment.py',
    'test_v9_7_2_highback_runtime.py',
    'test_v9_7_2_highback_static.py',
    'test_v9_7_3_seated_pose_contract.py',
    'test_v9_7_3_seated_pose_runtime.py',
    'test_v9_7_4_map_layout.py',
    'test_v9_7_4_npc_direction_integrity.py',
    'test_v9_7_4_npc_direction_runtime.py',
    'test_v9_7_5_initial_facing_runtime.py',
    'test_v9_7_5_initial_facing_static.py',
    'test_v9_7_5_initial_facing_unit.py',
    'test_v9_7_6_pose_aware_preload.py',
    'test_v9_7_7_npc_height_contract.py',
    'test_v9_7_8_legacy_runtime_height.py',
    'test_v9_npc_dialogues.py',
)
SDL_TEST_FILES = frozenset((
    'test_v8_pygame_smoke.py',
    'test_v9_4_2_hall_runtime.py',
    'test_v9_5_1_full_pygame_smoke.py',
    'test_v9_5_pygame_runtime.py',
    'test_v9_6_1_chair_display.py',
    'test_v9_6_3_visual_runtime.py',
    'test_v9_6_9_real_pygame_seated.py',
    'test_v9_6_pygame_runtime.py',
    'test_v9_7_0_real_pygame.py',
    'test_v9_7_1_real_gameplay_render.py',
    'test_v9_7_2_highback_runtime.py',
    'test_v9_7_3_seated_pose_runtime.py',
    'test_v9_7_4_npc_direction_runtime.py',
    'test_v9_7_5_initial_facing_runtime.py',
    'test_v9_7_5_initial_facing_unit.py',
))

def imports_pygame(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if any(alias.name == "pygame" or alias.name.startswith("pygame.") for alias in node.names):
                return True
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if module == "pygame" or module.startswith("pygame."):
                return True
    return False

def as_text(value):
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--skip-sdl",
        action="store_true",
        help="Local diagnostics only. Skipped SDL tests still block deployment.",
    )
    args = parser.parse_args()

    test_dir = ROOT / "tests"
    tests = sorted(test_dir.glob("test_*.py"), key=lambda p: p.name)
    found_names = {p.name for p in tests}
    expected_names = set(EXPECTED_TEST_FILES)
    output = Path(os.environ.get("RPG_TEST_OUTPUT", "/content/magic_academy_test_results"))
    output.mkdir(parents=True, exist_ok=True)

    preflight_errors = []
    missing = sorted(expected_names - found_names)
    unexpected = sorted(found_names - expected_names)
    if missing:
        preflight_errors.append("Missing expected tests: " + ", ".join(missing))
    if unexpected:
        preflight_errors.append("Unexpected test files: " + ", ".join(unexpected))
    if len(tests) != EXPECTED_TEST_COUNT:
        preflight_errors.append(
            f"Expected {EXPECTED_TEST_COUNT} tests, discovered {len(tests)}"
        )

    classified = []
    syntax_errors = {}
    for path in tests:
        expected_sdl = path.name in SDL_TEST_FILES
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            actual_sdl = imports_pygame(tree)
            if actual_sdl != expected_sdl:
                preflight_errors.append(
                    f"SDL classification mismatch for {path.name}: "
                    f"expected={expected_sdl}, actual={actual_sdl}"
                )
        except (SyntaxError, UnicodeDecodeError) as exc:
            syntax_errors[path.name] = repr(exc)
            preflight_errors.append(f"Cannot parse {path.name}: {exc!r}")
            # Still attempt execution so one broken test does not hide other failures.
            actual_sdl = expected_sdl
        classified.append((path, expected_sdl))

    pure = [p for p, is_sdl in classified if not is_sdl]
    sdl = [p for p, is_sdl in classified if is_sdl]
    if len(pure) != EXPECTED_NON_SDL_COUNT:
        preflight_errors.append(
            f"Expected {EXPECTED_NON_SDL_COUNT} non-SDL tests, discovered {len(pure)}"
        )
    if len(sdl) != EXPECTED_SDL_COUNT:
        preflight_errors.append(
            f"Expected {EXPECTED_SDL_COUNT} SDL tests, discovered {len(sdl)}"
        )

    print(
        f"Discovered {len(tests)} tests: {len(pure)} non-SDL, {len(sdl)} Pygame/SDL",
        flush=True,
    )
    print(f"Per-test timeout: {TEST_TIMEOUT_SECONDS}s", flush=True)
    if args.skip_sdl:
        print(
            "WARNING: --skip-sdl is local-only; skipped tests remain a deployment blocker.",
            flush=True,
        )

    save_dir = ROOT / "data/player"
    save_dir.mkdir(parents=True, exist_ok=True)
    original = {
        p.relative_to(ROOT).as_posix(): p.read_bytes()
        for p in save_dir.rglob("*.json")
    }
    child_env = os.environ.copy()
    child_env.setdefault("PYTHONUTF8", "1")
    child_env.setdefault("PYTHONIOENCODING", "utf-8")
    child_env.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    child_env.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    child_env.setdefault("SDL_VIDEODRIVER", "dummy")
    child_env.setdefault("SDL_AUDIODRIVER", "dummy")

    results = []
    try:
        for path in pure + sdl:
            rel = path.relative_to(ROOT).as_posix()
            if args.skip_sdl and path.name in SDL_TEST_FILES:
                results.append({
                    "test": rel, "status": "SKIP", "seconds": 0.0,
                    "stdout": "", "stderr": "pygame-ce runtime tests skipped in local-only mode",
                })
                print(f"[SKIP] {rel}", flush=True)
                continue

            started = time.perf_counter()
            try:
                proc = subprocess.run(
                    [sys.executable, str(path)],
                    cwd=str(ROOT),
                    env=child_env,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=TEST_TIMEOUT_SECONDS,
                    check=False,
                )
                elapsed = round(time.perf_counter() - started, 3)
                stdout, stderr = proc.stdout or "", proc.stderr or ""
                status = "PASS" if proc.returncode == 0 else "FAIL"
                error = None if proc.returncode == 0 else f"exit={proc.returncode}"
            except subprocess.TimeoutExpired as exc:
                elapsed = round(time.perf_counter() - started, 3)
                stdout, stderr = as_text(exc.stdout), as_text(exc.stderr)
                status, error = "FAIL", f"timeout after {TEST_TIMEOUT_SECONDS}s"
            except Exception as exc:
                elapsed = round(time.perf_counter() - started, 3)
                stdout, stderr = "", ""
                status, error = "FAIL", f"{type(exc).__name__}: {exc}"

            results.append({
                "test": rel, "status": status, "seconds": elapsed,
                "stdout": stdout, "stderr": stderr, "error": error,
            })
            print(f"[{status}] {rel} ({elapsed:.3f}s)", flush=True)
            if stdout:
                print(stdout.rstrip(), flush=True)
            if stderr:
                print(stderr.rstrip(), file=sys.stderr, flush=True)
            if error:
                print("ERROR:", error, flush=True)

    finally:
        # Restore every save JSON exactly as it was before tests, and remove test-created saves.
        for p in save_dir.rglob("*.json"):
            rel = p.relative_to(ROOT).as_posix()
            if rel not in original:
                p.unlink(missing_ok=True)
        for rel, data in original.items():
            p = ROOT / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)

    passed = sum(r["status"] == "PASS" for r in results)
    failed = sum(r["status"] == "FAIL" for r in results)
    skipped = sum(r["status"] == "SKIP" for r in results)
    report = {
        "expected_total": EXPECTED_TEST_COUNT,
        "expected_non_sdl": EXPECTED_NON_SDL_COUNT,
        "expected_sdl": EXPECTED_SDL_COUNT,
        "total_discovered": len(tests),
        "non_sdl": len(pure),
        "sdl": len(sdl),
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "preflight_errors": preflight_errors,
        "results": results,
    }
    (output / "test_results.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    lines = [
        "Magic Academy RPG complete regression report",
        f"Expected: {EXPECTED_TEST_COUNT} ({EXPECTED_NON_SDL_COUNT} non-SDL, {EXPECTED_SDL_COUNT} SDL)",
        f"Discovered: {len(tests)} ({len(pure)} non-SDL, {len(sdl)} SDL)",
        f"Passed: {passed}",
        f"Failed: {failed}",
        f"Skipped: {skipped}",
        f"Preflight errors: {len(preflight_errors)}",
        "",
    ]
    for err in preflight_errors:
        lines.extend(["[PREFLIGHT FAIL] " + err, ""])
    for result in results:
        lines.append(
            f"[{result['status']}] {result['test']} ({result['seconds']:.3f}s)"
        )
        if result.get("error"):
            lines.append("ERROR: " + result["error"])
        if result.get("stdout"):
            lines.extend(["--- STDOUT ---", result["stdout"].rstrip()])
        if result.get("stderr"):
            lines.extend(["--- STDERR ---", result["stderr"].rstrip()])
        lines.append("")
    report_path = output / "test_report.txt"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("\n=== COMPLETE TEST SUMMARY ===", flush=True)
    print(
        f"PASS {passed} | FAIL {failed} | SKIP {skipped} | "
        f"TOTAL {len(tests)} | PREFLIGHT ERRORS {len(preflight_errors)}",
        flush=True,
    )
    print("Full report:", report_path, flush=True)

    if preflight_errors or failed or skipped or len(tests) != EXPECTED_TEST_COUNT:
        print(
            "DEPLOYMENT BLOCKED: resolve every failure; all 55 tests must PASS with zero SKIP.",
            flush=True,
        )
        return 1

    print("All 55 expected tests passed; deployment gate may proceed.", flush=True)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
