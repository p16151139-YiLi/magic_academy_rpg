"""Strict fail-closed integration gate.

Never publish or label a ZIP final unless EVERY required source, visual
reference and genuine SDL GameScene screenshot is present and verified.
This file does not render screenshots or generate replacement artwork.
"""
from __future__ import annotations
from pathlib import Path
import hashlib,json
from PIL import Image,ImageChops

ROOT=Path(__file__).resolve().parents[1]
VFX=ROOT/'assets/effects/skills/v9896'
RUNTIME=ROOT/'systems/remaining_skill_art.py'
DRAW=ROOT/'systems/combat_skill_renderer.py'
MAN=json.loads((VFX/'manifest.json').read_text('utf8'))
SHEETS={x['skill']:x for x in MAN['sheets']}
SKILLS={
 'magic_bolt_cast','melee_empowered_slash','melee_defense_conversion',
 'melee_mana_fortify','melee_last_stand','ranged_meteor','ranged_mana_shield',
 'balanced_form_to_melee','balanced_form_to_ranged',
 'balanced_arrow','balanced_burst','balanced_slash'
}
# These original cast/beam/arrow actor animations were previously approved;
# do not replace them with AI-generated imitation actors.
APPROVED_ORIGINAL_ACTOR={'balanced_arrow','balanced_burst','balanced_slash'}
PASSIVE_EVENTS={
 'balanced_spirit_gain','balanced_spirit_spend','balanced_spirit_decay',
 'balanced_lifesteal','balanced_haste','balanced_drive'
}


def verify():
 issues=[]
 if not SKILLS <= SHEETS.keys():issues.append('missing_active_sheet')
 if 'v9896' not in RUNTIME.read_text('utf8'):issues.append('wrong_runtime_sheet_root')
 for skill,row in SHEETS.items():
  p=ROOT/row['file']
  if not p.is_file():issues.append(f'{skill}:missing_file');continue
  with Image.open(p) as img:
   w,h=row['frame_size'];count=row['frames_per_direction']
   if img.mode!='RGBA' or img.size!=(w*count,h*4):
    issues.append(f'{skill}:wrong_layout');continue
   if img.getchannel('A').getextrema()[0]>=255:
    issues.append(f'{skill}:opaque_background')
   if len({hashlib.sha256(img.crop((c*w,r*h,(c+1)*w,(r+1)*h)).tobytes()).hexdigest()
           for r in range(4) for c in range(count)})<count*3:
    issues.append(f'{skill}:repeated_frames')
  if skill in SKILLS and skill not in APPROVED_ORIGINAL_ACTOR and not row.get('generation_method','').startswith('AI image generation'):
   issues.append(f'{skill}:unapproved_programmatic_asset')
 for sid in PASSIVE_EVENTS:
  p=ROOT/f'assets/effects/skills/v9893/{sid}_4dir_12.png'
  if not p.exists():issues.append(f'{sid}:missing_event_animation')
  # Intentional fail until provenance and aesthetics are explicitly verified.
  issues.append(f'{sid}:no_verified_ai_art')
 try:
  import pygame  # noqa: F401
 except ImportError:
  issues.append('real_SDL_game_visual_capture_not_possible_here')
 screenshot_report=ROOT/'V9896_REAL_GAME_FRAMES/V9896_REAL_GAME_REPORT.json'
 if not screenshot_report.is_file():
  issues.append('no_real_gamescene_screenshot_audit')
 else:
  report=json.loads(screenshot_report.read_text('utf8'))
  if report.get('method')!='Actual SDL GameScene.draw()' or len(report.get('active_skill_cases',{}))!=56:
   issues.append('real_screenshot_report_incomplete')
  for row in report.get('real_screenshots',[]):
   p=screenshot_report.parent/row['file']
   if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=row['sha256']:
    issues.append('real_screenshot_checksum_mismatch')
    break
 return {'release_approved':not issues,'source_art_version':MAN['version'],
         'known_good_original_actor_ids':sorted(APPROVED_ORIGINAL_ACTOR),
         'errors':issues,'checks':{'sheets':len(SHEETS),'passive_events':len(PASSIVE_EVENTS)}}

if __name__=='__main__':
 report=verify()
 path=ROOT/'V9896_RELEASE_GATE_PRIVATE.json'
 path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print('Final release:', 'APPROVED' if report['release_approved'] else 'BLOCKED (not final)',
       'issues:',len(report['errors']))
 if not report['release_approved']:raise SystemExit(2)
