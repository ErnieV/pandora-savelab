"""Small original display cards. No game art, stat calculations or serialization."""
from importlib.resources import files
import json

STATS = ('damage', 'accuracy', 'fireRate', 'reloadTime', 'magazineSize')
RARITIES = ('common', 'uncommon', 'rare', 'epic', 'legendary', 'pearlescent', 'seraph', 'effervescent')


def catalog():
    return json.loads(files('pandora_savelab').joinpath('web', 'recipes.json').read_text())


def card_model(attributes, group, *, preview=False, weapon_type=None):
    """Unknown values stay None. Raw quality/grade is not rarity or level."""
    rarity = attributes.get('rarity')
    rarity = rarity.lower() if isinstance(rarity, str) else None
    return {'rarity': rarity if rarity in RARITIES else None,
            'weaponType': weapon_type,
            'illustration': 'weapon' if group == 'weapons' or weapon_type else
                            'equipment' if group == 'items' else 'unknown',
            'stats': {key: attributes.get(key) if type(attributes.get(key)) in (int, float) else None
                      for key in STATS},
            'evidence': 'synthetic' if preview else 'native-fields-only'}


def recipe_card(recipe):
    card = card_model({'rarity': recipe.get('rarity')}, 'weapons', weapon_type=recipe.get('weaponType'))
    card['evidence'] = 'reference-only'
    return card
