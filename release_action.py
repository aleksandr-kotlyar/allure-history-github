"""Check the Action counter and the published Core digest before a release."""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.request import urlopen

IMAGE = "ghcr.io/aleksandr-kotlyar/allure-history-core"
CORE = "https://gitlab.com/api/v4/projects/83324453"
PIN = re.compile(rf"^ +default: {re.escape(IMAGE)}@(sha256:[0-9a-f]{{64}})$", re.M)


def check_version(tag, published):
    match = re.fullmatch(r"([1-9][0-9]{3}\.[1-9][0-9]*)\.([1-9][0-9]*)", tag)
    if not match:
        raise ValueError("Expected Action YYYY.CORE.N starting at 1")
    series = match[1]
    counters = [int(m[1]) for item in published
                if (m := re.fullmatch(re.escape(series) + r"\.([1-9][0-9]*)", item))]
    expected = f"{series}.{max(counters, default=0) + 1}"
    if tag != expected:
        raise ValueError(f"Expected Action {expected}, got {tag}")
    return f"{series}.0"


def check_pins(digest):
    for path in ("action.yml", "pages/action.yml", "s3/action.yml", "s3-index/action.yml",
                 ".github/workflows/allure-history.yml"):
        if PIN.findall(Path(path).read_text()) != [digest]:
            raise ValueError(f"{path} must pin {IMAGE}@{digest}")


def release_notes(tag, core, digest):
    body = Path(f"release-notes/{tag}.md").read_text().strip()
    if not body:
        raise ValueError("Missing Action release notes")
    link = f"https://gitlab.com/aleksandr-kotlyar/allure-history-core/-/releases/{core}"
    return f"{body}\n\nPowered by [Allure History Core {core}]({link})\n\n`{IMAGE}@{digest}`\n"


def manifest_digest(tag):
    data = subprocess.check_output(["skopeo", "inspect", "--raw", f"docker://{IMAGE}:{tag}"])
    return "sha256:" + hashlib.sha256(data).hexdigest()


def run():
    tag = os.environ["GITHUB_REF_NAME"]
    versions = subprocess.check_output([
        "gh", "api", "--paginate", "repos/{owner}/{repo}/releases",
        "--jq", ".[] | select(.draft == false and .prerelease == false) | .tag_name",
    ], text=True).splitlines()
    core = check_version(tag, versions)
    with urlopen(f"{CORE}/releases/{core}", timeout=30) as response:
        release = json.load(response)
    digest = manifest_digest(core)
    pin = f"registry.gitlab.com/aleksandr-kotlyar/allure-history-core@{digest}"
    if release["tag_name"] != core or pin not in release["description"]:
        raise ValueError(f"GHCR digest does not match Core {core}")
    check_pins(digest)
    notes = release_notes(tag, core, digest)
    alias = f"github-{tag}"
    tags = json.loads(subprocess.check_output(["skopeo", "list-tags", f"docker://{IMAGE}"]))["Tags"]
    if alias not in tags:
        subprocess.run(["skopeo", "copy", "--all", "--preserve-digests",
                        f"docker://{IMAGE}@{digest}", f"docker://{IMAGE}:{alias}"], check=True)
    if manifest_digest(alias) != digest:
        raise ValueError(f"{alias} points to a different Core image")
    print(notes)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        summary.write(notes)
    subprocess.run(["gh", "release", "create", tag, "--verify-tag", "--title", tag,
                    "--notes", notes], check=True)


if __name__ == "__main__":
    run()
