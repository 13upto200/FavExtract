"""Comprehensive parser, export, reverse-roundtrip, and drop-parser tests (TW-FE-01/02/03/05)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

import FavoritenExtraktor as fe


# ---------------------- TW-FE-01: Parser contracts ----------------------


def test_firefox_json_utf8_bom_supported(tmp_path: Path) -> None:
    payload = {
        "title": "Lesezeichen-Menü",
        "type": "text/x-moz-place-container",
        "children": [
            {"title": "Bücher & Musik", "type": "text/x-moz-place", "uri": "https://example.org/buecher"},
        ],
    }
    src = tmp_path / "bookmarks_bom.json"
    src.write_bytes(b"\xef\xbb\xbf" + json.dumps(payload, ensure_ascii=False).encode("utf-8"))

    assert fe.detect_bookmark_format(str(src)) == "json"
    tree = fe.parse_bookmarks_auto(str(src))
    links = list(fe._iter_tree_links(tree))
    assert len(links) == 1
    assert links[0][1] == "Bücher & Musik"
    assert links[0][2] == "https://example.org/buecher"


@pytest.mark.parametrize("raw_json", ["[]", '"just a string"', "123", "null"])
def test_firefox_json_rejects_non_object_root(tmp_path: Path, raw_json: str) -> None:
    src = tmp_path / "bad_root.json"
    src.write_text(raw_json, encoding="utf-8")

    with pytest.raises(ValueError, match="object"):
        fe.parse_firefox_json(str(src))


def test_firefox_json_skips_invalid_children_separators_and_place_without_type(tmp_path: Path) -> None:
    payload = {
        "title": "Root",
        "type": "text/x-moz-place-container",
        "children": [
            None,
            "not-a-dict",
            42,
            {"title": "SepWithUri", "type": "text/x-moz-place-separator", "uri": "https://should-skip.example"},
            {"title": "UntypedPlaceQuery", "uri": "place:folder=BOOKMARKS_MENU"},
            {"title": "UppercasePlaceQuery", "type": "text/x-moz-place", "uri": "PLACE:sort=8"},
            {
                "title": "BrokenContainer",
                "type": "text/x-moz-place-container",
                "children": "not-a-list",
            },
            {
                "title": "Nested",
                "type": "text/x-moz-place-container",
                "children": [
                    {"title": "Valid", "type": "text/x-moz-place", "uri": "https://valid.example/ok"},
                ],
            },
        ],
    }
    src = tmp_path / "firefox_edge_cases.json"
    src.write_text(json.dumps(payload), encoding="utf-8")

    tree = fe.parse_firefox_json(str(src))
    links = list(fe._iter_tree_links(tree))
    assert len(links) == 1
    assert links[0] == (["Nested"], "Valid", "https://valid.example/ok")


def test_firefox_json_invalid_syntax_raises_and_cli_fails_closed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src = tmp_path / "broken.json"
    src.write_text("{not valid json", encoding="utf-8")

    rc = fe.run_cli(["inspect", "--input", str(src), "--json"])
    assert rc == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is False
    assert "error" in payload


def test_netscape_html_deep_nesting_entities_and_unbalanced_dl(tmp_path: Path) -> None:
    html_text = """<!DOCTYPE NETSCAPE-Bookmark-file-1>
<DL><p>
  <DT><H3>Ebene 1</H3>
  <DL><p>
    <DT><H3>Ebene 2</H3>
    <DL><p>
      <DT><H3>Ebene 3 &amp; &quot;Quotes&quot;</H3>
      <DL><p>
        <DT><A HREF="https://example.org/a?x=1&amp;y=2">Titel mit &#39;Hochkomma&#39; &amp; Umlaut äöüß</A>
        <DT><A HREF="https://example.org/no-title"></A>
        <DT><A>Link ohne HREF</A>
      </DL><p>
    </DL><p>
  </DL><p>
  </DL><p>
  </DL><p>
  <DT><A HREF="https://example.net/after">Nach Extra-DL</A>
"""
    src = tmp_path / "deep.html"
    src.write_text(html_text, encoding="utf-8")

    tree = fe.parse_bookmarks_html(str(src))
    links = list(fe._iter_tree_links(tree))
    assert len(links) == 4
    assert links[0] == (
        ["Ebene 1", "Ebene 2", 'Ebene 3 & "Quotes"'],
        "Titel mit 'Hochkomma' & Umlaut äöüß",
        "https://example.org/a?x=1&y=2",
    )
    assert links[1][1] == "https://example.org/no-title"
    assert links[2][2] is None
    assert links[3] == ([], "Nach Extra-DL", "https://example.net/after")


def test_netscape_html_empty_folder_and_unclosed_a_do_not_crash(tmp_path: Path) -> None:
    html_text = """<!DOCTYPE NETSCAPE-Bookmark-file-1>
<DL><p>
  <DT><H3>   </H3>
  <DL><p>
    <DT><A HREF="https://example.org/inside">Inside Empty Title</A>
  </DL><p>
  <DT><A HREF="https://example.org/unclosed">Unclosed
</DL><p>
"""
    src = tmp_path / "malformed.html"
    src.write_text(html_text, encoding="utf-8")

    tree = fe.parse_bookmarks_html(str(src))
    links = list(fe._iter_tree_links(tree))
    assert len(links) == 1
    assert links[0][1] == "Inside Empty Title"


# ---------------------- TW-FE-02: Export & reverse integrity ----------------------


def test_write_url_file_respects_max_len_including_extension(tmp_path: Path) -> None:
    long_title = "ü" * 240
    out = Path(fe.write_url_file(str(tmp_path), long_title, "https://example.org/long"))
    assert out.exists()
    assert out.name.lower().endswith(".url")
    assert len(out.name) <= 180


def test_write_url_file_never_overwrites_existing_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    existing = tmp_path / "Target.url"
    existing.write_bytes(b"[InternetShortcut]\r\nURL=https://original.example/\r\n")

    # Simulate TOCTOU race where ensure_unique_path returns an already-existing path once.
    calls = {"count": 0}
    real_unique = fe.ensure_unique_path

    def racing_unique(path: str) -> str:
        calls["count"] += 1
        if calls["count"] == 1:
            return str(existing)
        return real_unique(path)

    monkeypatch.setattr(fe, "ensure_unique_path", racing_unique)
    created = Path(fe.write_url_file(str(tmp_path), "Target", "https://new.example/"))

    assert created != existing
    assert created.name == "Target (2).url"
    assert b"https://original.example/" in existing.read_bytes()
    assert b"https://new.example/" in created.read_bytes()


def test_read_url_file_supports_cp1252_and_guards_ini_sections(tmp_path: Path) -> None:
    cp1252_file = tmp_path / "legacy_cp1252.url"
    cp1252_content = "[InternetShortcut]\r\n; Kommentar äöü\r\nURL=https://example.org/suche?q=Büro\r\n"
    cp1252_file.write_bytes(cp1252_content.encode("cp1252"))
    assert fe.read_url_file(str(cp1252_file)) == "https://example.org/suche?q=Büro"

    wrong_section = tmp_path / "wrong_section.url"
    wrong_section.write_text("[OtherSection]\r\nURL=https://evil.example/\r\n", encoding="utf-8")
    assert fe.read_url_file(str(wrong_section)) is None

    second_section = tmp_path / "second_section.url"
    second_section.write_text(
        "[InternetShortcut]\r\nIconIndex=0\r\n[Tracking]\r\nURL=https://evil.example/\r\n",
        encoding="utf-8",
    )
    assert fe.read_url_file(str(second_section)) is None

    commented = tmp_path / "commented.url"
    commented.write_text(
        "[InternetShortcut]\r\n; URL=https://commented.example/\r\n# URL=https://hash.example/\r\nURL=https://real.example/\r\n",
        encoding="utf-8",
    )
    assert fe.read_url_file(str(commented)) == "https://real.example/"

    case_section = tmp_path / "case_section.url"
    case_section.write_text("[internetshortcut]\r\nurl=https://case.example/ok\r\n", encoding="utf-8")
    assert fe.read_url_file(str(case_section)) == "https://case.example/ok"


def test_export_bookmarks_html_escapes_quotes_and_newlines(tmp_path: Path) -> None:
    root = fe.BookmarkNode("folder", "ROOT")
    folder = fe.BookmarkNode("folder", "Ordner\nmit\r\nUmbruch & 'Test'")
    folder.children.append(
        fe.BookmarkNode("link", "Link <1>\n'Zwei' & \"Drei\"", "https://example.org/p?a=1&b=2")
    )
    root.children.append(folder)

    out_html = tmp_path / "escaped.html"
    fe.export_bookmarks_html(root, str(out_html))
    raw = out_html.read_text(encoding="utf-8")

    assert "&#39;" in raw
    assert "&amp;" in raw
    assert "&lt;1&gt;" in raw
    assert "&quot;Drei&quot;" in raw
    assert "Ordner mit Umbruch" in raw
    for line in raw.splitlines():
        if "<DT><H3>" in line:
            assert "</H3>" in line
        if "<DT><A " in line:
            assert "</A>" in line

    reparsed = fe.parse_bookmarks_html(str(out_html))
    links = list(fe._iter_tree_links(reparsed))
    assert len(links) == 1
    assert links[0][2] == "https://example.org/p?a=1&b=2"


def test_scan_url_folder_skips_symlinks_when_supported(tmp_path: Path) -> None:
    real_dir = tmp_path / "real"
    real_dir.mkdir()
    fe.write_url_file(str(real_dir), "Safe", "https://safe.example/")

    sym_file = real_dir / "Sym.url"
    sym_target = tmp_path / "outside.url"
    sym_target.write_text("[InternetShortcut]\r\nURL=https://outside.example/\r\n", encoding="utf-8")
    try:
        os.symlink(sym_target, sym_file)
    except (OSError, NotImplementedError):
        pytest.skip("Symlink creation requires elevated privileges on this OS")

    tree = fe.scan_url_folder(str(real_dir))
    links = list(fe._iter_tree_links(tree))
    assert [href for _, _, href in links] == ["https://safe.example/"]


# ---------------------- TW-FE-03: Drop-parser & selection ----------------------


@pytest.mark.parametrize(
    ("drop_data", "expected"),
    [
        ("{C:/My Folder/bookmarks.html}", ["C:/My Folder/bookmarks.html"]),
        (
            "{C:/My Folder/a.html} {D:/Other Dir/b.json}",
            ["C:/My Folder/a.html", "D:/Other Dir/b.json"],
        ),
        (
            "C:/simple/a.html {D:/With Spaces/b.html}",
            ["C:/simple/a.html", "D:/With Spaces/b.html"],
        ),
        (
            "{C:/With Spaces/a.html} D:/simple/b.json",
            ["C:/With Spaces/a.html", "D:/simple/b.json"],
        ),
        ("C:/one.html D:/two.json", ["C:/one.html", "D:/two.json"]),
        ("   ", []),
    ],
)
def test_parse_drop_data_handles_mixed_braced_and_plain_paths(
    drop_data: str, expected: list[str]
) -> None:
    dummy = SimpleNamespace()
    assert fe.App._parse_drop_data(dummy, drop_data) == expected


# ---------------------- TW-FE-05: Full E2E CLI matrix ----------------------


def test_e2e_cli_html_to_url_to_html_preserves_hierarchy_and_filters_unsafe(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src_html = tmp_path / "source.html"
    src_html.write_text(
        """<!DOCTYPE NETSCAPE-Bookmark-file-1>
<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">
<DL><p>
  <DT><H3>Technik</H3>
  <DL><p>
    <DT><H3>Python &amp; Tools</H3>
    <DL><p>
      <DT><A HREF="https://docs.python.org/3/">Python 3 Doku</A>
      <DT><A HREF="javascript:alert(1)">XSS</A>
      <DT><A HREF="file:///C:/Windows/win.ini">LocalFile</A>
    </DL><p>
  </DL><p>
  <DT><H3>Alltag</H3>
  <DL><p>
    <DT><A HREF="https://example.org/cafe">Café</A>
  </DL><p>
</DL><p>
""",
        encoding="utf-8",
    )

    assert fe.run_cli(["inspect", "--input", str(src_html), "--json"]) == 0
    insp = json.loads(capsys.readouterr().out)
    assert insp["ok"] is True
    assert insp["folders"] == 3
    assert insp["total_links"] == 4
    assert insp["valid_http_links"] == 2
    assert insp["rejected_unsafe_links"] == 2

    export_dir = tmp_path / "exported_urls"
    assert fe.run_cli(["export", "--input", str(src_html), "--output", str(export_dir), "--json"]) == 0
    exp = json.loads(capsys.readouterr().out)
    assert exp["ok"] is True
    assert exp["created_count"] == 2
    assert exp["skipped_count"] == 2
    assert exp["errors"] == []

    # Verify exported files use single CRLF and no unsafe links were written.
    url_files = sorted(export_dir.rglob("*.url"))
    assert len(url_files) == 2
    for uf in url_files:
        raw = uf.read_bytes()
        assert raw.startswith(b"[InternetShortcut]\r\nURL=https://")
        assert b"\r\r\n" not in raw

    restored = tmp_path / "restored.html"
    assert fe.run_cli(["reverse", "--folder", str(export_dir), "--output", str(restored), "--json"]) == 0
    rev = json.loads(capsys.readouterr().out)
    assert rev["ok"] is True
    assert rev["exported_links"] == 2

    reparsed = fe.parse_bookmarks_html(str(restored))
    restored_links = list(fe._iter_tree_links(reparsed))
    restored_urls = {href for _, _, href in restored_links}
    assert restored_urls == {"https://docs.python.org/3/", "https://example.org/cafe"}
    restored_titles = {title for _, title, _ in restored_links}
    assert restored_titles == {"Python 3 Doku", "Café"}
