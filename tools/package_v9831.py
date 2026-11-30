from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import json
R=Path(__file__).resolve().parents[1]
OUT=Path('/mnt/data')
selected=[
 'project_config.json','V9_8_31_CLASSROOM_REAR_SHELF_DESK_COLLISION_REPORT.md',
 'data/maps/academy_classroom.json','data/collision_grids/academy_classroom.json',
 'tools/rebuild_classroom_v9831_collision.py','tools/verify_classroom_v9831_collision.py',
 'tools/render_classroom_v9831_actual_assets.py',
]
selected.extend(sorted(p.relative_to(R).as_posix() for p in (R/'docs/classroom_v9831').glob('*.png')))
patch=OUT/'Magic_Academy_RPG_V9_8_31_Classroom_Collision_Changes_Only.zip'
with ZipFile(patch,'w',ZIP_DEFLATED,compresslevel=7) as z:
 for fn in selected:z.write(R/fn,fn)
with ZipFile(patch) as z:
 assert z.testzip() is None
 assert 'data/maps/academy_classroom.json' in z.namelist()
 print('PATCH',patch,round(patch.stat().st_size/1e6,2),'MB',len(z.namelist()),'files')
full=OUT/'Magic_Academy_RPG_V9_8_31_GitHub_Project_Keep_Existing_Fonts.zip'
files=sorted(p for p in R.rglob('*') if p.is_file() and not any(part in {'__pycache__','.pytest_cache','.git'} for part in p.parts)
             and p.suffix.lower() not in {'.ttf','.otf','.woff','.woff2'}
             and not p.name.endswith(('.pyc','.pyo')))
with ZipFile(full,'w',ZIP_DEFLATED,compresslevel=5) as z:
 for p in files:z.write(p,p.relative_to(R).as_posix())
with ZipFile(full) as z:
 assert z.testzip() is None
 assert 'main.py' in z.namelist() and 'data/maps/academy_classroom.json' in z.namelist()
 assert not any(fn.endswith(('.ttf','.otf','.woff','.woff2')) for fn in z.namelist())
 print('FULL',full,round(full.stat().st_size/1e6,2),'MB',len(z.namelist()),'files')
