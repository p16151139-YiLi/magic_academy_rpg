# Asset Credits

Record every external or AI-generated asset used in this project.

| Asset Name | File Path | Source | License | Notes |
|---|---|---|---|---|
| | | | | |

## Requirements
1. Record the original source of downloaded assets.
2. Verify the license before using external assets.
3. Record attribution requirements.
4. Record AI-generated assets and their intended use.
5. Do not redistribute assets without checking their license.


## V9.8.62 Player sprites
Melee and ranged class turnaround poses: generated original artwork for this project, based on existing class portrait design; original artwork was separated from white background and adapted into animated PNG sheets using Pillow/OpenCV. No map screenshots or other game characters were cropped to create these two classes. The original two-class source and contact preview are provided separately; not packaged into the runtime game.

### V9.8.65 遠程法師星術技能
- `assets/effects/skills/ranged_mage/meteor_rain.png`：由本回合生成的紫銀色隕星／星陣動畫影格整理為 RGBA Sprite Sheet；保留生成美術的完整魔法符文與碎晶。
- `assets/effects/skills/ranged_mage/mana_shield.png`：沿用前版既有紫色星術護盾圖樣，疊加本回合新生成的星陣紋理；屬於過渡合成美術。
- `mana_shield_sustain.png`、`focus_glint.png`、`arcane_glint.png`：從上述特效影格製作的獨立透明貼圖，不含玩家角色。
- 所有職業角色仍使用遊戲原有 `assets/characters/sprites/ranged_mage` 角色精靈圖，沒有把特效生成角色覆蓋進去。

## V9.8.66
- `assets/effects/skills/ranged_mage/mana_shield.png` 與 `mana_shield_sustain.png`：本次以 AI 圖像生成的紫銀球形星術護罩藝術影格，再整理為遊戲用透明 RGBA 動畫；專案內修改及使用。
- 流星雨保留 V9.8.65 原有細緻精靈圖，不另行替代成簡單線條。

- V9.8.67 balanced bow and light-blade magic visual sprites: AI-generated original sprites, composed into transparent independent frames and edited with Pillow; existing V2 spell overlays reused as interim art.

## V9.8.70 均衡型法師魔力斬
- `slash_swing_12_fx.png`：本對話已生成的原創像素弧形魔法劍氣素材，切割與插值為 12 格透明特效，未裁切地圖／NPC。
- `arrow_projectile_8.png`：沿用本專案原有 4 格魔力箭圖像並以中間影格過渡擴充為 8 格；不是新的遠程飛劍技能。

- V9.8.72 `combat_action_melee.png`：本對話 AI 生成之棕髮角色雙手持藍色光束刃逐格動畫，經尺寸、透明背景、角色站位與四方向遊戲資料整理；左右方向新動作，上下方向以既有遊戲角色素材補足過渡。
- V9.8.72 `combat_action_ranged.png`：本對話前面已生成並確認的棕髮均衡法師拉弓影格整理，移除示範用魔導書區域；遠程投射物仍是獨立特效資產。
- V9.8.72 `combat_walk_melee.png` 與 `combat_walk_ranged.png`：原遊戲本職業步伐素材、無書持武角色分層合成，未使用地圖、家具、NPC 的裁切素材。

## Four-direction AI skill effects
- `assets/effects/skills/directional/ai/`: original OpenAI ImageGen effects for this game. The runtime PNGs are the generated frames trimmed for alpha, aligned to their gameplay anchors, and packed as four chronological columns with rows ordered down, left, right, up. The manifest records the source fingerprints and the packed atlases. The two Mirror Step variants sequence frames from the same generated portal sheet.

## 均衡型法師魔力劍
- `docs/skill_art/balanced_slash_imagegen_source.png`：OpenAI ImageGen 原始透明圖集，四方向各四張獨立生成的蓄力、揮出、命中與消散影格。
- `assets/characters/sprites/balanced_mage/combat_action_melee.png`：把生成圖各格裁切、對齊並按原遊戲 12 格時間軸合成。角色與手持武器像素來自原遊戲的無書版近戰圖集，新增特效直接使用 AI 格；角色命中索引 7 配對 AI 命中畫面。

## 學院室內場景與坐姿
- `assets/maps/academy_interiors/`：OpenAI ImageGen 重新生成的教室、圖書館、星露雜貨店、赤鐵武器鋪背景。以各原場景為構圖參考。大廳四扇門、三種椅子與兩間店的服務櫃台均由 ImageGen 逐件生成，每個 PNG 均保留完整生成畫布，並清除背景的低透明度雜點。遊戲依圖像的可見範圍對準門框、座位和櫃台的位置。
- `assets/characters/npcs/academy_interiors/`：OpenAI ImageGen 依原角色造型生成八名背向坐姿學生、兩名前向閱讀 NPC 的完整透明人像。遊戲依座標將完整的角色、椅背與桌子分層繪製。

- 星露雜貨店店員艾琳的全身站姿由 OpenAI ImageGen 單獨生成，畫面中的下半身由獨立櫃台自然遮擋。
