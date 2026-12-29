"""Versioned, immutable identity and capability contracts (not a serializer).

An inspection identifies a local source and selected engine, not a proven console
format. No native mutation or restore capability is supported by this version.
"""
from dataclasses import asdict, dataclass
import re
from .offline import ValidationError

VERSION = 1
FORMATS = {
    'bl1-wsg': ('bl1', 'character', 'willowtree-headless'),
    'bl2-pc': ('bl2', 'character', 'gibbed-bl2'),
    'bl2-x360': ('bl2', 'character', 'gibbed-bl2'),
    'tps-pc': ('tps', 'character', 'gibbed-tps'),
    'tps-x360': ('tps', 'character', 'gibbed-tps'),
    'bl3-character': ('bl3', 'character', 'bl3-cli'),
    'bl3-profile': ('bl3', 'profile', 'bl3-cli'),
}
CONTAINERS = {
    'bl1-wsg': ('weapons', 'items', 'bank'),
    'bl2-pc': ('weapons', 'items', 'bank'),
    'bl2-x360': ('weapons', 'items', 'bank'),
    'tps-pc': ('weapons', 'items', 'bank'),
    'tps-x360': ('weapons', 'items', 'bank'),
    'bl3-character': ('inventory',),
    'bl3-profile': ('sharedBank', 'lostLoot'),
}


def require(condition, reason):
    if not condition:
        raise ValidationError(reason)


def digest(value):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value) is not None


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{32}', value) is not None


@dataclass(frozen=True)
class EngineIdentity:
    game: str
    format_id: str
    document_kind: str
    engine_id: str
    upstream_revision: str
    response_schema: int = 1
    edition: str | None = None
    build: str | None = None
    platform_confirmed: bool = False

    def __post_init__(self):
        require(isinstance(self.format_id, str) and
                FORMATS.get(self.format_id) == (self.game, self.document_kind, self.engine_id),
                'Mismatched engine namespace or document kind.')
        require(isinstance(self.upstream_revision, str) and
                re.fullmatch(r'[0-9a-f]{40}', self.upstream_revision) is not None,
                'Invalid upstream revision.')
        require(type(self.response_schema) is int and self.response_schema == 1
                and self.platform_confirmed is False and self.edition is None and self.build is None,
                'Unverified edition, build, platform or response schema.')


@dataclass(frozen=True)
class CapabilitySet:
    inspect: bool = False
    roundtrip: bool = False
    draft: bool = False
    code_decode: bool = False
    code_encode: bool = False
    resolve: bool = False
    validate: bool = False
    add: bool = False
    duplicate: bool = False
    delete: bool = False
    move: bool = False
    level_sync: bool = False
    equipped_state: bool = False
    write_local: bool = False
    write_cloud: bool = False
    restore: bool = False
    console_verified: bool = False
    containers: tuple[str, ...] = ()
    categories: tuple[str, ...] = ()

    def __post_init__(self):
        for key, value in asdict(self).items():
            if key not in ('containers', 'categories'):
                require(type(value) is bool, 'Capability must be boolean.')
                if key not in ('inspect', 'roundtrip', 'draft'):
                    require(value is False, 'Capability not supported in contract v1.')
        require(not self.roundtrip or self.inspect, 'Roundtrip requires inspection.')
        require(not self.draft or self.inspect, 'Draft requires inspection.')
        require(type(self.containers) is tuple and all(isinstance(c, str) and c in
                        {g for groups in CONTAINERS.values() for g in groups} for c in self.containers)
                and len(set(self.containers)) == len(self.containers) and self.categories == (), 'Unsupported containers or categories.')

    @classmethod
    def for_inspection(cls, identity: EngineIdentity):
        return cls(inspect=True, roundtrip=True, draft=identity.game == 'bl1',
                   containers=CONTAINERS[identity.format_id])


@dataclass(frozen=True)
class DocumentRef:
    workspace_id: str
    source_sha256: str
    engine: EngineIdentity

    def __post_init__(self):
        require(identifier(self.workspace_id) and digest(self.source_sha256)
                and isinstance(self.engine, EngineIdentity), 'Invalid document identity.')

    def require_current(self, source_sha256):
        require(self.source_sha256 == source_sha256, 'Stale source hash.')


@dataclass(frozen=True)
class NativeItemRef:
    document: DocumentRef
    container: str
    native_collection: str
    native_index: int
    native_fingerprint: str | None = None

    def __post_init__(self):
        require(isinstance(self.document, DocumentRef) and
                self.container in CONTAINERS[self.document.engine.format_id],
                'Container does not belong to document kind.')
        require(isinstance(self.native_collection, str) and 0 < len(self.native_collection) <= 128
                and type(self.native_index) is int and 0 <= self.native_index < 2**31,
                'Invalid native collection or index.')
        # Engines do not yet emit a verified native-record fingerprint.
        require(self.native_fingerprint is None, 'Native fingerprint not verified in contract v1.')


def inspection_contract(identity, workspace_id, source_sha256, view):
    """Attach identity without treating the lossy projection as native evidence."""
    document = DocumentRef(workspace_id, source_sha256, identity)
    require(view.get('preview') is False and view.get('sourceSha256') == source_sha256
            and view.get('documentKind') == identity.document_kind
            and view.get('game', {}).get('id') == identity.game, 'Projection identity mismatch.')
    groups = view.get('containers')
    require(isinstance(groups, dict) and set(groups) == set(CONTAINERS[identity.format_id]),
            'Projection container mismatch.')
    refs = []
    seen = set()
    for group, records in groups.items():
        require(isinstance(records, list), 'Malformed projected records.')
        for record in records:
            require(isinstance(record, dict) and isinstance(record.get('ref'), dict),
                    'Missing native item reference.')
            ref = record['ref']
            require(ref.get('document') == identity.document_kind and ref.get('container') == group,
                    'Native item reference mismatch.')
            item = NativeItemRef(document, group, ref.get('nativeCollection', group),
                                 ref.get('nativeIndex'))
            key = (item.native_collection, item.native_index)
            require(key not in seen, 'Duplicate native item identity.')
            seen.add(key)
            refs.append({'container': group, 'native_collection': item.native_collection,
                         'native_index': item.native_index, 'native_fingerprint': None})
    return {'version': VERSION, 'document': asdict(document),
            'capabilities': asdict(CapabilitySet.for_inspection(identity)), 'items': refs}
