# Simple weapon addition

The priority is a fast, consistent inventory workflow, not a 3D workshop or a reproduction of game UI.

1. Open a character backup in the save manager.
2. Select **Add weapon**. The catalog defaults to the character's game.
3. Search a named weapon or hybrid, inspect its compact loot card, and choose a desired level.
4. Add it to the backpack in sample mode; for real saves, save a non-executable local addition plan until verified native insertion is possible.

## Cards and evidence

All four games use the same original card design with game name, rarity accent, generic illustration, level, type, observed damage, accuracy, fire rate, reload and magazine fields. Game-specific fields such as OP or Mayhem level may appear when available. Unknown values stay blank (—); raw quality is not automatically rarity. Synthetic stats are explicitly labeled. Cards for catalog references do not claim calculated stats. No 3D models, copied game UI, original game artwork or extracted parts are bundled.

## Next implementation gate

- Resolve the selected reference to complete, edition-specific native item definitions and all required parts using verified evidence.
- Validate level and compatibility; show a concise before/after inventory diff.
- Serialize only a separate local working copy, preserve unknown fields, reparse and compare unrelated save content.
- Verify that the item survives a real game restart before marking insertion supported.
- Keep restoration/cloud writes independently gated.

The existing [headless engine](../engines/willowtree-headless/README.md) emits a versioned JSON inventory view. The optional BL2/BL3 adapters are experimental; TPS is sample-only. A plan with symbolic names is not a usable item or a modified save. See [recipe evidence](weapon-recipes.md) and [native engine setup](native-engines.md).
