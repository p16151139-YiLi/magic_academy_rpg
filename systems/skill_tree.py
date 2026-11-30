"""V9.8.60: source-of-truth for 19 user-approved skills; no pygame dependency.

Skills are *unlocked* only by quest completion hooks. Skill points upgrade levels,
not replace the prerequisite quest. Hidden skill books live in a separate registry.
"""
import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / 'data/skills/skill_tree.json'
CLASSES = ('balanced_mage', 'melee_mage', 'ranged_mage')
COMMON = ('mana_recovery','mental_strength','magic_bolt')
LEGACY_IDS = {'mana_stream','arcane_precision','protective_aura',
              'balanced_flow','balanced_control','balanced_resonance',
              'melee_enchant','melee_guard','melee_vanguard',
              'ranged_aim','ranged_focus','ranged_surge'}

@lru_cache(maxsize=1)
def definitions():
    data=json.loads(SKILLS.read_text(encoding='utf8'))
    skills=data['skills']
    assert len({s['id'] for s in skills}) == len(skills)
    for s in skills:
        assert s['scope'] in ('all',*CLASSES)
        assert len(s['costs']) == s['max_level']-1
    return data

def all_skills():
    return {s['id']:s for s in definitions()['skills']}

def available_skills(class_id):
    return [s for s in definitions()['skills'] if s['scope'] in ('all',class_id)]


# V9.8.61: profession-specific presentation of the available skills.
# This changes only the skill-tree menu layout, not unlocks or combat data.
SKILL_CATEGORY_LAYOUT = {
    'melee_mage': (
        ('common', '通用技能', COMMON),
        ('profession', '近戰專屬', (
            'melee_mana_fortify', 'melee_defense_conversion',
            'melee_empowered_slash', 'melee_last_stand', 'guardian_slash')),
    ),
    'ranged_mage': (
        ('common', '通用技能', COMMON),
        ('profession', '遠程專屬', (
            'ranged_meteor', 'ranged_explosive_bolt', 'ranged_focus',
            'ranged_arcane_power', 'ranged_mana_shield', 'guardian_lightning')),
    ),
    'balanced_mage': (
        ('common', '通用技能', COMMON),
        ('core', '均衡核心', (
            'balanced_form', 'balanced_drive', 'balanced_spirit', 'guardian_binding')),
        ('ranged_form', '遠程型態', (
            'balanced_arrow', 'balanced_burst')),
        ('melee_form', '近戰型態', (
            'balanced_slash', 'balanced_lifesteal', 'balanced_haste')),
    ),
}


def skill_categories(class_id):
    """Only return the current class's skills; never display another class.

    Returns ordered immutable-safe dicts with category id/title/skills. For the
    balanced mage, two forms get separate sections while their shared upgrade
    investment is still handled exclusively by CharacterProgression.
    """
    if class_id not in SKILL_CATEGORY_LAYOUT:
        return []
    owned = {s['id']: s for s in available_skills(class_id)}
    categories = []
    visible_ids = []
    for category_id, title, skill_ids in SKILL_CATEGORY_LAYOUT[class_id]:
        skills = [owned[skill_id] for skill_id in skill_ids]
        categories.append({'id': category_id, 'title': title, 'skills': skills})
        visible_ids.extend(skill_ids)
    if len(visible_ids) != len(set(visible_ids)) or set(visible_ids) != set(owned):
        raise ValueError('職業技能頁籤與實際技能資料不一致')
    return categories

@lru_cache(maxsize=len(CLASSES))
def skill_point_budget(class_id):
    groups = {skill['upgrade_group']: sum(skill['costs'])
              for skill in available_skills(class_id)}
    return sum(groups.values())


def sync_level_skill_points(data):
    """Credit the level-based supplement once, preserving earned quest SP."""
    rules = definitions()
    steps = rules['character_level_cap'] - 1
    base = rules['points_per_level']
    levels = min(steps, max(0, data.get('level', 1) - 1))
    extra = max(0, skill_point_budget(data.get('class_id', 'balanced_mage')) - base * steps)
    earned = levels * extra // steps
    previous = data.get('level_skill_point_supplement', 0)
    data['skill_points'] += earned - previous
    data['level_skill_point_supplement'] = earned


def normalize(data):
    """One-time legacy migration; preserves save stats, refunds obsolete points."""
    cid=data.get('class_id','balanced_mage')
    if data.get('skill_schema_version',0)<2:
        legacy=data.get('unlocked_skills',[])
        if not isinstance(legacy,list): legacy=[]
        refunded=len(set(legacy)&LEGACY_IDS)
        original=max(0,int(data.get('skill_points',max(0,int(data.get('level',1))-refunded))))
        # Old version earned 1 SP/level; preserve the originally obtained level-ups.
        data['skill_points']=original+refunded+2*(max(1,int(data.get('level',1)))-1)
        data['legacy_skill_archive']=list(dict.fromkeys(legacy))
        data['skill_levels']={}
        data['skill_schema_version']=2
    if not isinstance(data.get('skill_levels'),dict): data['skill_levels']={}
    valid={s['id']:s for s in available_skills(cid)}
    levels={}
    for sid,lv in data['skill_levels'].items():
        if sid in valid and isinstance(lv,int) and not isinstance(lv,bool) and lv>0:
            levels[sid]=min(lv,valid[sid]['max_level'])
    # The two attack forms must share exactly one upgrade investment.
    if cid=='balanced_mage' and 'balanced_arrow' in levels and 'balanced_slash' in levels:
        lv=min(levels['balanced_arrow'],levels['balanced_slash'])
        levels['balanced_arrow']=levels['balanced_slash']=lv
    data['skill_levels']=levels
    if not isinstance(data.get('skill_points'),int):data['skill_points']=0
    data['skill_points']=max(0,data['skill_points'])
    sync_level_skill_points(data)
    q=data.setdefault('skill_quest_flags',{})
    if not isinstance(q,dict):q={};data['skill_quest_flags']=q
    q.setdefault('beginner_complete',False)
    if not isinstance(q.get('breakthrough'),dict):q['breakthrough']={}
    if not isinstance(data.get('hidden_quest_attempts'),dict):data['hidden_quest_attempts']={}
    if not isinstance(data.get('hidden_skill_books'),list):data['hidden_skill_books']=[]
    if not isinstance(data.get('hidden_skills'),list):data['hidden_skills']=[]
    if cid == 'ranged_mage' and q['breakthrough'].get(cid):
        levels.setdefault('ranged_explosive_bolt', 1)
    data['unlocked_skills']=list(levels)
    return data

def level_of(data,sid):
    return int(data.get('skill_levels',{}).get(sid,0))

def skill_value(skill, level, field, default=0):
    val=skill['effect'].get(field,default)
    if isinstance(val,list):
        return val[max(0,min(len(val)-1,level-1))] if level>0 else default
    return val

def level_cost(data,sid):
    skill=all_skills().get(sid)
    if not skill or skill['scope'] not in ('all',data.get('class_id')):return None
    current=level_of(data,sid)
    if current<1 or current>=skill['max_level']:return None
    return skill['costs'][current-1]

def upgrade_status(data,sid):
    skill=all_skills().get(sid)
    if not skill or skill['scope'] not in ('all',data.get('class_id')):return 'wrong_class'
    current=level_of(data,sid)
    if not current:return 'quest_locked'
    if current>=skill['max_level']:return 'maxed'
    return 'available' if data.get('skill_points',0)>=level_cost(data,sid) else 'no_points'

def unlock_status(data,sid):
    return upgrade_status(data,sid)

def stat_bonuses(data):
    skills=all_skills();aggregate={}
    for sid,lv in data.get('skill_levels',{}).items():
        skill=skills.get(sid)
        if not skill or skill['scope'] not in ('all',data.get('class_id')):continue
        if sid in ('mental_strength','ranged_focus'):
            amount=skill_value(skill,lv,'max_mp')
            aggregate['max_mp']=aggregate.get('max_mp',0)+amount
    return aggregate

def passive_value(data,sid,field):
    skill=all_skills().get(sid)
    level=level_of(data,sid)
    if not skill or not level or skill['scope'] not in ('all',data.get('class_id')):return 0
    return skill_value(skill,level,field)
