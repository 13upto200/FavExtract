"""
Tests for app icon assets and window icon binding in FavExtract.
"""

from pathlib import Path
from PIL import Image
import pytest

PROJECT_ROOT = Path(__file__).parent.parent

def test_icon_files_exist():
    """Verify that all required icon assets exist in project root and assets directory."""
    expected_root_files = [
        "FavExtract.png",
        "FavExtract.ico",
        "icon.png",
        "icon.ico",
        "favicon.ico"
    ]
    for filename in expected_root_files:
        file_path = PROJECT_ROOT / filename
        assert file_path.exists(), f"Missing icon file in root: {filename}"
        assert file_path.stat().st_size > 0, f"Empty icon file: {filename}"

    assets_dir = PROJECT_ROOT / "assets"
    assert assets_dir.exists() and assets_dir.is_dir(), "Assets directory missing"

    expected_asset_files = [
        "icon.png",
        "icon.ico",
        "icon-512.png",
        "icon-192.png",
        "apple-touch-icon.png",
        "favicon.png",
        "favicon.ico"
    ]
    for filename in expected_asset_files:
        file_path = assets_dir / filename
        assert file_path.exists(), f"Missing asset icon file: {filename}"
        assert file_path.stat().st_size > 0, f"Empty asset icon file: {filename}"

def test_icon_dimensions_and_validity():
    """Verify image dimensions and validity of generated icon PNGs."""
    png_checks = [
        (PROJECT_ROOT / "FavExtract.png", (512, 512)),
        (PROJECT_ROOT / "icon.png", (512, 512)),
        (PROJECT_ROOT / "assets" / "icon-512.png", (512, 512)),
        (PROJECT_ROOT / "assets" / "icon-192.png", (192, 192)),
        (PROJECT_ROOT / "assets" / "apple-touch-icon.png", (180, 180)),
        (PROJECT_ROOT / "assets" / "favicon.png", (32, 32))
    ]
    for file_path, expected_size in png_checks:
        with Image.open(file_path) as img:
            assert img.size == expected_size, f"Size mismatch for {file_path.name}: got {img.size}, expected {expected_size}"
            assert img.format == "PNG", f"Format error for {file_path.name}: {img.format}"

def test_build_scripts_reference_canonical_icon():
    """Verify build_exe.bat and FavExtract.spec reference FavExtract.ico."""
    bat_file = PROJECT_ROOT / "build_exe.bat"
    if bat_file.exists():
        content = bat_file.read_text(encoding="utf-8")
        assert "FavExtract.ico" in content, "build_exe.bat does not reference FavExtract.ico"
        assert "BCO." not in content, "build_exe.bat still references old temp icon"

    spec_file = PROJECT_ROOT / "FavExtract.spec"
    if spec_file.exists():
        content = spec_file.read_text(encoding="utf-8")
        assert "FavExtract.ico" in content, "FavExtract.spec does not reference FavExtract.ico"
        assert "BCO." not in content, "FavExtract.spec still references old temp icon"

def test_no_legacy_temp_icon_remnants():
    """Ensure old temporary icon files are no longer in the project directory."""
    for item in PROJECT_ROOT.glob("BCO.*"):
        pytest.fail(f"Found legacy temp icon file: {item.name}")
