"""Unit and roundtrip tests for FavExtract core parsing, security guards, and exports."""

from __future__ import annotations

import json
import os
from pathlib import Path
from urllib.parse import urlsplit

import pytest

import FavoritenExtraktor as fe


def test_bookmark_node_validation_and_defaults() -> None:
    folder = fe.BookmarkNode("folder", "MyFolder")
    assert folder.type == "folder"
    assert folder.title == "MyFolder"
    assert folder.children == []

    link = fe.BookmarkNode("link", "", "https://example.org")
    assert link.title == ""
    assert link.href == "https://example.org"

    with pytest.raises(ValueError, match="Unsupported bookmark node type"):
        fe.BookmarkNode("separator", "---")


@pytest.mark.parametrize("encoding", ["utf-8-sig", "utf-8", "cp1252", "latin-1"])
def test_parse_netscape_html_nested_multiline_and_encodings(tmp_path: Path, encoding: str) -> None:
    html_text = """<!DOCTYPE NETSCAPE-Bookmark-file-1>
<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">
<DL><p>
    <DT><H3>
        Büro &amp; Projekte
    </H3>
    <DL><p>
        <DT><A HREF="https://example.com/pfad">
            Projekt Übersicht
        </A>
        <DT><A HREF="https://example.org/cafe">Café</A>
    </DL><p>
    <DT><A HREF="https://example.net">Root Link</A>
</DL><p>
"""
    src = tmp_path / f"bookmarks_{encoding}.html"
    src.write_bytes(html_text.encode(encoding))

    assert fe.detect_bookmark_format(str(src)) == "html"
    tree = fe.parse_bookmarks_auto(str(src))

    assert tree.type == "folder"
    assert len(tree.children) == 2
    sub = tree.children[0]
    assert sub.type == "folder"
    assert "Büro & Projekte" in sub.title
    assert [c.title for c in sub.children] == ["Projekt Übersicht", "Café"]
    assert tree.children[1].href == "https://example.net"


def test_parse_firefox_json_skips_place_and_separators(tmp_path: Path) -> None:
    payload = {
        "title": "",
        "type": "text/x-moz-place-container",
        "children": [
            {
                "title": "Toolbar",
                "type": "text/x-moz-place-container",
                "children": [
                    {"title": "Most Visited", "type": "text/x-moz-place", "uri": "place:sort=8&maxResults=10"},
                    {"title": "", "type": "text/x-moz-place-separator"},
                    {"title": "Python Docs", "type": "text/x-moz-place", "uri": "https://docs.python.org/3/"},
                ],
            }
        ],
    }
    src = tmp_path / "firefox_bookmarks.json"
    src.write_text(json.dumps(payload), encoding="utf-8")

    assert fe.detect_bookmark_format(str(src)) == "json"
    tree = fe.parse_bookmarks_auto(str(src))
    links = list(fe._iter_tree_links(tree))
    assert len(links) == 1
    parts, title, href = links[0]
    assert parts == ["Ordner", "Toolbar"] or parts == ["Toolbar"]
    assert title == "Python Docs"
    assert href == "https://docs.python.org/3/"


@pytest.mark.parametrize(
    ("raw_url", "expected"),
    [
        ("https://example.com/path?a=1", "https://example.com/path?a=1"),
        ("  http://localhost:8080/test  ", "http://localhost:8080/test"),
        ("javascript:alert(1)", None),
        ("file:///C:/Windows/System32/calc.exe", None),
        ("data:text/html,<script>alert(1)</script>", None),
        ("place:sort=8", None),
        ("https://example.com\r\nIconFile=C:\\evil.ico", None),
        ("https://example.com\nURL=https://evil.invalid", None),
        ("", None),
        ("https://", None),
    ],
)
def test_normalize_http_url_rejects_unsafe_and_crlf(raw_url: str, expected: str | None) -> None:
    result = fe.normalize_http_url(raw_url)
    assert result == expected
    if result is not None:
        assert urlsplit(result).scheme in {"http", "https"}


def test_sanitize_filename_windows_chars_and_reserved_names() -> None:
    cleaned = fe.sanitize_filename('A<b>C:D"E/F\\G|H?I*J   . ')
    for bad in '<>:"/\\|?*':
        assert bad not in cleaned
    assert cleaned == "A_b_C_D_E_F_G_H_I_J"

    for reserved in ("CON", "prn", "Aux", "NUL", "COM1", "lpt9"):
        sanitized = fe.sanitize_filename(f"{reserved}.url")
        stem = os.path.splitext(sanitized)[0].upper()
        assert stem not in fe.WINDOWS_RESERVED_NAMES

    assert fe.sanitize_filename("   ...  ") == "Unbenannt"
    long_name = "x" * 240 + ".url"
    bounded = fe.sanitize_filename(long_name, max_len=180)
    assert len(bounded) <= 180
    assert bounded.endswith(".url")


def test_write_url_file_collision_and_unsafe_skip(tmp_path: Path) -> None:
    p1 = Path(fe.write_url_file(str(tmp_path), "Example", "https://example.com/1"))
    p2 = Path(fe.write_url_file(str(tmp_path), "Example", "https://example.com/2"))
    p3 = Path(fe.write_url_file(str(tmp_path), "Example", "https://example.com/3"))

    assert p1.name == "Example.url"
    assert p2.name == "Example (2).url"
    assert p3.name == "Example (3).url"
    assert p1.exists() and p2.exists() and p3.exists()

    assert fe.write_url_file(str(tmp_path), "Blocked", "javascript:alert(1)") is None
    assert fe.write_url_file(str(tmp_path), "BlockedCRLF", "https://example.com\n[Evil]") is None


def test_read_url_file_and_scan_url_folder_skips_unsafe_and_empty(tmp_path: Path) -> None:
    valid_dir = tmp_path / "Links"
    valid_dir.mkdir()
    fe.write_url_file(str(valid_dir), "Docs", "https://docs.python.org")

    unsafe_file = valid_dir / "LocalFile.url"
    unsafe_file.write_text("[InternetShortcut]\r\nURL=file:///C:/secret.txt\r\n", encoding="utf-8")

    empty_dir = tmp_path / "EmptySubdir"
    empty_dir.mkdir()

    tree = fe.scan_url_folder(str(tmp_path))
    assert len(tree.children) == 1
    links_folder = tree.children[0]
    assert links_folder.title == "Links"
    assert len(links_folder.children) == 1
    assert links_folder.children[0].href == "https://docs.python.org"


def test_export_tree_and_reverse_roundtrip(tmp_path: Path) -> None:
    root = fe.BookmarkNode("folder", "ROOT")
    dev = fe.BookmarkNode("folder", "Dev")
    dev.children.append(fe.BookmarkNode("link", "GitHub <Docs> & Tools", "https://github.com/13upto200/FavExtract"))
    dev.children.append(fe.BookmarkNode("link", "EvilScript", "javascript:alert(1)"))
    root.children.append(dev)

    url_out = tmp_path / "url_export"
    res = fe.export_tree_to_url_folder(root, str(url_out))
    assert len(res["created"]) == 1
    assert res["skipped"] == 1
    assert res["errors"] == []

    scanned = fe.scan_url_folder(str(url_out))
    html_out = tmp_path / "restored.html"
    fe.export_bookmarks_html(scanned, str(html_out))
    assert html_out.is_file()

    reparsed = fe.parse_bookmarks_html(str(html_out))
    roundtrip_links = list(fe._iter_tree_links(reparsed))
    assert len(roundtrip_links) == 1
    assert roundtrip_links[0][2] == "https://github.com/13upto200/FavExtract"


def test_export_tree_handles_oserror_gracefully(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = fe.BookmarkNode("folder", "ROOT")
    root.children.append(fe.BookmarkNode("link", "WillFail", "https://example.org/fail"))
    root.children.append(fe.BookmarkNode("link", "WillPass", "https://example.org/ok"))

    orig_write = fe.write_url_file

    def flaky_write(folder_path: str, title: str, href: str):
        if title == "WillFail":
            raise OSError("Simulated path limit / permission denial")
        return orig_write(folder_path, title, href)

    monkeypatch.setattr(fe, "write_url_file", flaky_write)

    res = fe.export_tree_to_url_folder(root, str(tmp_path))
    assert len(res["created"]) == 1
    assert res["skipped"] == 1
    assert len(res["errors"]) == 1
    assert "WillFail" in res["errors"][0]
