"""V9.8.5 test runner, preserving the V9.8.4 full suite as historical fixtures.
Only tests whose original contracts remain valid are included, plus the expanded 24-NPC
and 12-seat tests. Full SDL is mandatory for final acceptance; this runner never
claims SDL PASS when Pygame is missing.
"""
import os,sys,subprocess,json,argparse
from pathlib import Path
R=Path(__file__).resolve().parents[1]
TEST_FILES=['test_equipment_v7.py', 'test_guard_ai_v7.py', 'test_segmented_shelves.py', 'test_shop_logic.py', 'test_v9_1_hall_entry.py', 'test_v9_2_hall_input.py', 'test_v9_4_1_key_preservation.py', 'test_v9_4_2_hall_streaming.py', 'test_v9_4_3_decals.py', 'test_v9_4_input.py', 'test_v9_5_1_error_recovery.py', 'test_v9_5_library_passages.py', 'test_v9_6_7_chair_pixel_and_split_geometry.py', 'test_v9_6_map_and_character_regression.py', 'test_v9_6_no_airwalls.py', 'test_v9_7_5_initial_facing_unit.py', 'test_v9_7_6_pose_aware_preload.py', 'test_v9_7_7_npc_height_contract.py', 'test_v9_7_8_legacy_runtime_height.py', 'test_v9_8_5_npc_integrated_static.py', 'test_v9_8_5_npc_dialogues.py', 'test_v9_8_5_npc_sdl_runtime.py']
SDL='test_v9_8_5_npc_sdl_runtime.py'
p=argparse.ArgumentParser();p.add_argument('--static-only',action='store_true');a=p.parse_args()
reports=[]
for name in TEST_FILES:
    if name==SDL and a.static_only:
        print('UNVERIFIED SDL:',name,flush=True)
        continue
    cmd=[sys.executable,str(R/'tests'/name)]
    try:
        res=subprocess.run(cmd,cwd=R,env={**os.environ,'PYTHONPATH':str(R),'SDL_VIDEODRIVER':'dummy','SDL_AUDIODRIVER':'dummy'},capture_output=True,text=True,timeout=180)
        code=res.returncode;output=(res.stdout or '')+'\n'+(res.stderr or '')
    except subprocess.TimeoutExpired:
        code=124;output='test timeout (180s)'
    reports.append({'test':name,'returncode':code,'output':output[-4000:]})
    print(('PASS' if code==0 else 'FAIL'),name,flush=True)
    if code!=0:print(output[-900:],flush=True)
Path(os.environ.get('RPG_V985_TEST_REPORT',str(R/'V985_Runtime_Test_Result.json'))).write_text(json.dumps(reports,ensure_ascii=False,indent=2),encoding='utf-8')
pas=sum(x['returncode']==0 for x in reports);fail=len(reports)-pas
print(f'V9.8.5: {pas} PASS, {fail} FAIL, SDL={"UNVERIFIED" if a.static_only else "EXECUTED"}',flush=True)
if a.static_only:
    sys.exit(2)  # diagnostic only, cannot be claimed full pass
sys.exit(0 if fail==0 and len(reports)==len(TEST_FILES) else 1)
