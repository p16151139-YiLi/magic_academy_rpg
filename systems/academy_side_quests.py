"""Dialogue outcomes for the academy reading notes and a hidden manuscript."""
from systems.skill_quest_events import SkillQuestEvents

READING_NOTES = 'reading_notes'
HIDDEN_MANUSCRIPT = 'star_manuscript'
HIDDEN_BOOK = 'star_resonance'
READING_REWARD = 60


def reading_notes_dialogue(progress, *, librarian=False):
    player = progress.reload()
    quests = player.setdefault('side_quests', {})
    state = quests.get(READING_NOTES)
    if librarian:
        if state == 'accepted':
            quests[READING_NOTES] = 'recovered'
            progress.save()
            return '原來是米菈的筆記。我已從借閱簿旁找回，請替我還給她。'
        if state == 'recovered':
            return '筆記已交給你，米菈在中央大廳等你。'
        return '借閱前請先登記。如果有遺失筆記，請帶來原主人的名字。'

    if state == 'complete':
        return '謝謝你找回筆記，我已經準備好下次練習。'
    if state == 'recovered':
        quests[READING_NOTES] = 'complete'
        player['gold'] += READING_REWARD
        progress.save()
        return f'這就是我的筆記！謝謝你，這是給你的 {READING_REWARD} 金幣。'
    if state is None:
        quests[READING_NOTES] = 'accepted'
        progress.save()
    return '我的練習筆記落在圖書館了。請找賽琳娜，問她借閱簿旁是否有米菈的筆記。'


def manuscript_dialogue(progress, *, investigation_complete, rng=None):
    player = progress.reload()
    if HIDDEN_BOOK in player['hidden_skills']:
        return '你已學會幻步分身。按 T 朝游標瞬移，並在原地留下幻影。'
    events = SkillQuestEvents(progress)
    if HIDDEN_BOOK in player['hidden_skill_books']:
        if events.read_hidden_book(HIDDEN_BOOK):
            return '你讀懂了星印的迴路，學會「幻步分身」。按 T 朝游標瞬移。'

    eligible = (investigation_complete
                and player.get('side_quests', {}).get(READING_NOTES) == 'complete')
    result = events.attempt_hidden_quest(HIDDEN_MANUSCRIPT, eligible, .35, rng=rng)
    if result == 'conditions_not_met':
        return '古代魔法的資料收在舊書區。整理完手邊的調查和筆記後，再回來看這本書。'
    if events.award_hidden_book(HIDDEN_MANUSCRIPT, HIDDEN_BOOK):
        return '書頁上的星印亮了起來。你取得「星印手稿」。再次選擇查閱即可研讀。'
    return '書頁上的光已熄滅，這本古籍沒有留下可辨識的符文。'
