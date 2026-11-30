from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import zlib
ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/mnt/data')
selected=[
 'README.md','project_config.json','V9_8_30_CLASSROOM_PRECISE_COLLISION_REPORT.md',
 'data/maps/academy_classroom.json','data/collision_grids/academy_classroom.json',
 'tools/rebuild_classroom_v9830_collision.py','tools/verify_classroom_v9830_collision.py','tools/render_classroom_v9830_collision.py',
]
selected += sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/'docs/classroom_v9830').glob('*') if p.is_file())
patch=OUT/'Magic_Academy_RPG_V9_8_30_Classroom_Collision_Changes_Only.zip'
with ZipFile(patch,'w',ZIP_DEFLATED,compresslevel=8) as z:
 for fn in selected:z.write(ROOT/fn,fn)
assert all((ROOT/fn).is_file() for fn in selected)
with ZipFile(patch) as z:
 assert z.testzip() is None
 print('Patch',patch,round(patch.stat().st_size/1e6,2),'MB',len(z.namelist()),'files')

# The project ZIP intentionally does not redistribute fonts; users retain
# their previously supplied fonts when overlaying this version on V9.8.29.
full=OUT/'Magic_Academy_RPG_V9_8_30_GitHub_Project_Keep_Existing_Fonts.zip'
files=sorted(p for p in ROOT.rglob('*') if p.is_file() and not any(part in {'__pycache__','.pytest_cache','.git'} for part in p.parts)
             and p.suffix.lower() not in {'.ttf','.otf','.woff','.woff2'}
             and not p.name.endswith(('.pyc','.pyo')))
with ZipFile(full,'w',ZIP_DEFLATED,compresslevel=5) as z:
 for p in files:z.write(p,p.relative_to(ROOT).as_posix())
with ZipFile(full) as z:
 assert z.testzip() is None
 assert 'main.py' in z.namelist() and 'data/maps/academy_classroom.json' in z.namelist()
 assert not any(i.endswith(('.ttf','.otf','.woff','.woff2')) for i in z.namelist())
 print('Project',full,round(full.stat().st_size/1e6,2),'MB',len(z.namelist()),'files')
