"""Visor de la documentación del proyecto (AIDD) para el administrador.

Solo sirve los documentos de la raíz (``ROOT_DOCS``) y los de ``docs/``; nunca código ni configuración.
"""
from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Dict, List, Optional

import markdown
from markdown.extensions.toc import slugify_unicode
from flask import abort, redirect, render_template, url_for

from gtd.common import admin_required
from gtd.config import BASE_DIR
from gtd.core import app

DOCS_ROOT = BASE_DIR
DOCS_DIR = "docs"
ROOT_DOCS = ("README.md", "AGENTS.md", "CHANGELOG.md", "ROADMAP.md", "ISSUELOG.md")
DOC_SUFFIXES = (".md", ".feature", ".txt", ".log")

_MERMAID_RE = re.compile(r'<pre><code class="language-mermaid">(.*?)</code></pre>', re.S)


def _is_doc_path(rel: str) -> bool:
    return rel in ROOT_DOCS or rel == DOCS_DIR or rel.startswith(DOCS_DIR + "/")


def _resolve(rel: str) -> Optional[Path]:
    """Ruta real de ``rel`` si es un documento o una carpeta de ``docs/``; si no, None."""
    rel = rel.strip("/")
    if not rel or ".." in rel.split("/") or not _is_doc_path(rel):
        return None
    root = DOCS_ROOT.resolve()
    path = (root / rel).resolve()
    try:
        path.relative_to(root)
    except ValueError:
        return None
    if path.is_dir():
        return path
    if path.is_file() and path.suffix in DOC_SUFFIXES:
        return path
    return None


def _title(path: Path) -> str:
    if path.suffix == ".md":
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("# "):
                return line[2:].strip()
    return path.name


def _entries(paths) -> List[Dict[str, str]]:
    root = DOCS_ROOT.resolve()
    return [{"path": p.resolve().relative_to(root).as_posix(), "title": _title(p)} for p in paths]


def list_docs(folder: Optional[Path] = None) -> List[Dict[str, str]]:
    """Documentos de la raíz y de ``docs/`` (o solo los de ``folder``), en orden de ruta."""
    if folder is not None:
        return _entries(sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix in DOC_SUFFIXES))
    paths = [DOCS_ROOT / name for name in ROOT_DOCS if (DOCS_ROOT / name).is_file()]
    docs_dir = DOCS_ROOT / DOCS_DIR
    if docs_dir.is_dir():
        paths += sorted(p for p in docs_dir.rglob("*") if p.is_file() and p.suffix in DOC_SUFFIXES)
    return _entries(paths)


def render_doc(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    if path.suffix != ".md":
        return f'<pre class="doc-plain">{html.escape(text)}</pre>'
    body = markdown.markdown(
        text,
        extensions=["tables", "fenced_code", "toc", "sane_lists"],
        extension_configs={"toc": {"slugify": slugify_unicode}},
    )
    return _MERMAID_RE.sub(r'<pre class="mermaid">\1</pre>', body)


@app.route("/admin/docs")
def project_docs():
    if not admin_required():
        return redirect(url_for("admin"))
    return render_template("project_docs.html", title="Documentación del proyecto",
                           docs=list_docs(), current=None, content=None)


@app.route("/admin/docs/<path:doc>")
def project_doc(doc: str):
    if not admin_required():
        return redirect(url_for("admin"))
    path = _resolve(doc)
    if path is None:
        abort(404)
    if path.is_dir():
        return render_template("project_docs.html", title="Documentación del proyecto",
                               docs=list_docs(path), current=doc, content=None)
    return render_template("project_docs.html", title=_title(path),
                           docs=None, current=doc, content=render_doc(path))
