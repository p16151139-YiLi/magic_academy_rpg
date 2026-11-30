# V9.8.53 Direct Program Integration

- User request: stop using mockups; directly generate the new item-shop background and insert it into the program for inspection.
- Inserted asset: `assets/maps/backgrounds/item_shop_v9853_generated_counter_forward_no_npc.png`
- Source generated image: `/mnt/data/ghostwriter_images/generated/a_highly_detailed_clean_2d_pixel_art_background_s_1.png`
- NPC policy unchanged: merchant `erin` stays an independent NPC, not baked into the background.
- Modified files:
  - `data/maps/item_shop.json`
  - `data/release_manifest.json`
  - `tests/test_v9851_shop_counter_integration.py`
  - `tests/test_shopkeeper_v9838_contract.py`
  - `assets/maps/backgrounds/item_shop_v9853_generated_counter_forward_no_npc.png`
