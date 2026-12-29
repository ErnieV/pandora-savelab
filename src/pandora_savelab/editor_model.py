"""Lossy display projection, never a serialization source.

Native documents remain owned by the game adapter. Preview values are synthetic
and do not imply legal game limits, working parsers, or console support.
"""
from copy import deepcopy
from .offline import ValidationError
from .weapon_cards import card_model

SCHEMA_VERSION = 1
GROUPS = ('weapons', 'items', 'bank', 'sharedBank', 'lostLoot', 'inventory')


def field(key, label, mode='display', minimum=None, maximum=None):
    return {'key': key, 'label': label, 'mode': mode, 'min': minimum, 'max': maximum}


GAMES = {
    'bl1': {'label': 'Borderlands 1 / GOTY', 'engine': 'WillowTree Headless',
            'state': 'raw WSG parser; console unverified',
            'characterFields': [field('skillPoints', 'Skill points')],
            'itemFields': [field('level', 'Required level', 'draft', 0, 32767),
                           field('quality', 'Raw quality', 'draft', 0, 32767)],
            'secondaryColumn': 'quality', 'containers': ['weapons', 'items', 'bank']},
    'bl2': {'label': 'Borderlands 2', 'engine': 'Gibbed local bridge',
            'state': 'synthetic preview; external bridge requires compatible libraries',
            'characterFields': [field('eridium', 'Eridium'), field('opLevel', 'OP level')],
            'itemFields': [field('level', 'Required level'), field('opLevel', 'OP requirement'),
                           field('manufacturer', 'Manufacturer'), field('rarity', 'Rarity')],
            'secondaryColumn': 'opLevel', 'containers': ['weapons', 'items', 'bank']},
    'tps': {'label': 'Borderlands: The Pre-Sequel', 'engine': 'Gibbed TPS local bridge',
            'state': 'synthetic preview; separate TPS bridge requires compatible libraries',
            'characterFields': [field('moonstone', 'Moonstones'), field('skillPoints', 'Skill points')],
            'itemFields': [field('level', 'Required level'), field('manufacturer', 'Manufacturer'),
                           field('rarity', 'Rarity')],
            'secondaryColumn': 'rarity', 'containers': ['weapons', 'items', 'bank']},
    'bl3': {'label': 'Borderlands 3', 'engine': 'BL3 CLI local adapter',
            'state': 'synthetic preview; external engine requires setup',
            'characterFields': [field('eridium', 'Eridium'), field('mayhemLevel', 'Mayhem mode')],
            'itemFields': [field('level', 'Required level'), field('mayhemLevel', 'Item Mayhem level'),
                           field('anointment', 'Anointment'), field('manufacturer', 'Manufacturer'),
                           field('rarity', 'Rarity')],
            'secondaryColumn': 'mayhemLevel', 'containers': ['weapons', 'items', 'sharedBank', 'lostLoot']},
}
CONTAINER_LABELS = {'weapons': 'Weapons', 'items': 'Items', 'bank': 'Bank',
                    'sharedBank': 'Shared bank', 'lostLoot': 'Lost loot', 'inventory': 'Inventory'}


def game_metadata(game, preview=False):
    if not isinstance(game, str) or game not in GAMES:
        raise ValidationError('Unknown editor game.')
    meta = deepcopy(GAMES[game])
    meta['id'] = game
    meta['capabilities'] = {'inspect': game == 'bl1' and not preview,
                            'roundtrip': game == 'bl1' and not preview,
                            'draft': game == 'bl1' and not preview,
                            'writeLocal': False, 'writeCloud': False, 'consoleVerified': False}
    if preview:
        for f in meta['itemFields']:
            f['mode'] = 'display'
    return meta


def normalize_bl1(native):
    """Project the established WillowTree v1 JSON, retaining native indices."""
    if native.get('schemaVersion') != 1 or native.get('parser') != 'WillowTreeBLDEnhanced-headless-research':
        raise ValidationError('Unsupported WillowTree response schema.')
    result = {'schemaVersion': SCHEMA_VERSION, 'game': game_metadata('bl1'),
              'documentKind': 'character', 'preview': False,
              'character': dict(native.get('character', {})), 'containers': {},
              'sourceSha256': native.get('sourceSha256')}
    for group in GAMES['bl1']['containers']:
        records = []
        for index, record in enumerate(native.get(group, [])):
            parts = record.get('parts', [])
            records.append({'ref': {'document': 'character', 'container': group, 'nativeIndex': index},
                            'name': next((p for p in parts if p and p != 'None'), None) or f'Record {index + 1}',
                            'parts': [{'label': f'Reference {i + 1}', 'reference': p} for i, p in enumerate(parts)],
                            'attributes': {k: record.get(k) for k in ('level', 'quality')},
                            'card': card_model(record, group)})
        result['containers'][group] = records
    return result


def normalize_external(native, game):
    """External engines project only observed fields; preserve native identity."""
    if game not in ('bl2', 'tps', 'bl3') or native.get('schemaVersion') != 1:
        raise ValidationError('Unsupported external response schema.')
    kind = native.get('documentKind')
    if game in ('bl2', 'tps') and kind == 'character':
        groups = ['weapons', 'items', 'bank']
    elif game == 'bl3' and kind == 'character':
        groups = ['inventory']
    elif game == 'bl3' and kind == 'profile':
        groups = ['sharedBank', 'lostLoot']
    else:
        raise ValidationError('Unsupported document kind.')
    containers = native.get('containers')
    if not isinstance(containers, dict) or set(containers) != set(groups):
        raise ValidationError('Unexpected native containers.')
    meta = game_metadata(game)
    meta['state'] = 'Read-only native inspection; Xbox compatibility unverified'
    meta['capabilities'].update(inspect=True, roundtrip=True)
    meta['containers'] = groups
    if game in ('bl2', 'tps'):
        meta['itemFields'].append(field('rawGrade', 'Raw manufacturer grade'))
        if game == 'bl2': meta['characterFields'].append(field('skillPoints', 'Skill points'))
    if kind == 'profile':
        meta['characterFields'] = [field('goldenKeys', 'Golden keys'), field('diamondKeys', 'Diamond keys')]
    result = {'schemaVersion': SCHEMA_VERSION, 'game': meta, 'documentKind': kind,
              'preview': False, 'character': dict(native.get('character', {})),
              'sourceSha256': native.get('sourceSha256'), 'containers': {}}
    seen = set()
    for group in groups:
        rows = []
        for record in containers[group]:
            index = record.get('nativeIndex')
            collection = record.get('nativeCollection', group)
            if type(index) is not int or index < 0 or not isinstance(collection, str) or (collection,index) in seen:
                raise ValidationError('Invalid or duplicate native item reference.')
            seen.add((collection,index))
            rows.append({'ref': {'document': kind, 'container': group, 'nativeIndex': index,
                                 'nativeCollection': collection},
                         'name': record.get('name') or f'Record {index + 1}',
                         'parts': record.get('parts', []),
                         'attributes': record.get('attributes', {}),
                         'serialDecoded': record.get('serialDecoded', False),
                         'partsDecoded': record.get('partsDecoded', False),
                         'card': card_model(record.get('attributes', {}), group)})
        result['containers'][group] = rows
    return result


def preview_model(game):
    meta = game_metadata(game, preview=True)
    character = {'name': 'Sample character', 'class': 'Synthetic class', 'level': 12,
                 'cash': 1200, 'experience': 42, 'backpackSize': 12,
                 'skillPoints': 2, 'eridium': 10, 'opLevel': 0, 'moonstone': 6, 'mayhemLevel': 0}
    model = {'schemaVersion': SCHEMA_VERSION, 'game': meta, 'documentKind': 'synthetic',
             'preview': True, 'character': character, 'containers': {}}
    for group in meta['containers']:
        entries = []
        for index, name in enumerate({'weapons': ['Sample rifle', 'Sample launcher'],
                                      'items': ['Sample shield', 'Sample mod'],
                                      'bank': ['Sample stored rifle'],
                                      'sharedBank': ['Sample shared rifle'],
                                      'lostLoot': ['Sample lost item']}[group]):
            attrs = {'level': 12 - index, 'quality': 3, 'opLevel': 0, 'mayhemLevel': 0,
                     'manufacturer': 'Sample maker', 'rarity': 'legendary' if index == 0 else 'rare', 'anointment': 'Sample modifier'}
            weapon_type = 'Assault rifle' if group == 'weapons' and index == 0 else 'Launcher' if group == 'weapons' else None
            card_attrs = dict(attrs)
            if weapon_type:
                card_attrs.update(damage=120 - index*30, accuracy=85, fireRate=5.2, reloadTime=2.1, magazineSize=24)
            is_profile = group in ('sharedBank', 'lostLoot')
            entries.append({'ref': {'document': 'profile' if is_profile else 'character',
                                    'container': group, 'nativeIndex': index},
                            'name': name,
                            'parts': [{'label': 'Example component', 'reference': 'Synthetic.Part.A'},
                                      {'label': 'Example component', 'reference': 'Synthetic.Part.B'}],
                            'attributes': {f['key']: attrs[f['key']] for f in meta['itemFields']},
                            'card': card_model(card_attrs, group, preview=True, weapon_type=weapon_type)})
        model['containers'][group] = entries
    return model


def editor_catalog():
    return {'schemaVersion': SCHEMA_VERSION, 'games': [game_metadata(g, preview=True) for g in GAMES],
            'containers': CONTAINER_LABELS}
