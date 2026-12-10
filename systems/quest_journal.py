"""Derive journal entries from progress recorded in the current save slot."""
from systems.academy_objective import investigation_step
from systems.academy_side_quests import READING_NOTES


RUINS_WARDS = {'west': '西側', 'east': '東側', 'north': '北門'}


def ruins_ward_status(world):
    remaining = [label for ward, label in RUINS_WARDS.items()
                 if not world.get(f'ruins_ward_{ward}')]
    return len(RUINS_WARDS) - len(remaining), remaining


def journal_entries(player, world):
    entries = []
    status, objective = investigation_step(world)
    if status != '未接取':
        entries.append(('古代魔法調查', status, objective if status != '已完成' else ''))

    notes = player.get('side_quests', {}).get(READING_NOTES)
    if notes == 'accepted':
        entries.append(('米菈的練習筆記', '進行中', '到圖書館找賽琳娜查詢借閱簿'))
    elif notes == 'recovered':
        entries.append(('米菈的練習筆記', '待回報', '把筆記交還給中央大廳的米菈'))
    elif notes == 'complete':
        entries.append(('米菈的練習筆記', '已完成', ''))

    class_id = player.get('class_id')
    flags = player.get('skill_quest_flags', {})
    if flags.get('breakthrough', {}).get(class_id):
        entries.append(('職業突破', '已完成', ''))
    elif world.get(f'breakthrough_started_{class_id}'):
        entries.append(('職業突破', '進行中', '到魔法教室找奧斯卡老師完成考核'))

    if world.get('ruins_chapter_complete'):
        entries.append(('遺跡調查', '已完成', ''))
    elif world.get('gatekeeper_defeated'):
        entries.append(('遺跡調查', '待回報', '回中央大廳向艾德溫院長回報'))
    elif world.get('ancient_ruins_cleared'):
        entries.append(('遺跡調查', '進行中', '從外庭北側石門進入密室，擊敗守門人'))
    elif world.get('ancient_record_complete'):
        count, remaining = ruins_ward_status(world)
        if count:
            objective = f'封印 {count}/{len(RUINS_WARDS)}，剩下' + '、'.join(remaining) + '的守衛'
        else:
            objective = '穿越符石草甸，擊敗外庭西側、東側與北門的封印守衛'
        entries.append(('遺跡調查', '進行中', objective))

    if world.get('star_chart_returned'):
        entries.append(('星圖調查', '已完成', ''))
    elif world.get('star_chart'):
        entries.append(('星圖調查', '待回報', '將古代星圖帶回中央大廳交給院長'))

    return sorted(entries, key=lambda entry: entry[1] == '已完成')


def npc_quest_markers(player, world):
    """Visible objectives and offers keyed by the NPC who can advance them."""
    markers = {}
    if world.get('gatekeeper_defeated') and not world.get('ruins_chapter_complete'):
        markers['edwin'] = 'turn_in'
    elif not world.get('ancient_record_complete'):
        if world.get('ancient_record_clue'):
            markers['edwin'] = 'turn_in'
        elif world.get('ancient_record'):
            markers['isaac'] = 'objective'
        else:
            markers['edwin'] = 'available'
    if world.get('star_chart') and not world.get('star_chart_returned'):
        markers['edwin'] = 'turn_in'

    notes = player.get('side_quests', {}).get(READING_NOTES)
    if notes == 'accepted':
        markers['selena'] = 'objective'
    elif notes == 'recovered':
        markers['mira'] = 'turn_in'
    elif notes is None:
        markers['mira'] = 'available'

    flags = player.get('skill_quest_flags', {})
    class_id = player.get('class_id')
    if flags.get('beginner_complete') and not flags.get('breakthrough', {}).get(class_id):
        started = world.get(f'breakthrough_started_{class_id}')
        markers['oscar'] = 'objective' if started else 'available'

    return markers
