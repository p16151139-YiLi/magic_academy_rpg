"""Explicit, save-backed quest completion adapter for the future narrative system.

No automatic character unlocks. The story calls these ONLY after actual tasks.
"""
from systems.character_progression import CharacterProgression

BEGINNER_QUEST='beginner_training'
BREAKTHROUGH_QUESTS={
    'breakthrough_melee_mage':'melee_mage',
    'breakthrough_ranged_mage':'ranged_mage',
    'breakthrough_balanced_mage':'balanced_mage',
}

class SkillQuestEvents:
    def __init__(self,progress=None):
        self.progress=progress or CharacterProgression()
    def on_quest_completed(self,quest_id):
        if quest_id==BEGINNER_QUEST:
            return self.progress.complete_beginner_quest()
        if quest_id in BREAKTHROUGH_QUESTS:
            return self.progress.complete_breakthrough_quest(BREAKTHROUGH_QUESTS[quest_id])
        return False
    def attempt_hidden_quest(self,quest_id,conditions_met,base_chance,rng=None):
        return self.progress.hidden_quest_attempt(quest_id,base_chance,conditions_met,rng)
    def award_hidden_book(self,quest_id,book_id):
        return self.progress.award_hidden_skill_book(quest_id,book_id)
    def read_hidden_book(self,book_id):
        return self.progress.use_hidden_skill_book(book_id)
