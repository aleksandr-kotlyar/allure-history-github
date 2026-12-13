from pathlib import Path

import pytest

import release_action as release


@pytest.mark.parametrize("tag,previous,core", [
    ("2026.5.1", ["2026.4.8"], "2026.5.0"),
    ("2026.5.11", ["2026.5.10", "2026.5.9"], "2026.5.0"),
    ("2027.1.1", ["2026.5.10"], "2027.1.0"),
])
def test_action_has_its_own_counter(tag, previous, core):
    assert release.check_version(tag, previous) == core


@pytest.mark.parametrize("tag", ["2026.5.0", "2026.5.01", "2026.5.2", "2026.0.1", "v2026.5.1", "2026.5.1-rc"])
def test_invalid_or_skipped_version(tag):
    with pytest.raises(ValueError):
        release.check_version(tag, [])


def test_all_default_pins_match_the_release(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    digest = "sha256:" + "a" * 64
    for name in ("action.yml", "pages/action.yml", "s3/action.yml"):
        path = Path(name)
        path.parent.mkdir(exist_ok=True)
        field = "default: " if name.startswith("s3/") else "image: docker://"
        path.write_text(f"  {field}{release.IMAGE}@{digest}\n")
    release.check_pins(digest)
    Path("s3/action.yml").write_text("  default: latest\n")
    with pytest.raises(ValueError, match="s3/action.yml"):
        release.check_pins(digest)
