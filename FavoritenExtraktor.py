"""
FavExtract (FavoritenExtraktor) - Offline bookmark extraction and conversion tool.

Parses Netscape-style HTML bookmark exports (Chrome/Edge) and Firefox JSON
bookmark files. Supports selective export as Windows .url shortcut files,
clipboard URL lists, and reverse conversion (.url folder -> HTML) via GUI,
headless CLI, and importable Python API.
"""

import argparse
from html.parser import HTMLParser
import json
import os
import re
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from urllib.parse import urlsplit

__version__ = "1.0.0"

# Optionaler Import für Drag & Drop
try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    HAS_DND = True
except ImportError:
    HAS_DND = False
    DND_FILES = None
    TkinterDnD = None

# ---------------------- Datenstruktur & Parser ----------------------


class BookmarkNode:
    """Tree node representing either a bookmark folder or a single bookmark link."""

    def __init__(self, type_, title, href=None):
        """Initialize a bookmark node.

        Args:
            type_: Node type string, either 'folder' or 'link'.
            title: Display title of the node.
            href: URL string for link nodes; None for folders.
        """
        if type_ not in ("folder", "link"):
            raise ValueError(f"Unsupported bookmark node type: {type_}")
        self.type = type_            # 'folder' or 'link'
        self.title = title or ''
        self.href = href
        self.children = []


class NetscapeBookmarkParser(HTMLParser):
    """HTML parser for Netscape bookmark format (Chrome/Edge export).

    Recognizes <H3> tags as folders and <A HREF="..."> as links.
    Folder nesting is tracked via <DL>...</DL> elements.
    """

    def __init__(self):
        """Initialize the parser with an empty ROOT folder node."""
        super().__init__()
        self.root = BookmarkNode('folder', 'ROOT')
        self.stack = [self.root]
        self.in_h3 = False
        self.in_a = False
        self.current_folder_title = ''
        self.current_link = None

    def handle_starttag(self, tag, attrs):
        """Process an opening HTML tag, tracking H3 folders and A links.

        Args:
            tag: Tag name string (lowercased by caller).
            attrs: List of (name, value) attribute tuples.
        """
        tag = tag.lower()
        if tag == 'h3':
            self.in_h3 = True
            self.current_folder_title = ''
        elif tag == 'a':
            href = None
            for k, v in attrs:
                if k.lower() == 'href':
                    href = v
                    break
            self.current_link = BookmarkNode('link', '', href)
            self.in_a = True

    def handle_data(self, data):
        """Accumulate text content into the current folder title or link title.

        Args:
            data: Raw text content string from the HTML parser.
        """
        text = data.strip()
        if not text:
            return
        if self.in_h3:
            if self.current_folder_title:
                self.current_folder_title += ' ' + text
            else:
                self.current_folder_title = text
        elif self.in_a and self.current_link is not None:
            if self.current_link.title:
                self.current_link.title += ' ' + text
            else:
                self.current_link.title = text

    def handle_endtag(self, tag):
        """Finalize the current folder or link node on closing tag.

        Args:
            tag: Closing tag name string.
        """
        tag = tag.lower()
        if tag == 'h3':
            title = (self.current_folder_title or '').strip()
            node = BookmarkNode('folder', title)
            self.stack[-1].children.append(node)
            self.stack.append(node)
            self.in_h3 = False
            self.current_folder_title = ''
        elif tag == 'a':
            if self.current_link:
                if not self.current_link.title:
                    self.current_link.title = self.current_link.href or 'Unbenannt'
                self.stack[-1].children.append(self.current_link)
            self.current_link = None
            self.in_a = False
        elif tag == 'dl':
            if len(self.stack) > 1:
                self.stack.pop()


def parse_firefox_json(path):
    """Parse a Firefox bookmark JSON export into a BookmarkNode tree.

    Args:
        path: Path to the Firefox bookmarks JSON file.

    Returns:
        Root BookmarkNode of the parsed bookmark tree.

    Raises:
        ValueError: If the JSON root value is not a JSON object.
    """
    with open(path, 'r', encoding='utf-8-sig') as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("Firefox bookmarks JSON root must be a JSON object.")
    root = _firefox_node_to_bookmark(data)
    if root is None:
        return BookmarkNode('folder', 'ROOT')
    return root


def _firefox_node_to_bookmark(node):
    """Recursively convert a Firefox JSON node dict to a BookmarkNode.

    Args:
        node: Dict from a Firefox bookmarks JSON file.

    Returns:
        Corresponding BookmarkNode, or None for invalid entries, separators, and place: URIs.
    """
    if not isinstance(node, dict):
        return None

    title = node.get('title')
    title = title if isinstance(title, str) else ''
    node_type = node.get('type')
    node_type = node_type if isinstance(node_type, str) else ''
    uri = node.get('uri')
    uri = uri if isinstance(uri, str) else ''

    # Skip separators explicitly even if unexpected fields are present.
    if node_type == 'text/x-moz-place-separator':
        return None

    # Firefox types: text/x-moz-place-container (folder), text/x-moz-place (link)
    if node_type == 'text/x-moz-place-container' or 'children' in node:
        bm = BookmarkNode('folder', title or 'Ordner')
        children = node.get('children')
        if isinstance(children, list):
            for child in children:
                child_bm = _firefox_node_to_bookmark(child)
                if child_bm is not None:
                    bm.children.append(child_bm)
        return bm
    if uri:
        if uri.strip().lower().startswith('place:'):
            return None
        return BookmarkNode('link', title or uri, uri)
    return None


def detect_bookmark_format(path):
    """Detect whether a file is a Firefox JSON or Netscape HTML bookmark export.

    Args:
        path: Path to the bookmark file.

    Returns:
        'json', 'html', or None if the format cannot be determined.
    """
    try:
        with open(path, 'rb') as f:
            head = f.read(64)
        if head.startswith(b'\xef\xbb\xbf'):
            head = head[3:]
        head = head.lstrip()
        if head.startswith(b'{') or head.startswith(b'['):
            return 'json'
        return 'html'
    except Exception:
        return None


def parse_bookmarks_auto(path):
    """Auto-detect bookmark file format and parse it into a BookmarkNode tree.

    Args:
        path: Path to the bookmark file (HTML or Firefox JSON).

    Returns:
        Root BookmarkNode of the parsed bookmark tree.
    """
    fmt = detect_bookmark_format(path)
    if fmt == 'json':
        return parse_firefox_json(path)
    return parse_bookmarks_html(path)


def parse_bookmarks_html(path):
    """Parse a Netscape-format HTML bookmark file into a BookmarkNode tree.

    Tries multiple encodings (utf-8-sig, utf-8, cp1252, latin-1) for compatibility.

    Args:
        path: Path to the HTML bookmark file.

    Returns:
        Root BookmarkNode of the parsed bookmark tree.

    Raises:
        Exception: If the file cannot be read with any supported encoding.
    """
    encodings = ['utf-8-sig', 'utf-8', 'cp1252', 'latin-1']
    content = None
    last_err = None
    for enc in encodings:
        try:
            with open(path, 'r', encoding=enc, errors='strict') as f:
                content = f.read()
            break
        except Exception as e:
            last_err = e
    if content is None:
        raise last_err or RuntimeError("Datei konnte nicht gelesen werden.")

    parser = NetscapeBookmarkParser()
    parser.feed(content)
    return parser.root


# ---------------------- Hilfsfunktionen & URL-Schutz ----------------------

INVALID_CHARS = r'<>:"/\\|?*'
WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{index}" for index in range(1, 10)),
    *(f"LPT{index}" for index in range(1, 10)),
}


def normalize_http_url(href):
    """Return a single-line http(s) URL, or None for unsafe shortcut targets.

    Rejects empty strings, control-character / CRLF line-injection payloads,
    and non-HTTP(S) schemes such as javascript:, file:, or data:.
    """
    text = str(href or "").strip()
    if not text or "\r" in text or "\n" in text:
        return None

    parsed = urlsplit(text)
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        return None
    return text


def sanitize_filename(name, replacement='_', max_len=180):
    """Remove characters illegal in Windows filenames, guard reserved names, and enforce max length."""
    safe_name = (name or "").strip().rstrip('. ')
    safe_name = re.sub(rf"[{re.escape(INVALID_CHARS)}\x00-\x1f]", replacement, safe_name)
    safe_name = re.sub(r"\s+", " ", safe_name).strip()
    if not safe_name:
        safe_name = 'Unbenannt'

    base, ext = os.path.splitext(safe_name)
    if base.upper() in WINDOWS_RESERVED_NAMES:
        safe_name = f"{base}_{ext}"
        base, ext = os.path.splitext(safe_name)

    if len(safe_name) > max_len:
        if len(ext) > 10:
            ext = ext[:10]
        keep = max(max_len - len(ext), 1)
        base = base[:keep]
        safe_name = base + ext
    return safe_name.rstrip('. ') or 'Unbenannt'


def read_url_file(path):
    """Read a Windows Internet Shortcut (.url) file and return a validated HTTP(S) URL.

    Tries utf-8-sig, utf-8, cp1252, and latin-1 encodings. Only accepts URL= entries
    inside an [InternetShortcut] INI section (case-insensitive) and ignores comments.
    """
    content = None
    for enc in ('utf-8-sig', 'utf-8', 'cp1252', 'latin-1'):
        try:
            with open(path, 'r', encoding=enc, errors='strict') as f:
                content = f.read()
            break
        except UnicodeDecodeError:
            continue
        except OSError:
            return None
    if content is None:
        return None

    in_shortcut_section = False
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line or line.startswith((';', '#')):
            continue
        if line.startswith('[') and line.endswith(']'):
            section = line[1:-1].strip().lower()
            in_shortcut_section = section == 'internetshortcut'
            continue
        if in_shortcut_section and line.upper().startswith('URL='):
            return normalize_http_url(line[4:])
    return None


def scan_url_folder(folder_path):
    """Recursively scan a directory for .url shortcut files and build a BookmarkNode tree."""
    root = BookmarkNode('folder', os.path.basename(os.path.abspath(folder_path)) or str(folder_path))
    for entry in sorted(os.scandir(folder_path), key=lambda e: e.name.lower()):
        if entry.is_symlink():
            continue
        if entry.is_dir():
            child = scan_url_folder(entry.path)
            if child.children:
                root.children.append(child)
        elif entry.is_file() and entry.name.lower().endswith('.url'):
            url = read_url_file(entry.path)
            if url:
                title = os.path.splitext(entry.name)[0]
                root.children.append(BookmarkNode('link', title, url))
    return root


def export_bookmarks_html(node, out_path):
    """Export a BookmarkNode tree to a Netscape-format HTML bookmark file."""
    lines = [
        '<!DOCTYPE NETSCAPE-Bookmark-file-1>',
        '<!-- This is an automatically generated file. -->',
        '<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">',
        '<TITLE>Bookmarks</TITLE>',
        '<H1>Bookmarks</H1>',
        '<DL><p>'
    ]
    _export_node(node, lines, indent=1)
    lines.append('</DL><p>')
    parent = os.path.dirname(os.path.abspath(out_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


def _export_node(node, lines, indent):
    """Recursively write BookmarkNode children as HTML DT/H3/A lines."""
    prefix = '    ' * indent
    for child in node.children:
        if child.type == 'folder':
            lines.append(f'{prefix}<DT><H3>{_escape_html(child.title)}</H3>')
            lines.append(f'{prefix}<DL><p>')
            _export_node(child, lines, indent + 1)
            lines.append(f'{prefix}</DL><p>')
        elif child.type == 'link':
            safe_href = normalize_http_url(child.href)
            if safe_href:
                lines.append(f'{prefix}<DT><A HREF="{_escape_html(safe_href)}">{_escape_html(child.title)}</A>')


def _escape_html(text):
    """Escape special HTML characters and collapse CR/LF so output stays single-line."""
    collapsed = re.sub(r'[\r\n]+', ' ', text or '')
    return (
        collapsed.replace('&', '&amp;')
        .replace('<', '&lt;')
        .replace('>', '&gt;')
        .replace('"', '&quot;')
        .replace("'", '&#39;')
    )


def ensure_unique_path(path):
    """Return a non-conflicting file path by appending ' (N)' if needed."""
    if not os.path.exists(path):
        return path
    base, ext = os.path.splitext(path)
    i = 2
    while True:
        candidate = f"{base} ({i}){ext}"
        if not os.path.exists(candidate):
            return candidate
        i += 1


def write_url_file(folder_path, title, href):
    """Write a safe Windows Internet Shortcut (.url) file to a directory without overwriting.

    Rejects empty or unsafe URLs (non-http(s) or containing CR/LF) via normalize_http_url.
    Enforces a maximum filename length of 180 characters including the '.url' extension
    and opens the file exclusively ('x') to avoid TOCTOU overwrites.
    """
    safe_href = normalize_http_url(href)
    if not safe_href:
        return None
    os.makedirs(folder_path, exist_ok=True)
    raw_name = (title or "").strip()
    if raw_name.lower().endswith('.url'):
        filename = sanitize_filename(raw_name, max_len=180)
    else:
        filename = sanitize_filename(raw_name, max_len=176) + '.url'
    base_path = os.path.join(folder_path, filename)
    content = "[InternetShortcut]\nURL=" + safe_href + "\n"
    while True:
        full_path = ensure_unique_path(base_path)
        try:
            with open(full_path, 'x', encoding='utf-8', newline='\r\n') as f:
                f.write(content)
            return full_path
        except FileExistsError:
            # Another writer created full_path between check and open; advance suffix.
            stem, ext = os.path.splitext(full_path)
            m = re.match(r"^(.*) \((\d+)\)$", stem)
            if m:
                base_path = f"{m.group(1)} ({int(m.group(2)) + 1}){ext}"
            else:
                base_path = f"{stem} (2){ext}"


def _iter_tree_links(node, folder_parts=()):
    """Yield (folder_parts, title, href) tuples recursively from a BookmarkNode."""
    for child in node.children:
        if child.type == 'folder':
            next_parts = folder_parts + ((child.title,) if child.title and child.title != 'ROOT' else ())
            yield from _iter_tree_links(child, next_parts)
        elif child.type == 'link':
            yield (list(folder_parts), child.title or child.href or 'Unbenannt', child.href)


def export_tree_to_url_folder(root_node, dest_dir):
    """Export all valid http(s) links from a BookmarkNode tree into Windows .url files."""
    created = []
    skipped = 0
    errors = []
    for folder_parts, title, href in _iter_tree_links(root_node):
        safe_href = normalize_http_url(href)
        if not safe_href:
            skipped += 1
            continue
        safe_parts = [sanitize_filename(p) for p in folder_parts if p and p != 'ROOT']
        target_dir = os.path.join(dest_dir, *safe_parts) if safe_parts else dest_dir
        try:
            out_path = write_url_file(target_dir, title, safe_href)
        except OSError as e:
            skipped += 1
            if len(errors) < 5:
                errors.append(f"{title}: {e}")
            continue
        if out_path:
            created.append(out_path)
        else:
            skipped += 1
    return {"created": created, "skipped": skipped, "errors": errors}


# ---------------------- GUI-Anwendung ----------------------

if HAS_DND:
    BaseApp = TkinterDnD.Tk
else:
    BaseApp = tk.Tk


class App(BaseApp):
    """Main tkinter application window for FavExtract."""

    def __init__(self):
        """Initialize the application window, state variables, and UI."""
        super().__init__()
        self.title("FavExtract – Lesezeichen-Exporter (.html → .url & Clipboard)")
        self.geometry("1000x600")

        self._set_app_icon()

        self.root_node = None
        self.item_node = {}
        self.link_selected = {}

        self.separator_map = {
            "Zeilenwechsel": "\n",
            "Komma": ",",
            "Semikolon": ";",
            "Leerzeichen": " "
        }

        self._build_ui()
        self._setup_drag_drop()

    def _set_app_icon(self):
        """Set the window icon from available png/ico asset files."""
        app_dir = os.path.dirname(os.path.abspath(__file__))
        ico_candidates = [
            os.path.join(app_dir, "FavExtract.ico"),
            os.path.join(app_dir, "icon.ico"),
            os.path.join(app_dir, "assets", "icon.ico"),
            os.path.join(app_dir, "favicon.ico"),
        ]
        for ico in ico_candidates:
            if os.path.exists(ico):
                try:
                    self.iconbitmap(ico)
                    break
                except Exception:
                    pass
        png_candidates = [
            os.path.join(app_dir, "FavExtract.png"),
            os.path.join(app_dir, "icon.png"),
            os.path.join(app_dir, "assets", "icon.png"),
            os.path.join(app_dir, "assets", "icon-512.png"),
        ]
        for png in png_candidates:
            if os.path.exists(png):
                try:
                    icon_img = tk.PhotoImage(file=png)
                    self.iconphoto(True, icon_img)
                    self._icon_img_ref = icon_img
                    break
                except Exception:
                    pass

    def _setup_drag_drop(self):
        """Enable drag-and-drop file support if tkinterdnd2 is available."""
        if not HAS_DND:
            return
        self.drop_target_register(DND_FILES)
        self.dnd_bind('<<Drop>>', self._on_drop)

    def _on_drop(self, event):
        """Handle a drag-and-drop file drop event."""
        files = self._parse_drop_data(event.data)
        if not files:
            return

        html_file = None
        for f in files:
            if f.lower().endswith(('.html', '.htm', '.json')):
                html_file = f
                break

        if html_file:
            self._load_bookmark_file(html_file)
        else:
            messagebox.showwarning(
                "Falsches Format",
                "Bitte eine Lesezeichen-Datei (HTML oder JSON) hierher ziehen."
            )

    def _parse_drop_data(self, data):
        """Parse tkinterdnd2 drop data string into a list of file paths."""
        if not data:
            return []
        return [
            braced if braced else plain
            for braced, plain in re.findall(r'\{([^}]+)\}|(\S+)', data)
        ]

    def _load_bookmark_file(self, path):
        """Load a bookmark file and populate the Treeview widget."""
        try:
            self.root_node = parse_bookmarks_auto(path)
        except Exception as e:
            messagebox.showerror(
                "Fehler beim Laden",
                f"Die Datei konnte nicht gelesen/geparst werden.\n\n{e}"
            )
            return

        for item in self.tree.get_children():
            self.tree.delete(item)
        self.item_node.clear()
        self.link_selected.clear()

        for child in self.root_node.children:
            self._insert_node('', child)

        self.refresh_display()
        self.title(f"FavExtract – {os.path.basename(path)}")

    def _build_ui(self):
        """Build all toolbar buttons, Treeview, and status bar widgets."""
        top = ttk.Frame(self)
        top.pack(side=tk.TOP, fill=tk.X, padx=8, pady=8)

        left_frame = ttk.Frame(top)
        left_frame.pack(side=tk.LEFT)

        self.btn_open = ttk.Button(left_frame, text="HTML öffnen…", command=self.open_html)
        self.btn_open.pack(side=tk.LEFT, padx=(0, 8))

        self.btn_select_all = ttk.Button(left_frame, text="Alles", command=self.select_all, width=6)
        self.btn_select_all.pack(side=tk.LEFT, padx=(0, 4))

        self.btn_select_none = ttk.Button(left_frame, text="Nichts", command=self.select_none, width=6)
        self.btn_select_none.pack(side=tk.LEFT, padx=(0, 8))

        ttk.Separator(top, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=8)

        mid_frame = ttk.Frame(top)
        mid_frame.pack(side=tk.LEFT)

        self.btn_copy = ttk.Button(mid_frame, text="Als .url Dateien speichern…", command=self.save_as_files)
        self.btn_copy.pack(side=tk.LEFT)

        self.btn_reverse = ttk.Button(mid_frame, text=".url → HTML", command=self.reverse_convert)
        self.btn_reverse.pack(side=tk.LEFT, padx=(8, 0))

        ttk.Separator(top, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=8)

        right_frame = ttk.Frame(top)
        right_frame.pack(side=tk.LEFT)

        ttk.Label(right_frame, text="Trennzeichen:").pack(side=tk.LEFT, padx=(0, 4))

        self.sep_var = tk.StringVar(value="Zeilenwechsel")
        self.combo_sep = ttk.Combobox(
            right_frame,
            textvariable=self.sep_var,
            values=list(self.separator_map.keys()),
            state="readonly",
            width=12
        )
        self.combo_sep.pack(side=tk.LEFT, padx=(0, 8))

        self.btn_clipboard = ttk.Button(right_frame, text="URLs kopieren", command=self.copy_to_clipboard)
        self.btn_clipboard.pack(side=tk.LEFT)

        columns = ('auswahl', 'typ')
        self.tree = ttk.Treeview(self, columns=columns, show='tree headings', selectmode='browse')
        self.tree.heading('#0', text='Name')
        self.tree.column('#0', width=550, anchor='w')
        self.tree.heading('auswahl', text='Auswahl')
        self.tree.column('auswahl', width=80, anchor='center')
        self.tree.heading('typ', text='Typ')
        self.tree.column('typ', width=80, anchor='center')

        self.tree.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        ysb = ttk.Scrollbar(self.tree, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscroll=ysb.set)
        ysb.pack(side='right', fill='y')

        self.tree.bind('<Double-1>', self.on_toggle_request)
        self.tree.bind('<space>', self.on_toggle_request)

        hint_text = "Tipp: Ordner doppelklicken, um ganze Ordner ein-/auszuwählen."
        if HAS_DND:
            hint_text += " HTML-Dateien können auch per Drag & Drop geöffnet werden."
        info = ttk.Label(self, text=hint_text)
        info.pack(side=tk.BOTTOM, fill=tk.X, padx=8, pady=(0, 8))

    # ---------------------- Laden & Baumaufbau ----------------------

    def open_html(self):
        """Prompt the user to select a bookmark file and load it."""
        path = filedialog.askopenfilename(
            title="Lesezeichen-Datei auswählen (HTML oder Firefox JSON)",
            filetypes=[
                ("Lesezeichen-Dateien", "*.html;*.htm;*.json"),
                ("HTML-Dateien", "*.html;*.htm"),
                ("JSON-Dateien (Firefox)", "*.json"),
                ("Alle Dateien", "*.*")
            ]
        )
        if not path:
            return
        self._load_bookmark_file(path)

    def _insert_node(self, parent_item, node: BookmarkNode):
        """Recursively insert a BookmarkNode and its children into the Treeview."""
        typ = 'Ordner' if node.type == 'folder' else 'Link'
        item_id = self.tree.insert(
            parent_item, 'end',
            text=node.title or (node.href or 'Unbenannt'),
            values=('', typ),
            open=False
        )
        self.item_node[item_id] = node
        if node.type == 'link':
            self.link_selected[item_id] = False
        for ch in node.children:
            self._insert_node(item_id, ch)

    # ---------------------- Auswahl-Logik ----------------------

    def on_toggle_request(self, event=None):
        """Toggle selection state of the focused Treeview item on double-click or space."""
        item = self.tree.focus()
        if not item:
            return
        node = self.item_node.get(item)
        if not node:
            return
        if node.type == 'link':
            self.link_selected[item] = not self.link_selected.get(item, False)
        else:
            state = self._folder_state(item)
            target_checked = state != 'checked'
            self._set_descendants(item, target_checked)
        self.refresh_display()

    def _set_descendants(self, item, checked: bool):
        """Recursively set the selection state of an item and all its descendants."""
        node = self.item_node[item]
        if node.type == 'link':
            self.link_selected[item] = checked
            return
        for ch in self.tree.get_children(item):
            self._set_descendants(ch, checked)

    def _item_state(self, item) -> str:
        """Return the selection state of a Treeview item."""
        node = self.item_node[item]
        if node.type == 'link':
            return 'checked' if self.link_selected.get(item, False) else 'unchecked'
        return self._folder_state(item)

    def _folder_state(self, item) -> str:
        """Compute the aggregate selection state of a folder item."""
        children = self.tree.get_children(item)
        if not children:
            return 'unchecked'
        states = [self._item_state(ch) for ch in children]
        if all(s == 'checked' for s in states):
            return 'checked'
        if all(s == 'unchecked' for s in states):
            return 'unchecked'
        return 'mixed'

    def select_all(self):
        """Mark all link items as selected and refresh the display."""
        for item in self.item_node.keys():
            if self.item_node[item].type == 'link':
                self.link_selected[item] = True
        self.refresh_display()

    def select_none(self):
        """Mark all link items as deselected and refresh the display."""
        for item in self.item_node.keys():
            if self.item_node[item].type == 'link':
                self.link_selected[item] = False
        self.refresh_display()

    def refresh_display(self):
        """Update the 'auswahl' column in the Treeview to reflect current selection states."""
        for item in self.item_node.keys():
            state = self._item_state(item)
            mark = '✔' if state == 'checked' else ('◧' if state == 'mixed' else '')
            current = self.tree.set(item, 'auswahl')
            if current != mark:
                self.tree.set(item, 'auswahl', mark)

    # ---------------------- Sammeln der Daten ----------------------

    def _collect_selected_links(self):
        """Collect all selected link nodes from the Treeview."""
        results = []
        for item in self.tree.get_children(''):
            self._collect_rec(item, [], results)
        return results

    def _collect_rec(self, item, folder_path_parts, results):
        """Recursively collect selected link nodes into results."""
        node = self.item_node[item]
        if node.type == 'folder':
            next_parts = folder_path_parts + [node.title] if node.title else folder_path_parts
            for ch in self.tree.get_children(item):
                self._collect_rec(ch, next_parts, results)
        else:
            if self.link_selected.get(item, False):
                results.append((folder_path_parts, node.title or node.href or 'Unbenannt', node.href))

    # ---------------------- Export: Dateien ----------------------

    def save_as_files(self):
        """Export selected bookmarks as .url shortcut files to a chosen directory."""
        if not self.root_node:
            messagebox.showwarning("Keine Daten", "Bitte zuerst eine Lesezeichen-Datei öffnen.")
            return
        dest = filedialog.askdirectory(title="Zielordner auswählen")
        if not dest:
            return

        items = self._collect_selected_links()
        if not items:
            messagebox.showinfo("Keine Auswahl", "Es sind keine Links ausgewählt.")
            return

        created = []
        skipped = 0
        errors = []
        for folder_parts, title, href in items:
            safe_href = normalize_http_url(href)
            if not safe_href:
                skipped += 1
                continue
            safe_parts = [sanitize_filename(p) for p in folder_parts if p and p != 'ROOT']
            target_dir = os.path.join(dest, *safe_parts) if safe_parts else dest
            try:
                path = write_url_file(target_dir, title, safe_href)
            except OSError as e:
                skipped += 1
                if len(errors) < 5:
                    errors.append(f"{title}: {e}")
                continue
            if path:
                created.append(path)
            else:
                skipped += 1

        msg = f"{len(created)} .url-Datei(en) erstellt."
        if skipped:
            msg += f"\n{skipped} Element(e) übersprungen (unsichere/fehlende URL, Pfadfehler o. ä.)."
        if errors:
            msg += "\n\nFehler (Auszug):\n" + "\n".join(errors)
        messagebox.showinfo("Fertig", msg)

    # ---------------------- Export: Zwischenablage ----------------------

    def copy_to_clipboard(self):
        """Copy selected bookmark URLs to the clipboard using the chosen separator."""
        if not self.root_node:
            messagebox.showwarning("Keine Daten", "Bitte zuerst eine Lesezeichen-Datei öffnen.")
            return

        items = self._collect_selected_links()
        if not items:
            messagebox.showinfo("Keine Auswahl", "Es sind keine Links ausgewählt.")
            return

        urls = [u for u in (normalize_http_url(href) for _, _, href in items) if u]
        if not urls:
            messagebox.showinfo("Keine sicheren URLs", "Keine gültigen http(s)-Links ausgewählt.")
            return
        sep_name = self.sep_var.get()
        separator = self.separator_map.get(sep_name, "\n")
        final_text = separator.join(urls)

        self.clipboard_clear()
        self.clipboard_append(final_text)
        self.update()

        messagebox.showinfo("Kopiert", f"{len(urls)} Links wurden in die Zwischenablage kopiert.")

    # ---------------------- Reverse: .url -> HTML ----------------------

    def reverse_convert(self):
        """Convert a folder of .url shortcut files back into a Netscape HTML bookmark file."""
        src = filedialog.askdirectory(title="Ordner mit .url-Dateien auswählen")
        if not src:
            return

        tree = scan_url_folder(src)
        link_count = self._count_links(tree)
        if link_count == 0:
            messagebox.showinfo("Keine .url-Dateien", "Im ausgewählten Ordner wurden keine gültigen .url-Dateien gefunden.")
            return

        out_path = filedialog.asksaveasfilename(
            title="HTML-Lesezeichen speichern unter",
            defaultextension=".html",
            filetypes=[("HTML-Dateien", "*.html"), ("Alle Dateien", "*.*")],
            initialfile="bookmarks.html"
        )
        if not out_path:
            return

        try:
            export_bookmarks_html(tree, out_path)
            messagebox.showinfo("Fertig", f"{link_count} Lesezeichen als HTML exportiert.\n\n{out_path}")
        except Exception as e:
            messagebox.showerror("Fehler", f"Export fehlgeschlagen:\n{e}")

    @staticmethod
    def _count_links(node):
        """Count the total number of link nodes in a BookmarkNode tree."""
        count = 0
        for child in node.children:
            if child.type == 'link':
                count += 1
            elif child.type == 'folder':
                count += App._count_links(child)
        return count


# ---------------------- Headless CLI (P-022) ----------------------

def _ensure_utf8_cli_streams():
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def build_cli_parser():
    """Build the headless CLI parser for human and LLM automation workflows."""
    parser = argparse.ArgumentParser(
        prog="favextract",
        description="FavExtract — Lokaler Lesezeichen-Konverter (Netscape HTML / Firefox JSON <-> Windows .url).",
    )
    parser.add_argument("--version", action="version", version=f"FavExtract {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    insp = subparsers.add_parser("inspect", help="Lesezeichen-Export (HTML oder Firefox JSON) prüfen")
    insp.add_argument("--input", required=True, help="Pfad zur HTML- oder JSON-Lesezeichendatei")
    insp.add_argument("--json", action="store_true", help="Strukturierte JSON-Ausgabe")

    exp = subparsers.add_parser("export", help="HTML/JSON-Lesezeichen als Windows .url-Ordnerbaum exportieren")
    exp.add_argument("--input", required=True, help="Pfad zur HTML- oder JSON-Lesezeichendatei")
    exp.add_argument("--output", required=True, help="Zielverzeichnis für erzeugte .url-Dateien")
    exp.add_argument("--json", action="store_true", help="Strukturierte JSON-Ausgabe")

    rev = subparsers.add_parser("reverse", help="Einen .url-Ordnerbaum zurück in Netscape-Bookmark-HTML wandeln")
    rev.add_argument("--folder", required=True, help="Quellordner mit .url-Dateien")
    rev.add_argument("--output", required=True, help="Pfad zur erzeugten HTML-Datei")
    rev.add_argument("--json", action="store_true", help="Strukturierte JSON-Ausgabe")

    return parser


def _emit_cli_payload(payload, as_json, human_lines, is_error=False):
    if as_json:
        print(json.dumps(payload, ensure_ascii=False))
        return
    stream = sys.stderr if is_error else sys.stdout
    for line in human_lines:
        print(line, file=stream)


def _count_folders(node):
    return sum(1 + _count_folders(c) for c in node.children if c.type == "folder")


def run_cli(argv):
    """Execute the headless CLI and return an integer exit code."""
    _ensure_utf8_cli_streams()
    parser = build_cli_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2

    if args.command in ("inspect", "export"):
        src = args.input.strip().strip('"')
        if not src or os.path.islink(src) or not os.path.isfile(src):
            msg = f"Lesezeichen-Datei nicht gefunden oder ungültig: {src}"
            _emit_cli_payload({"ok": False, "version": __version__, "command": args.command, "error": msg}, args.json, [f"Fehler: {msg}"], is_error=True)
            return 1
        fmt = detect_bookmark_format(src)
        try:
            tree = parse_bookmarks_auto(src)
        except Exception as e:
            msg = f"Datei konnte nicht geparst werden: {e}"
            _emit_cli_payload({"ok": False, "version": __version__, "command": args.command, "error": msg}, args.json, [f"Fehler: {msg}"], is_error=True)
            return 1

        all_links = list(_iter_tree_links(tree))
        valid_links = [item for item in all_links if normalize_http_url(item[2])]
        folder_count = _count_folders(tree)

        if args.command == "inspect":
            payload = {
                "ok": True,
                "version": __version__,
                "command": "inspect",
                "format": fmt,
                "folders": folder_count,
                "total_links": len(all_links),
                "valid_http_links": len(valid_links),
                "rejected_unsafe_links": len(all_links) - len(valid_links),
            }
            lines = [f"Format={fmt}, Ordner={folder_count}, Links={len(valid_links)}/{len(all_links)} gültig"]
            _emit_cli_payload(payload, args.json, lines)
            return 0

        dest = args.output.strip().strip('"')
        if not dest or os.path.islink(dest):
            msg = f"Ungültiges Zielverzeichnis: {dest}"
            _emit_cli_payload({"ok": False, "version": __version__, "command": "export", "error": msg}, args.json, [f"Fehler: {msg}"], is_error=True)
            return 1
        res = export_tree_to_url_folder(tree, dest)
        ok = len(res["errors"]) == 0
        payload = {
            "ok": ok,
            "version": __version__,
            "command": "export",
            "output_dir": dest,
            "created_count": len(res["created"]),
            "skipped_count": res["skipped"],
            "errors": res["errors"],
        }
        lines = [f"Export: {len(res['created'])} .url-Datei(en) erstellt, {res['skipped']} übersprungen."]
        _emit_cli_payload(payload, args.json, lines, is_error=not ok)
        return 0 if ok else 1

    # command == "reverse"
    folder = args.folder.strip().strip('"')
    if not folder or os.path.islink(folder) or not os.path.isdir(folder):
        msg = f"Quellordner nicht gefunden oder ungültig: {folder}"
        _emit_cli_payload({"ok": False, "version": __version__, "command": "reverse", "error": msg}, args.json, [f"Fehler: {msg}"], is_error=True)
        return 1
    out_file = args.output.strip().strip('"')
    if not out_file or os.path.islink(out_file) or os.path.isdir(out_file):
        msg = f"Ungültiger Ausgabepfad: {out_file}"
        _emit_cli_payload({"ok": False, "version": __version__, "command": "reverse", "error": msg}, args.json, [f"Fehler: {msg}"], is_error=True)
        return 1

    tree = scan_url_folder(folder)
    link_count = App._count_links(tree)
    if link_count == 0:
        msg = "Keine gültigen .url-Dateien im Ordner gefunden."
        _emit_cli_payload({"ok": False, "version": __version__, "command": "reverse", "folder": folder, "links": 0, "error": msg}, args.json, [msg], is_error=True)
        return 1
    try:
        export_bookmarks_html(tree, out_file)
    except OSError as e:
        msg = f"HTML-Export fehlgeschlagen: {e}"
        _emit_cli_payload({"ok": False, "version": __version__, "command": "reverse", "error": msg}, args.json, [f"Fehler: {msg}"], is_error=True)
        return 1

    payload = {
        "ok": True,
        "version": __version__,
        "command": "reverse",
        "folder": folder,
        "output_path": out_file,
        "exported_links": link_count,
    }
    _emit_cli_payload(payload, args.json, [f"HTML-Export: {link_count} Lesezeichen -> {out_file}"])
    return 0


def main(argv=None):
    """Entry point: run headless CLI if arguments are supplied, else launch Tkinter GUI."""
    args_list = list(sys.argv[1:] if argv is None else argv)
    if args_list:
        return run_cli(args_list)

    try:
        if sys.platform.startswith('win'):
            from ctypes import windll
            windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    app = App()
    app.mainloop()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
