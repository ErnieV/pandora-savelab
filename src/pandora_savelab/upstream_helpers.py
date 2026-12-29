"""Small pure functions from LoozyEditor, MIT.

Source: engine/xbox_cloud/common.py at 2128c6c4ac6b867f2875d8b5ecb8252e8c7e142a
Copyright (c) 2026 LoozyEditor Contributors.
Full license: third_party/LoozyEditor-LICENSE.txt in the repository.
"""
import hashlib
import json


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
