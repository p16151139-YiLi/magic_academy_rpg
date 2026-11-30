"""Whole-project consistency gate: release, assets, test inventory and Colab gate."""
from pathlib import Path
import ast
import json
import re
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
config = json.loads((ROOT / "project_config.json").read_text(encoding="utf-8"))
manifest = json.loads((ROOT / "data/release_manifest.json").read_text(encoding="utf-8"))
version = "V" + config["version"]
assert version == "V9.8.4"
assert manifest["version"] == version
assert manifest["archive_name"] == "Magic_Academy_RPG_V9_8_4_Full_Project_Map_Furniture_Integrated.zip"
assert manifest["colab_notebook"] == "Magic_Academy_RPG_V9_8_4_Colab_Map_Furniture_Audit_Deploy.ipynb"
assert version in (ROOT / "scenes/game_scene.py").read_text(encoding="utf-8")
assert version in (ROOT / "README.md").read_text(encoding="utf-8")
assert (ROOT / "V9_8_4_RELEASE.md").is_file()
assert (ROOT / "V9_8_4_Test_Report.txt").is_file()
assert (ROOT / "V9_8_4_Colab_Quick_Start.txt").is_file()
assert (ROOT / "V9_8_4_FILE_DIFF_REPORT.txt").is_file()
assert (ROOT / "V9_8_4_Local_Test_Run.txt").is_file()

# All seven map image references must resolve.
map_files = list((ROOT / "data/maps").glob("*.json"))
assert len(map_files) == 7, len(map_files)
for path in map_files:
    data = json.loads(path.read_text(encoding="utf-8"))
    refs = []
    for group in ("occluders", "decals", "furniture"):
        refs.extend(item["image"] for item in data.get(group, []) if item.get("image"))
    refs.extend(value for value in data.get("layers", {}).values() if isinstance(value, str))
    if data.get("background"):
        refs.append(data["background"])
    for rel in refs:
        assert (ROOT / rel).is_file(), (path.name, rel)

# Validate all explicit assets/ references anywhere in data JSON.
def walk_strings(value):
    if isinstance(value, dict):
        for child in value.values():
            yield from walk_strings(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk_strings(child)
    elif isinstance(value, str) and value.startswith("assets/"):
        yield value

for data_file in (ROOT / "data").rglob("*.json"):
    payload = json.loads(data_file.read_text(encoding="utf-8"))
    for rel in walk_strings(payload):
        assert (ROOT / rel).is_file(), (data_file.relative_to(ROOT), rel)

npc_manifest = json.loads((ROOT / "data/npcs/sprite_direction_manifest.json").read_text(encoding="utf-8"))
all_npcs = [
    npc
    for path in map_files
    for npc in json.loads(path.read_text(encoding="utf-8")).get("npcs", [])
]
assert len(all_npcs) == 16
assert {npc["sprite"] for npc in all_npcs} == set(npc_manifest["sprites"])
for sprite, entry in npc_manifest["sprites"].items():
    if entry["mode"] == "four_direction_atlas":
        rel = entry["atlas"]
        assert (ROOT / rel).is_file(), (sprite, rel)
        with Image.open(ROOT / rel) as image:
            assert image.mode == "RGBA" and image.width % 4 == 0 and image.height % 4 == 0
    elif entry["mode"] == "seated_only":
        assert entry.get("active_directions") == ["down"]
        for rel in entry.get("seated_assets", {}).values():
            assert (ROOT / rel).is_file(), (sprite, rel)
    else:
        raise AssertionError((sprite, entry["mode"]))

# Every Python file parses and every JSON file is valid.
for path in ROOT.rglob("*.py"):
    if "__pycache__" not in path.parts:
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path.relative_to(ROOT)))
for path in ROOT.rglob("*.json"):
    json.loads(path.read_text(encoding="utf-8"))

# The test runner pins its exact inventory and SDL classification.
runner_path = ROOT / "tests/run_all_tests.py"
runner_tree = ast.parse(runner_path.read_text(encoding="utf-8"))
assignments = {}
for node in runner_tree.body:
    if isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name):
                assignments[target.id] = node.value
expected_files = ast.literal_eval(assignments["EXPECTED_TEST_FILES"])
sdl_node = assignments["SDL_TEST_FILES"]
assert isinstance(sdl_node, ast.Call) and sdl_node.func.id == "frozenset"
expected_sdl = set(ast.literal_eval(sdl_node.args[0]))
actual_files = sorted(path.name for path in (ROOT / "tests").glob("test_*.py"))
assert sorted(expected_files) == actual_files, (expected_files, actual_files)
assert len(expected_files) == 55
assert len(expected_sdl) == 15
assert assignments["EXPECTED_TEST_COUNT"].value == 55
assert assignments["EXPECTED_NON_SDL_COUNT"].value == 40
assert assignments["EXPECTED_SDL_COUNT"].value == 15
assert assignments["TEST_TIMEOUT_SECONDS"].value >= 120

# Verify the Colab installer, live progress runner, exact result gate and no SDL skip.
nb_path = ROOT / "Magic_Academy_RPG_V9_8_4_Colab_Map_Furniture_Audit_Deploy.ipynb"
assert nb_path.is_file()
nb = json.loads(nb_path.read_text(encoding="utf-8"))
assert nb.get("nbformat") == 4
cells = ["".join(cell.get("source", [])) for cell in nb["cells"]]
assert any("tests/run_all_tests.py" in cell for cell in cells)
assert any("EXPECTED_PROJECT_PAYLOAD_SHA256" in cell for cell in cells)
upload_cell = next(cell for cell in cells if "EXPECTED_PROJECT_PAYLOAD_SHA256" in cell)
assert "source_name != EXPECTED_ARCHIVE" not in upload_cell
assert "Magic_Academy_RPG_V9_8_4_Full_Project_Map_Furniture_Integrated.zip" in upload_cell
assert "Magic_Academy_RPG_V9_8_4_Colab_Map_Furniture_Audit_Deploy.ipynb" in upload_cell
assert "PurePosixPath" in upload_cell and "S_ISLNK" in upload_cell
assert "UPLOAD_VERIFIED = True" in upload_cell
assert any("DEPENDENCY_PREFLIGHT_PASSED = True" in cell for cell in cells)
assert any("TEST_GATE_PASSED = True" in cell for cell in cells)
assert any("STATIC_AUDIT_PASSED = True" in cell for cell in cells)
assert any("SDL_ASSET_AUDIT_PASSED = True" in cell for cell in cells)
assert any("BUILD_VERIFIED = True" in cell for cell in cells)
assert any("GITHUB_PUSH_VERIFIED = True" in cell for cell in cells)
assert any("PAGES_VERIFIED = True" in cell for cell in cells)
visual_cell = next(cell for cell in cells if "Map_Design_vs_Runtime" in cell)
assert "design_reference" in visual_cell and "_world.png" in visual_cell
assert any(re.search(r"EXPECTED_PROJECT_PAYLOAD_SHA256\s*=\s*['\"]([0-9a-f]{64})['\"]", cell) for cell in cells)
assert any('pygame-ce==2.5.8' in cell for cell in cells)
assert any("subprocess.Popen" in cell for cell in cells)
assert any("metadata.version" in cell for cell in cells)
assert any("Pygbag CLI preflight failed" in cell for cell in cells)
assert any("timeout=1200" in cell for cell in cells)
assert any("time.monotonic()+120" in cell for cell in cells)
assert any("EXPECTED_TOTAL = 55" in cell for cell in cells)
assert any("EXPECTED_SDL = 15" in cell for cell in cells)
assert any("remove_stale_managed_files" in cell for cell in cells)
assert any("Magic_Academy_RPG_V*_NPC_Facing_Sync.zip" in cell for cell in cells)
assert any("Magic_Academy_RPG_V*_Legacy_Runtime_Height_Fix.zip" in cell for cell in cells)
assert any("Magic_Academy_RPG_V*_Full_Audit_Clean_Release*.zip" in cell for cell in cells)
assert not any("--skip-sdl" in cell for cell in cells)
assert not any("tests/test_v9_7_6_pose_aware_preload.py" in cell and "required = [" in cell for cell in cells)

# Legacy SDL smoke tests must assert the current modular furniture / NPC pose contracts.
v8_smoke = (ROOT / "tests/test_v8_pygame_smoke.py").read_text(encoding="utf-8")
assert "renderer.furniture" in v8_smoke
assert "sprites.preload" in v8_smoke
assert "renderer.occluders" in v8_smoke and "renderer.furniture" in v8_smoke and "renderer.decals" in v8_smoke
assert "assert len(renderer.occluders)>=1" not in v8_smoke

pose_smoke = (ROOT / "tests/test_v9_5_1_full_pygame_smoke.py").read_text(encoding="utf-8")
assert "sprite_lib.preload(sprite, pose, direction)" in pose_smoke
assert "seated_placements == 1" in pose_smoke
assert "len(atlas_names) == 15" in pose_smoke
assert "sprite_lib.frames(npc['sprite'])" not in pose_smoke

geometry_smoke = (ROOT / "tests/test_v9_5_pygame_runtime.py").read_text(encoding="utf-8")
assert "furniture_world_rects" in geometry_smoke
assert "library_reading_table_left" in geometry_smoke
assert "controller.rect.right<=165" not in geometry_smoke

# Prevent old root-level release copies and obsolete generation scripts.
assert not list(ROOT.glob("V9_7_[0-9]*_RELEASE.md"))
assert not list(ROOT.glob("V9_7_[0-9]*_Test_Report.txt"))
for obsolete in (
    "build_v973_previews.py",
    "build_v974_previews.py",
    "build_v975_previews.py",
    "make_seat_variants.py",
    "assets/ui/inventory/inventory_template.png",
    "assets/characters/npcs/npc_selena.png",
    "assets/characters/npcs/npc_erin.png",
    "assets/characters/npcs/npc_guard.png",
    "assets/characters/npcs/npc_cora_sitting_up_v965.png",
    "assets/characters/npcs/npc_selena_sitting_down_v968.png",
    "assets/maps/backgrounds/academy_hall_preview.png",
    "assets/maps/foreground/hall_door_arch_only.png",
):
    assert not (ROOT / obsolete).exists(), ("obsolete asset remains", obsolete)

# The old contradictory NPC height bounds must never return.
for path in (ROOT / "tests").glob("test_*.py"):
    source = path.read_text(encoding="utf-8")
    assert not re.search(r"^\s*assert\s+67\s*<=\s*bbox\.height\s*<=\s*85\s*(?:,.*)?$", source, re.M), (path, "stale height range")
    assert not re.search(r"^\s*assert\s+79\s*<=\s*h\s*<=\s*93\s*(?:,.*)?$", source, re.M), (path, "stale height range")

print("PASS whole-project integrity: release metadata, maps, NPCs, active assets, exact 55-test inventory, SDL classification, Colab install/runner/deploy gate.")
