"""Player-facing next steps for the opening investigation."""


def investigation_step(quests):
    if quests.get('ancient_record_complete'):
        return '已完成', '可到魔法教室找奧斯卡老師進行職業突破'
    if quests.get('ancient_record_clue'):
        return '待回報', '帶抄本回中央大廳，交給艾德溫院長'
    if quests.get('ancient_record'):
        return '進行中', '到圖書館右側舊書區找陌生的研究者'
    return '未接取', '到中央大廳找艾德溫院長接取調查'
