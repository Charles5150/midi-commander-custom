from lib.firmwareRelease import parse_release, version_behind


def test_version_behind():
    assert version_behind("1.45", "1.47")
    assert version_behind("0.99", "1.0")
    assert version_behind("1.9", "1.47")
    assert not version_behind("1.47", "1.47")
    assert not version_behind("1.48", "1.47")
    assert not version_behind("1.45-cfw.1", "1.45")
    assert version_behind("1.45-cfw.1", "v1.46")
    # Nothing can be said about a version that cannot be read
    assert not version_behind("unknown", "1.47")
    assert not version_behind("1.45", None)


def test_parse_release():
    data = {
        "tag_name": "v1.47",
        "assets": [
            {"name": "notes.txt", "browser_download_url": "https://x/notes.txt"},
            {"name": "midi-commander-custom-1.47.dfu", "browser_download_url": "https://x/a.dfu"},
        ],
    }
    assert parse_release(data) == {"version": "1.47", "name": "midi-commander-custom-1.47.dfu", "url": "https://x/a.dfu"}
    assert parse_release({"tag_name": "v1.47", "assets": []}) is None
    assert parse_release({"tag_name": "nightly", "assets": data["assets"]}) is None
