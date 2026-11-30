"""Persistent equipment rolls and their projection into the item database."""
from uuid import uuid4

WEAPONS = {
    'apprentice_staff': ('遺跡法杖', ('ranged_mage', 'balanced_mage')),
    'arc_dual_weapon': ('弧光雙形武器', ('balanced_mage',)),
    'magic_blade': ('遺跡魔法劍', ('melee_mage', 'balanced_mage')),
}
AFFIXES = {
    'tempered': ('attack', '物攻', (1, 4)),
    'arcane': ('magic', '魔攻', (1, 4)),
    'deep_reserve': ('max_mp', 'MP 上限', (3, 8)),
    'bolt_focus': ('magic_bolt_bonus_pct', '魔法彈傷害', (5, 12)),
}

# Each entry supplies one guaranteed stat affix and one optional passive.
GEAR_AFFIXES = {
    'apprentice_robe': {
        'plated': ('physical_defense', '物防', (2, 5)),
        'warded': ('magic_defense', '魔防', (2, 5)),
        'vital': ('max_hp', 'HP 上限', (5, 12)),
    },
    'academy_boots': {
        'lightstep': ('movement_bonus_pct', '移速', (2, 5)),
        'sturdy': ('physical_defense', '物防', (1, 3)),
    },
    'mana_ring': {
        'clarity': ('max_mp', 'MP 上限', (4, 9)),
        'focus': ('magic', '魔攻', (1, 3)),
    },
}
GEAR_PASSIVES = {
    'apprentice_robe': ('last_guard', '護命（被動） 半血以下雙防 +10%'),
    'academy_boots': ('trail_stride', '輕履（被動） 脫戰移速 +8%'),
    'mana_ring': ('mana_cycle', '回魔（被動） 每 5 秒額外恢復 2 MP'),
}

WEAPON_PASSIVES = {
    'adversity_edge': ('magic_blade', '逆境淬刃（近戰被動） 戰鬥雙防+25%，每秒耗10%最大HP，至20%'),
    'star_seed': ('apprentice_staff', '星種（遠程被動） 技能標記5秒，下次命中引爆。負面狀態增傷'),
    'alternating_resonance': ('arc_dual_weapon', '交替共振（均衡被動） 5秒內箭與斬交替命中追加魔傷'),
}


def roll_weapon(class_id, loot_bonus, rng, *, elite=False):
    chance = min(.8, (.30 if elite else .20) + max(0., loot_bonus))
    if rng.random() >= chance:
        return None
    return _roll_eligible_weapon(class_id, rng)


def roll_equipment(class_id, loot_bonus, rng, *, elite=False, enemy_level=1):
    chance = min(.8, (.30 if elite else .20) + max(0., loot_bonus))
    if rng.random() >= chance:
        return None
    base = rng.choice(('weapon', *GEAR_AFFIXES))
    level = max(1, min(30, enemy_level))
    if base == 'weapon':
        roll = _roll_eligible_weapon(class_id, rng)
        if roll is None:
            return None
    else:
        pool = GEAR_AFFIXES[base]
        affix = rng.choice(tuple(pool))
        low, high = pool[affix][2]
        rolls = {affix: rng.randint(low, high)}
        if rng.random() < .12:
            rolls[GEAR_PASSIVES[base][0]] = 1
        roll = {'base_id': base, 'affixes': rolls}
    return {**roll, 'required_level': level}


def _roll_eligible_weapon(class_id, rng):
    choices = [key for key, (_, classes) in WEAPONS.items() if class_id in classes]
    if not choices:
        return None
    base_id = rng.choice(choices)
    affix = rng.choice(('tempered', 'deep_reserve') if base_id == 'magic_blade'
                       else ('arcane', 'deep_reserve'))
    low, high = AFFIXES[affix][2]
    rolls = {affix: rng.randint(low, high)}
    if class_id == 'melee_mage' and base_id == 'magic_blade' and rng.random() < .12:
        rolls['adversity_edge'] = 1
    if class_id == 'ranged_mage' and base_id == 'apprentice_staff' and rng.random() < .12:
        rolls['star_seed'] = 1
    if base_id == 'arc_dual_weapon' and rng.random() < .12:
        rolls['alternating_resonance'] = 1
    if rng.random() < .25:
        rolls['bolt_focus'] = rng.randint(*AFFIXES['bolt_focus'][2])
    return {'base_id':base_id, 'affixes':rolls}


def new_weapon_id():
    return 'loot_' + uuid4().hex


def item_info(database, inventory, item_id):
    rolled = inventory.get('weapon_rolls', {}).get(item_id)
    if rolled is None:
        return database.get(item_id, {})
    base = rolled.get('base_id')
    if base not in database or (base not in WEAPONS and base not in GEAR_AFFIXES):
        return {}
    info = dict(database[base])
    if base in WEAPONS:
        info['name'], info['allowed_classes'] = WEAPONS[base]
    level = rolled.get('required_level', 1)
    if type(level) is int:
        info['required_level'] = max(info.get('required_level', 1), min(30, level))
    level_bonus = (info.get('required_level', 1) - 1) // 5
    affix_pool = AFFIXES if base in WEAPONS else GEAR_AFFIXES[base]
    gear_passive = GEAR_PASSIVES.get(base)
    bonuses = dict(info.get('bonuses', {}))
    labels = []
    for affix, value in rolled.get('affixes', {}).items():
        passive = WEAPON_PASSIVES.get(affix)
        if passive and base == passive[0] and value == 1:
            bonuses[affix] = 1
            labels.append(passive[1])
            continue
        if gear_passive and affix == gear_passive[0] and value == 1:
            bonuses[affix] = 1
            labels.append(gear_passive[1])
            continue
        if affix not in affix_pool:
            continue
        stat, label, _ = affix_pool[affix]
        value += level_bonus
        bonuses[stat] = bonuses.get(stat, 0) + value
        suffix = '%' if stat.endswith('_pct') else ''
        labels.append(f'{label} +{value}{suffix}')
    info['bonuses'] = bonuses
    info['description'] = '魔物掉落。' + '、'.join(labels)
    return info
