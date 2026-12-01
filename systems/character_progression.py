
import json, os, copy, math
from pathlib import Path
from systems.weapon_loot import item_info
from systems.save_store import read_json as persistent_read, write_json as persistent_write
from systems.skill_tree import (normalize as normalize_skills, stat_bonuses as learned_skill_bonuses,
    upgrade_status, level_cost, level_of, passive_value, all_skills, COMMON, definitions,
    sync_level_skill_points)
ROOT=Path(__file__).resolve().parents[1]
PLAYER=ROOT/'data/player/player_data.json'
INV=ROOT/'data/player/inventory.json'
DB=ROOT/'data/items/item_database.json'
STATS=('str','vit','int','spi','agi','luk')
INITIAL={
 'balanced_mage':(10,10,13,13,10,10),
 'melee_mage':(15,14,9,10,10,8),
 'ranged_mage':(7,8,16,15,12,8)}
CLASS_NAMES={'balanced_mage':'均衡型法師','melee_mage':'近戰型法師','ranged_mage':'遠程型法師'}
AFFINITIES=('fire','water','wind','lightning','light','dark')
def read(path, default=None):
    return persistent_read(path, default)
def write(path, data):
    persistent_write(path, data)
def defaults(class_id):
    return dict(zip(STATS,INITIAL.get(class_id,INITIAL['balanced_mage'])))
def ensure(data):
    data=copy.deepcopy(data)
    cid=data.get('class_id') or 'balanced_mage'
    data.setdefault('class_id',cid)
    data.setdefault('class_name',CLASS_NAMES.get(cid,'均衡型法師'))
    level=min(30,max(1,int(data.get('level',1))))
    data['level']=level
    data.setdefault('exp',0)
    data['exp_to_next_level']=100*level if level<30 else 0
    data.setdefault('gold',0)
    if not isinstance(data.get('side_quests'), dict):
        data['side_quests'] = {}
    # 不覆蓋舊角色資料；新版能力值只在第一次建立時初始化
    if not isinstance(data.get('base_stats'),dict):
        data['base_stats']=defaults(cid)
    for key,value in defaults(cid).items(): data['base_stats'].setdefault(key,value)
    data.setdefault('unspent_points',5*(level-1))
    data.setdefault('allocated_points',0)
    if not isinstance(data.get('hidden_talents'),dict):
        data['hidden_talents']={}
    h=data['hidden_talents']
    h.setdefault('element_affinity',{k:0 for k in AFFINITIES})
    h.setdefault('magic_control',0)
    h.setdefault('magic_affinity',0)
    h.setdefault('perception',0)
    h.setdefault('willpower',0)
    h.setdefault('special_talents',[])
    normalize_skills(data)
    return data

def equipment_bonus():
    inv=read(INV,{})
    db=read(DB,{})
    if isinstance(db,dict) and isinstance(db.get('items'),list):
        db={x['id']:x for x in db['items'] if 'id' in x}
    out={}
    for item_id in inv.get('equipment',{}).values():
        item=item_info(db,inv,item_id) if item_id else {}
        for field in ('bonuses','advanced_bonuses'):
            for k,v in item.get(field,{}).items():
                if isinstance(v,(int,float)): out[k]=out.get(k,0)+v
    return out

def calculate(data, *, include_equipment=True):
    data=ensure(data)
    a=data['base_stats']; lv=data['level']; b=equipment_bonus() if include_equipment else {}
    for k,v in learned_skill_bonuses(data).items(): b[k]=b.get(k,0)+v
    # 舊版裝備欄位 attack / defense / magic 保持有效
    result={
      'physical_attack':2*a['str']+b.get('physical_attack',0)+b.get('attack',0),
      'magic_attack':2*a['int']+0.5*a['spi']+b.get('magic_attack',0)+b.get('magic',0),
      'physical_defense':1.5*a['vit']+0.3*a['str']+b.get('physical_defense',0)+b.get('defense',0),
      'magic_defense':1.3*a['int']+0.7*a['spi']+b.get('magic_defense',0),
      'crit_rate':min(30,max(0,5+0.3*a['luk']+b.get('crit_rate',0))),
      'crit_damage':min(300,max(100,150+b.get('crit_damage',0))),
      'max_hp':max(1,int(50+5*a['vit']+10*(lv-1)+b.get('max_hp',0))),
      'max_mp':max(0,int(20+4*a['spi']+2*(lv-1)+b.get('max_mp',0))),
    }
    h=data['hidden_talents']
    result['magic_control']=h.get('magic_control',0)+0.3*a['spi']+0.1*a['int']+b.get('magic_control',0)
    result['magic_affinity']=h.get('magic_affinity',0)+b.get('magic_affinity',0)
    result['perception']=h.get('perception',0)+0.2*a['luk']+b.get('perception',0)
    result['willpower']=h.get('willpower',0)+0.2*a['vit']+0.2*a['spi']+b.get('willpower',0)
    result['movement_bonus']=min(.30,max(0,.015*(a['agi']-10)+b.get('movement_bonus_pct',0)/100))
    result['loot_bonus']=min(.60,max(0,.02*a['luk']+b.get('loot_bonus',0)))
    result['magic_bolt_bonus_pct']=b.get('magic_bolt_bonus_pct',0)
    result['hidden_quest_bonus']=min(1.0,max(0,.02*a['luk']))
    result['mana_regen_per_5s']=passive_value(data,'mana_recovery','regen')+passive_value(data,'ranged_focus','regen') + 2*b.get('mana_cycle',0)
    for key in ('star_seed', 'alternating_resonance', 'adversity_edge', 'last_guard', 'trail_stride', 'lantern_stride'):
        result[key] = b.get(key, 0)
    result['magic_attack']+=result['max_mp']*passive_value(data,'ranged_arcane_power','max_mp_to_magic')
    result['element_affinity']={k:h.get('element_affinity',{}).get(k,0)+b.get(k+'_affinity',0) for k in AFFINITIES}
    return result

def synchronize(data, old_max=None):
    stats=calculate(data)
    if old_max is None:
        old_max=(int(data.get('max_hp',stats['max_hp'])),int(data.get('max_mp',stats['max_mp'])))
    for resource,old in (('hp',old_max[0]),('mp',old_max[1])):
        maximum=stats['max_'+resource]
        current=int(data.get(resource,maximum))
        # 保留已消耗的生命與魔力，避免換裝時直接回滿
        missing=max(0,old-current)
        data['max_'+resource]=maximum
        data[resource]=max(0,maximum-missing)
    return data

class CharacterProgression:
    def __init__(self):
        saved = read(PLAYER)
        if saved is None:
            raise FileNotFoundError(str(PLAYER))
        self.data=ensure(saved)
        self.data=synchronize(self.data)
        self.save()
    def save(self): write(PLAYER,self.data)
    def reload(self):
        self.data=ensure(read(PLAYER,{}))
        return self.data
    def snapshot(self):
        self.reload()
        return {'player':copy.deepcopy(self.data),'stats':calculate(self.data),
                'lantern_wolf_curse': bool(read(INV, {}).get('lantern_wolf_curse'))}
    def allocate(self,key,amount=1):
        self.reload()
        if key not in STATS or not isinstance(amount,int) or amount<=0: return False
        if self.data['unspent_points']<amount: return False
        old=(self.data['max_hp'],self.data['max_mp'])
        self.data['base_stats'][key]+=amount
        self.data['unspent_points']-=amount
        self.data['allocated_points']+=amount
        synchronize(self.data,old)
        self.save()
        return True
    def gain_exp(self,amount, *, gold=0):
        if not isinstance(amount,int) or amount<0: raise ValueError('經驗值必須為非負整數')
        self.reload(); old=(self.data['max_hp'],self.data['max_mp'])
        if not isinstance(gold,int) or gold<0: raise ValueError('金幣必須為非負整數')
        self.data['gold']+=gold
        self.data['exp']+=amount
        levels=0
        while self.data['level']<30 and self.data['exp']>=self.data['exp_to_next_level']:
            self.data['exp']-=self.data['exp_to_next_level']
            self.data['level']+=1
            self.data['unspent_points']+=5
            self.data['skill_points']+=definitions()['points_per_level']
            self.data['exp_to_next_level']=100*self.data['level'] if self.data['level']<30 else 0
            levels+=1
        sync_level_skill_points(self.data)
        if self.data['level']>=30:self.data['exp']=0
        synchronize(self.data,old)
        if levels:
            self.data['hp']=self.data['max_hp']
            self.data['mp']=self.data['max_mp']
        self.save()
        return levels
    def upgrade_skill(self, skill_id):
        """Spend SP once, with shared arrow/slash level and strict quest locks."""
        self.reload()
        normalize_skills(self.data)
        status=upgrade_status(self.data,skill_id)
        if status!='available':return status
        old=(self.data.get('max_hp',0),self.data.get('max_mp',0))
        amount=level_cost(self.data,skill_id)
        level=level_of(self.data,skill_id)+1
        self.data['skill_points']-=amount
        group=all_skills()[skill_id]['upgrade_group']
        targets=('balanced_arrow','balanced_slash') if group=='balanced_strikes' else (skill_id,)
        for sid in targets:self.data['skill_levels'][sid]=level
        normalize_skills(self.data)
        synchronize(self.data,old)
        self.save()
        return 'upgraded'

    def learn_skill(self, skill_id):
        # Legacy caller and skill-tree UI share the new quest-locked upgrade path.
        return self.upgrade_skill(skill_id)

    def complete_beginner_quest(self):
        """Called *only* on actual beginner quest completion, not on game start."""
        self.reload()
        if self.data['skill_quest_flags']['beginner_complete']:
            return False
        old=(self.data['max_hp'],self.data['max_mp'])
        self.data['skill_quest_flags']['beginner_complete']=True
        for sid in COMMON:
            self.data['skill_levels'][sid]=max(1,level_of(self.data,sid))
        normalize_skills(self.data)
        synchronize(self.data,old)
        self.save()
        return True

    def beginner_skills_maxed(self):
        self.reload()
        return all(level_of(self.data,sid)==3 for sid in COMMON)

    def complete_breakthrough_quest(self, class_id=None):
        """One quest, all class skills at Lv1. Quest system must call on completion."""
        self.reload()
        cid=self.data['class_id']
        if class_id is not None and class_id!=cid:return False
        if not self.data['skill_quest_flags']['beginner_complete']:
            return False
        if self.data['skill_quest_flags']['breakthrough'].get(cid):return False
        self.data['skill_quest_flags']['breakthrough'][cid]=True
        for sid,skill in all_skills().items():
            if skill['scope'] == cid and not skill.get('skill_book'):
                self.data['skill_levels'][sid] = 1
        normalize_skills(self.data)
        self.save()
        return True

    def hidden_quest_attempt(self, quest_id, base_probability, conditions_met, rng=None):
        """Persistent one-shot roll; failed odds permanently consume opportunity."""
        import random
        self.reload()
        if quest_id in self.data['hidden_quest_attempts']:
            return 'already_attempted'
        if not conditions_met:return 'conditions_not_met'
        if not 0<=base_probability<=1:raise ValueError('機率介於 0 與 1')
        chance=min(1.0,2*base_probability,base_probability*(1+calculate(self.data)['hidden_quest_bonus']))
        value=(rng.random() if rng is not None else random.random())
        success=value<chance
        self.data['hidden_quest_attempts'][quest_id]={'success':success,'chance':chance}
        self.save()
        return 'triggered' if success else 'missed_forever'

    def award_hidden_skill_book(self, quest_id, book_id):
        self.reload()
        attempt=self.data['hidden_quest_attempts'].get(quest_id,{})
        if not attempt.get('success',False) or book_id in self.data['hidden_skill_books'] or book_id in self.data['hidden_skills']:
            return False
        self.data['hidden_skill_books'].append(book_id)
        self.save()
        return True

    def use_hidden_skill_book(self,book_id):
        self.reload()
        if book_id not in self.data['hidden_skill_books']:return False
        self.data['hidden_skill_books'].remove(book_id)
        if book_id not in self.data['hidden_skills']:
            self.data['hidden_skills'].append(book_id)
        self.save()
        return True

    def set_hidden_talent(self,key,value):
        # 供未來任務、技能與劇情事件呼叫；不提供玩家直接配點
        if key not in ('magic_control','magic_affinity','perception','willpower'):
            raise ValueError('未知隱藏天賦')
        self.reload()
        self.data['hidden_talents'][key]=value
        self.save()
