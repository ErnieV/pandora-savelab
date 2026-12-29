# Red text and special effects

Source-level review, 2026-12-29. A weapon card's flavor text, functional ability description, numeric modifiers and native identity are separate concepts. A hybrid can combine effects from more than one component; the displayed lines, mechanics and persistence in the target edition still need in-game evidence.

## What upstream editors actually do

| Project | Evidence | Approach |
|---|---|---|
| WillowTree BL1 Enhanced | [titles.ini](https://github.com/Nicolas-Constanty/WillowTreeBLDEnhanced/blob/HEAD/WillowTree%23/Data/titles.ini) (blob 97b1cca3523d8a51bd3c2460aec1e3b55ef4d476), [partnames.ini](https://github.com/Nicolas-Constanty/WillowTreeBLDEnhanced/blob/HEAD/WillowTree%23/Data/partnames.ini) | Part-keyed names; titles contains 689 PartName, 79 NoConstraintText and 25 Description assignments. These are counts of assignments, not counts of unique weapon card lines. |
| BL1 Gear Calculator | [build_card_text.py](https://github.com/L0VE-HATE/gear-calculator-source/blob/HEAD/tools/upk/build_card_text.py), [gearData.json](https://github.com/L0VE-HATE/gear-calculator-source/blob/HEAD/app/web/gearData.json), [index.html](https://github.com/L0VE-HATE/gear-calculator-source/blob/HEAD/app/web/index.html) | Reads game-derived NoConstraintText (flavor) and Description (ability), stores them per component, then combines distinct lines across selected slots with title first. Its audit scripts also investigate duplicated title/prefix stat stacking and cross-type titles; neither proves console persistence. The MIT grant excludes game content. |
| Gibbed BL2 | [BaseWeaponViewModel.cs](https://github.com/gibbed/Gibbed.Borderlands2/blob/HEAD/projects/Gibbed.Borderlands2.SaveEdit/Items/BaseWeaponViewModel.cs), [WeaponNamePartDefinition.cs](https://github.com/gibbed/Gibbed.Borderlands2/blob/HEAD/projects/Gibbed.Borderlands2.GameInfo/Raw/WeaponNamePartDefinition.cs) | Resolves the title and prefix IDs into a display name; no complete red-text card provider established in reviewed code. TPS uses similar concepts, but no card-text provider has been established. |
| Apocalyptech BL2/TPS | [bltps_data.py](https://github.com/apocalyptech/borderlands2/blob/HEAD/borderlands/bltps_data.py) (blob 2393570c72b3408fb5547e80ba3e3361cb051aa4) | TPS-specific data includes challenge descriptions; those are not weapon flavor text. No weapon-card text mapping established in the inspected module. |
| BL3 CLI | [resource README](https://github.com/apocalyptech/bl3-cli-saveedit/blob/HEAD/bl3save/resources/README.md) | Generated balance-to-name mapping and inventory serial metadata; not proof of a red-text catalog. |
| ZakisM BL3 editor | [parts information CSV](https://github.com/ZakisM/bl3_save_edit/blob/HEAD/bl3_save_edit_core/resources/INVENTORY_PARTS_INFO_ALL.csv), [Lootlemon CSV](https://github.com/ZakisM/bl3_save_edit/blob/HEAD/bl3_save_edit_core/resources/LOOTLEMON_BL3_ITEMS.csv), [resource loader](https://github.com/ZakisM/bl3_save_edit/blob/HEAD/bl3_save_edit_core/src/resources/mod.rs) | Separate part positives, negatives and effects; named item codes and links to Lootlemon. The inspected Lootlemon CSV header has name, code, link, not red text. |
| FromDarkHell BL3 | [InventoryNameDatabase.cs](https://github.com/FromDarkHell/BL3SaveEditor/blob/HEAD/BL3Tools/GameData/Items/InventoryNameDatabase.cs) | Resolves title/prefix from part-name dictionaries. No complete card-text provider established in this file. |

No upstream code or extracted game text database is bundled as part of this feature. A code license is not necessarily a grant for game text. See [recipe sources](weapon-recipes.md) for individual original reference pages.

## Implemented

- Every recipe card shows our own short explanatory summary or research warning and links to sources.
- The five documented BL1 hybrids have separate source-linked constituent-effect descriptions. They are descriptions of documented mechanics, not claims about exact text displayed by a hybrid.
- Six BL2/TPS/BL3 references now have specific ability summaries. The exact original lines are available through the existing source links.
- Optional private local text overlay: exact text supplied by the user from material they have permission to use, not automatically fetched or bundled. Native item matching requires an exact observed part reference and same game. No name matching or guessed part IDs.
- The UI labels supplied text as unverified, showing edition, locale and source. Duplicate lines are removed within a card. Text never changes a save or recipe plan.

## Optional private text

Create `weapon-card-texts.json` in the private UI workspace (default `~/.pandora-savelab`), outside the repo. For example, with invented test text and part ID:

```json
{
  "schemaVersion": 1,
  "entries": [
    {
      "game": "bl1",
      "recipeId": "nemesis-invader",
      "edition": "GOTY Enhanced",
      "locale": "en",
      "source": "My own observed card, test example",
      "lines": [
        {"part": "Base", "text": "Synthetic example line A"},
        {"part": "Sight", "text": "Synthetic example line B"}
      ]
    }
  ],
  "partEntries": [
    {
      "game": "bl1",
      "reference": "Synthetic.Part.A",
      "edition": "GOTY Enhanced",
      "locale": "en",
      "source": "My own test data",
      "lines": [{"text": "Synthetic example line C"}]
    }
  ]
}
```

Open the catalog again or re-inspect a save to reload. Either array is optional. Only one bundle per recipe or same-game exact reference is accepted. File size and individual fields are bounded. The UI displays text as text, never HTML. A malformed file produces a warning without replacing ordinary catalog or native inspection. The edition/locale/source fields are supplied by the user; no automatic game-version attestation is implied. Source fields are displayed as labels, not fetched. Native cards only show matches for parts actually returned by the parser, not all possible weapon text. The overlay never proves an item can be inserted or survive reload.

Future: build a licensed or user-authorized local provider that maps actual game definition IDs/locale to card lines and modifiers, resolve full item IDs and validate the resulting hybrid in the target build. Do not copy entire extracted localization data to the public repository.
