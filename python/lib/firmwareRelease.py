"""The newest firmware (#215): the latest release on GitHub and its .dfu, to
tell when the pedal runs an older one and update it with no file to look for.
The web configurator has the same .dfu put beside its page when it is
published (.github/workflows/pages.yml)."""

import json
import re
import ssl
import urllib.request
from pathlib import Path

REPO = "Charles5150/midi-commander-custom"
LATEST_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
ASSET = re.compile(r"^midi-commander-custom-.+\.dfu$")


class ReleaseError(Exception):
    pass


def _major_minor(version):
    m = re.match(r"\s*v?(\d+)\.(\d+)", str(version or ""))
    return (int(m.group(1)), int(m.group(2))) if m else None


def version_behind(version, newest) -> bool:
    """The pedal's version is older than the newest; False when either
    cannot be read, as nothing can be said then ("1.45-cfw.1" is 1.45)."""
    a, b = _major_minor(version), _major_minor(newest)
    return bool(a and b and a < b)


def parse_release(data: dict):
    """{version, name, url} from GitHub's answer for a release, or None
    when it carries no .dfu."""
    version = str(data.get("tag_name", "")).lstrip("v")
    if not _major_minor(version):
        return None
    for asset in data.get("assets", []):
        if ASSET.match(asset.get("name", "")):
            return {"version": version, "name": asset["name"], "url": asset["browser_download_url"]}
    return None


def _open(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": "midi-commander-configurator",
                                              "Accept": "application/vnd.github+json"})
    try:
        return urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context())
    except Exception as e:  # noqa: BLE001
        reason = getattr(e, "reason", None) or e
        raise ReleaseError(f"GitHub could not be reached: {reason}") from None


def latest_release(timeout=6.0):
    """The latest release's version and .dfu, as parse_release gives them."""
    with _open(LATEST_URL, timeout) as r:
        try:
            data = json.load(r)
        except ValueError:
            raise ReleaseError("GitHub's answer could not be read") from None
    release = parse_release(data)
    if release is None:
        raise ReleaseError("the latest release has no .dfu file")
    return release


def download(release, folder, timeout=30.0) -> Path:
    """The release's .dfu saved in folder; its path."""
    path = Path(folder) / release["name"]
    with _open(release["url"], timeout) as r:
        path.write_bytes(r.read())
    return path
