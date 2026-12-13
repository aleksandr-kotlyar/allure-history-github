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


PINS = ("action.yml", "pages/action.yml", "s3/action.yml", "s3-index/action.yml",
        ".github/workflows/allure-history.yml")


@pytest.mark.parametrize("changed", PINS)
def test_all_default_pins_match_the_release(tmp_path, monkeypatch, changed):
    monkeypatch.chdir(tmp_path)
    digest = "sha256:" + "a" * 64
    for name in PINS:
        path = Path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"  default: {release.IMAGE}@{digest}\n")
    release.check_pins(digest)
    Path(changed).write_text("  default: latest\n")
    with pytest.raises(ValueError, match=changed):
        release.check_pins(digest)


def test_checked_in_images_share_the_same_digest():
    digest, = release.PIN.findall(Path("action.yml").read_text())
    release.check_pins(digest)


def test_release_notes_include_upgrade_instructions_and_core_pin(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    path = Path("release-notes/2026.13.1.md")
    path.parent.mkdir()
    with pytest.raises(FileNotFoundError):
        release.release_notes("2026.13.1", "2026.13.0", "sha256:test")
    path.write_text("   ")
    with pytest.raises(ValueError, match="Missing"):
        release.release_notes("2026.13.1", "2026.13.0", "sha256:test")
    path.write_text("Upgrade instructions")
    notes = release.release_notes("2026.13.1", "2026.13.0", "sha256:test")
    assert notes.startswith("Upgrade instructions")
    assert "/releases/2026.13.0" in notes and f"{release.IMAGE}@sha256:test" in notes
