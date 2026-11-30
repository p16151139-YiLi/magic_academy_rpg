"""V9.8.11: preserved regressions plus player-only transparency and mandatory SDL runtime.

Legacy V9.8.5 static checks contain outdated 'embedded chair' requirements;
the new v986 contract checks both independently drawn library chairs and still-
composited classroom seats, including seat collision/path and transparent edges.
"""
import os,sys,subprocess,json,argparse
from pathlib import Path
R=Path(__file__).resolve().parents[1]
TESTS=[
 'test_equipment_v7.py','test_guard_ai_v7.py','test_segmented_shelves.py',
 'test_shop_logic.py','test_v9_1_hall_entry.py','test_v9_2_hall_input.py',
 'test_v9_4_1_key_preservation.py','test_v9_4_2_hall_streaming.py',
 'test_v9_4_3_decals.py','test_v9_4_input.py',
 'test_v9_5_1_error_recovery.py','test_v9_5_library_passages.py',
 'test_v9_6_7_chair_pixel_and_split_geometry.py','test_v9_6_map_and_character_regression.py',
 'test_v9_6_no_airwalls.py','test_v9_7_5_initial_facing_unit.py',
 'test_v9_7_6_pose_aware_preload.py','test_v9_7_7_npc_height_contract.py',
 'test_v9_7_8_legacy_runtime_height.py',
 'test_v986_visual_collision_contract.py','test_v987_precise_colliders.py','test_v9_8_5_npc_dialogues.py',
 'test_v9_8_5_npc_sdl_runtime.py', 'test_v989_player_transparency.py',
 'test_v989_player_transparency_sdl.py',
 'test_v9810_character_info_rendering.py', 'test_v9810_character_info_sdl.py',
 'test_v9811_player_menu_contract.py', 'test_v9811_player_menu_sdl.py'
]
SDL={'test_v9_8_5_npc_sdl_runtime.py', 'test_v989_player_transparency_sdl.py', 'test_v9810_character_info_sdl.py', 'test_v9811_player_menu_sdl.py'}
p=argparse.ArgumentParser();p.add_argument('--static-only',action='store_true');a=p.parse_args()
reports=[]
for name in TESTS:
 if name in SDL and a.static_only:
  print('UNVERIFIED SDL:',name,flush=True)
  continue
 try:
  res=subprocess.run([sys.executable,str(R/'tests'/name)],cwd=R,
   env={**os.environ,'PYTHONPATH':str(R),'SDL_VIDEODRIVER':'dummy','SDL_AUDIODRIVER':'dummy'},
   capture_output=True,text=True,timeout=150)
  code=res.returncode;out=(res.stdout or '')+'\n'+(res.stderr or '')
 except subprocess.TimeoutExpired:
  code=124;out='timeout'
 reports.append({'test':name,'returncode':code,'output':out[-3000:]})
 print(('PASS' if code==0 else 'FAIL'),name,flush=True)
 if code:print(out[-1500:],flush=True)
report=Path(os.environ.get('RPG_V9811_TEST_REPORT',str(R/'V9811_Test_Result.json')))
report.write_text(json.dumps(reports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
passed=sum(r['returncode']==0 for r in reports)
failed=len(reports)-passed
print(f'V9811: {passed} PASS, {failed} FAIL, SDL={"NOT EXECUTED" if a.static_only else "EXECUTED"}',flush=True)
if a.static_only:sys.exit(2 if failed==0 else 1)  # never represent it as a full pass
sys.exit(0 if failed==0 and len(reports)==len(TESTS) else 1)
