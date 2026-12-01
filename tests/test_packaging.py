"""What a release publishes: a version on PyPI cannot be replaced."""

import re
from pathlib import Path

import pytest

import mixi_cut

ROOT = Path(__file__).resolve().parent.parent


def read(name):
    path = ROOT / name
    if not path.exists():
        pytest.skip(f"{name} is not in this distribution")
    return path.read_text(encoding="utf-8")


def test_versions_agree():
    stated = {
        "pyproject.toml": re.search(r'^version = "([^"]+)"', read("pyproject.toml"), re.M).group(1),
        "CHANGELOG.md": re.search(r"^## \[([^\]]+)\]", read("CHANGELOG.md"), re.M).group(1),
    }
    cargo = ROOT / "decoder_rust" / "Cargo.toml"
    if cargo.exists():
        stated["Cargo.toml"] = re.search(r'^version = "([^"]+)"', cargo.read_text(), re.M).group(1)
    assert set(stated.values()) == {mixi_cut.__version__}, stated


def test_package_metadata_has_no_address():
    authors = re.search(r"^authors = \[(.*?)\]", read("pyproject.toml"), re.M | re.S).group(1)
    assert "@" not in authors


def test_readme_links_work_outside_the_repository():
    links = re.findall(r"\]\(([^)]+)\)|src=\"([^\"]+)\"", read("README.md"))
    relative = [x for pair in links for x in pair if x and not x.startswith(("http", "#"))]
    assert relative == []


def test_release_actions_are_fixed_to_a_commit():
    uses = re.findall(r"uses: (\S+)", read(".github/workflows/release.yml"))
    assert uses and [u for u in uses if not re.search(r"@[0-9a-f]{40}$", u)] == []


def test_pages_install_the_published_package():
    pages = [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]
    for page in pages:
        if page.exists() and "node_modules" not in page.parts:
            assert "not published on PyPI" not in page.read_text(encoding="utf-8"), page.name
    assert re.search(r"^pip install mixi-cut$", read("README.md"), re.M)


def test_pages_do_not_claim_frame_acquisition():
    """No decoder here acquires frames from audio: see Position Decoding in the Decoder Guide."""
    for name in ("README.md", "docs/index.md"):
        page = ROOT / name
        if page.exists():
            assert not re.search(r"frame acquisition (?:in|under)", page.read_text(encoding="utf-8"), re.I), name
