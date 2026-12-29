"""Optional account/profile and read-only cloud operations for the local UI.

Uses the pinned upstream package and the user's existing local session only.
"""
from pathlib import Path
import importlib.util
from urllib.parse import urlparse
from .offline import ValidationError


def avatar_url(value):
    if not isinstance(value, str):
        return None
    u = urlparse(value)
    host = u.hostname or ''
    if u.scheme != 'https' or u.username or u.password or u.port not in (None, 443):
        return None
    if host == 'images-eds.xboxlive.com' or host == 'images.xboxlive.com' or host.endswith('.xboxlive.com') or host.endswith('.xbox.com'):
        return value
    return None


def session():
    if importlib.util.find_spec('xbox_save_harvest') is None:
        return None
    from xbox_save_harvest.auth.session import load_session
    return load_session()


def status():
    try:
        s = session()
        if s and not s.xsts_token.is_expired():
            return {'state': 'connected', 'gamertag': s.gamertag or 'Xbox player', 'avatar': None}
        return {'state': 'expired' if s else 'local', 'gamertag': None, 'avatar': None}
    except Exception:
        return {'state': 'local', 'gamertag': None, 'avatar': None}


def require_session():
    s = session()
    if not s or s.xsts_token.is_expired() or not s.xuid:
        raise ValidationError('Sign in locally with pandora cloud-login, then refresh.')
    return s


def profile():
    # Microsoft's documented read-only profile lookup uses POST, but changes no data.
    s = require_session()
    import httpx
    result = {'state': 'connected', 'gamertag': s.gamertag or 'Xbox player', 'avatar': None}
    with httpx.Client(timeout=15, follow_redirects=False) as client:
        response = client.post('https://profile.xboxlive.com/users/batch/profile/settings',
            headers={'Authorization': s.xsts_token.authorization_header(), 'x-xbl-contract-version': '2'},
            json={'userIds': [s.xuid], 'settings': ['Gamertag', 'GameDisplayPicRaw']})
    if response.status_code != 200:
        result['note'] = 'Gamerpic unavailable for this session; no further requests made.'
        return result
    for p in response.json().get('profileUsers', []):
        if str(p.get('id')) != s.xuid:
            continue
        settings = {x.get('id'): x.get('value') for x in p.get('settings', [])}
        result['gamertag'] = settings.get('Gamertag') or result['gamertag']
        result['avatar'] = avatar_url(settings.get('GameDisplayPicRaw'))
    return result


def titles():
    s = require_session()
    import httpx
    from xbox_save_harvest.discovery import fetch_title_history, find_matching_titles
    with httpx.Client(timeout=30, follow_redirects=False) as client:
        result = fetch_title_history(client, xuid=s.xuid, xsts_token=s.xsts_token)
    return s, find_matching_titles(result.titles, ['Borderlands'])


def list_titles():
    _, entries = titles()
    return [{'id': t.title_id, 'name': t.name, 'devices': list(t.devices), 'available': t.has_cloud_ids} for t in entries]


def export(title_id: str, root: Path):
    # Re-discover on the current session, not arbitrary title IDs or user IDs.
    s, entries = titles()
    t = next((t for t in entries if t.title_id == title_id and t.has_cloud_ids), None)
    if t is None:
        raise ValidationError('Select an eligible Borderlands title from discovery.')
    import httpx
    from xbox_save_harvest.export import export_title_raw
    with httpx.Client(timeout=30, follow_redirects=False) as client:
        result = export_title_raw(client, xuid=s.xuid, xsts_token=s.xsts_token, title=t, output_root=root)
    return result.status
