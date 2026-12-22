"""Exercise the offline source approval gate without contacting GitHub."""
import hashlib
import io
import json

import pytest

from tools import vendor_formula_library as vendor


def test_source_approval(tmp_path, monkeypatch):
    monkeypatch.setattr(vendor, "ROOT", tmp_path)
    path = tmp_path / "data/mechanics/formula-library.json"
    path.parent.mkdir(parents=True)
    payload = b"fixture"
    approved = {"LICENSE": hashlib.sha256(payload).hexdigest()}
    path.write_text(json.dumps({"commit": vendor.COMMIT, "files": approved}))
    git_id = hashlib.sha1(b"blob 7\0" + payload, usedforsecurity=False).hexdigest()
    tree = {"tree": [{"type": "blob", "path": "LICENSE", "sha": git_id}]}

    def download(url, timeout):
        return io.BytesIO(payload if url.endswith("/LICENSE") else json.dumps(tree).encode())

    monkeypatch.setattr(vendor.urllib.request, "urlopen", download)
    vendor.build()
    cached = tmp_path / ".tmp/formula-source/LICENSE"
    assert cached.read_bytes() == payload
    cached.write_bytes(b"changed")
    with pytest.raises(ValueError, match="Unapproved source"):
        vendor.build()
