"""Synthetic process-level exchange tests. No game assets or saves."""
import json
from pathlib import Path
import subprocess
import sys

engine = Path(sys.argv[1]).resolve()

def run(action, format_id, kind, value, ok=True):
    result = subprocess.run(["dotnet", str(engine), action, format_id, kind],
                            input=value, capture_output=True, timeout=30)
    if not ok:
        assert result.returncode == 2, (action, result.returncode)
        assert not result.stdout
        return
    assert result.returncode == 0, (action, result.returncode, result.stderr)
    report = json.loads(result.stdout)
    assert report["game"] == "bl1"
    assert report["format"] == format_id and report["kind"] == kind
    assert report["canonicalRoundtrip"] is True
    assert report["nativeItemVerified"] is False
    assert report["compatibilityVerified"] is False and report["executable"] is False
    return report

for count, kind in [(14, "weapon"), (9, "item")]:
    parts = ["Synthetic.Part" + str(i) for i in range(count)]
    parts[2] = ""
    parts[3] = "None"
    for version in (4, 6):
        fmt = "willowtree-bl1-text-v" + str(version)
        values = [5, -12, 2, 32767] + ([1, 0] if version == 6 else [])
        canonical = "\r\n".join(parts + list(map(str, values))) + "\r\n"
        decoded = run("gear-decode", fmt, kind, canonical.encode())
        assert decoded["parts"] == parts and decoded["values"] == values
        assert decoded["canonicalCode"] == canonical
        encoded = run("gear-encode", fmt, kind, json.dumps({"parts": parts, "values": values}).encode())
        assert encoded == decoded
        run("gear-decode", "unknown", kind, canonical.encode(), False)
        other = "willowtree-bl1-text-v" + str(6 if version == 4 else 4)
        run("gear-decode", other, kind, canonical.encode(), False)
        run("gear-decode", fmt, "item" if kind == "weapon" else "weapon", canonical.encode(), False)
        run("gear-encode", fmt, kind, json.dumps({"parts": parts, "values": values, "other": 1}).encode(), False)
        run("gear-decode", fmt, kind, b"\xff", False)
        run("gear-decode", fmt, kind, b"x" * 65537, False)
        if version == 6:
            run("gear-encode", fmt, kind, json.dumps({"parts": parts, "values": values[:-1] + [2]}).encode(), False)
print("Synthetic gear exchange process tests passed; native compatibility unverified.")


# Verify the actual Python-to-C# boundary and absence of false validity.
from tempfile import TemporaryDirectory
import sqlite3
from pandora_savelab.gear_exchange import check_code, exchange
from pandora_savelab.local_catalog import SCHEMA, DB_NAME

with TemporaryDirectory() as temp:
    root = Path(temp)
    with sqlite3.connect(root / DB_NAME) as db:
        db.executescript(SCHEMA)
        db.execute('INSERT INTO sources VALUES (?,?,?,?,?,?,?)',
                   (1,'localized-csv','bl1','Synthetic edition','en','Synthetic source','a'*64))
        db.execute('INSERT INTO records VALUES (?,?,?,?,?,?,?,?)',
                   (1,'part','Synthetic.Part0',1,'Synthetic name',None,None,'{}'))
    db.close()
    data = check_code(root, engine, fmt, kind, canonical, 'Synthetic edition')
    assert data['slots'][0]['status'] == 'matched-local-reference'
    assert data['validation']['eligibleForInsertion'] is False
    assert exchange(engine,'encode',fmt,kind,{'parts':parts,'values':values})['canonicalCode'] == canonical
print("Python gateway and catalog evidence smoke passed.")
