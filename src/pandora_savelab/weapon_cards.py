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


def recipe_card(recipe, local_text=None):
    card = card_model({'rarity': recipe.get('rarity')}, 'weapons', weapon_type=recipe.get('weaponType'))
    card['evidence'] = 'reference-only'
    card['effectSummary'] = recipe['effect']
    card['effectDetails'] = recipe.get('effectDetails', [])
    card['effectStatus'] = recipe['status']
    card['redText'] = local_text
    return card


def _text_bundle(entry):
    for field in ('edition', 'locale', 'source'):
        if not isinstance(entry.get(field), str) or not entry[field].strip() or len(entry[field]) > 200:
            raise ValueError('Private text needs edition, locale and source.')
    lines = entry.get('lines')
    if not isinstance(lines, list) or not 1 <= len(lines) <= 24:
        raise ValueError('Provide one to 24 text lines.')
    clean, seen = [], set()
    for line in lines:
        if not isinstance(line, dict) or not isinstance(line.get('text'), str) or not line['text'].strip() or len(line['text']) > 500:
            raise ValueError('Invalid card text line.')
        part = line.get('part', '')
        if not isinstance(part, str) or len(part) > 160:
            raise ValueError('Invalid part label.')
        value = line['text'].strip()
        if value not in seen:
            clean.append({'text': value, 'part': part.strip()})
            seen.add(value)
    return {'lines': clean, 'edition': entry['edition'], 'locale': entry['locale'],
            'source': entry['source'], 'evidence': 'user-supplied-unverified'}


def local_card_texts(workspace, recipes):
    """Load optional private user-supplied text, never download game text.

    Recipes are symbolic; native associations require exact same-game refs.
    All entries are display-only and unverified.
    """
    path = workspace / 'weapon-card-texts.json'
    if path.is_symlink():
        raise ValueError('Private card text must be a regular local file.')
    if not path.exists():
        return {}, {}
    if not path.is_file() or path.stat().st_size > 256 * 1024:
        raise ValueError('Private card text must be a regular file up to 256 KiB.')
    raw = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(raw, dict) or raw.get('schemaVersion') != 1 or not isinstance(raw.get('entries', []), list) or not isinstance(raw.get('partEntries', []), list):
        raise ValueError('Invalid private card text schema.')
    valid = {recipe['id']: recipe['game'] for recipe in recipes}
    result, parts = {}, {}
    for entry in raw.get('entries', []):
        if not isinstance(entry, dict):
            raise ValueError('Invalid private card text entry.')
        key = entry.get('recipeId')
        if not isinstance(key, str) or key not in valid or entry.get('game') != valid[key] or key in result:
            raise ValueError('Unknown, duplicate or wrong-game recipe.')
        result[key] = _text_bundle(entry)
    for entry in raw.get('partEntries', []):
        if not isinstance(entry, dict):
            raise ValueError('Invalid native part text entry.')
        game, ref = entry.get('game'), entry.get('reference')
        if game not in ('bl1', 'bl2', 'tps', 'bl3') or not isinstance(ref, str) or not ref.strip() or ref == 'None' or len(ref) > 512 or (game, ref) in parts:
            raise ValueError('Invalid or duplicate native part reference.')
        parts[game, ref] = _text_bundle(entry)
    return result, parts


def attach_part_texts(view, parts):
    """Match only observed exact refs; do not infer a title or hybrid name."""
    if not parts:
        return
    game = view['game']['id']
    for group in view['containers'].values():
        for item in group:
            seen, bundles = set(), []
            for part in item.get('parts') or []:
                ref = part.get('reference') if isinstance(part, dict) else None
                bundle = parts.get((game, ref)) if isinstance(ref, str) else None
                if not bundle:
                    continue
                lines = []
                for line in bundle['lines']:
                    if line['text'] not in seen:
                        lines.append({'text': line['text'], 'part': line['part'] or ref})
                        seen.add(line['text'])
                if lines:
                    bundles.append({**bundle, 'lines': lines})
            if bundles:
                item['card']['nativeRedTexts'] = bundles
