"""Visor de la documentación del proyecto (AIDD) en Admin."""
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from werkzeug.exceptions import NotFound

import app as application
from tests.support import patch_all
from gtd.config import BASE_DIR
from gtd.views import admin as admin_views
from gtd.views import project_docs


class ProjectDocsViewTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        root = Path(self.directory.name)
        (root / "docs" / "product" / "features").mkdir(parents=True)
        (root / "gtd").mkdir()
        (root / "README.md").write_text("# Raíz\n\nVer [Brief](docs/product/product.brief.md).\n", encoding="utf-8")
        (root / "docs" / "product" / "product.brief.md").write_text(
            "# Brief\n\n## Alcance\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n"
            "```mermaid\nflowchart LR\n  A --> B\n```\n",
            encoding="utf-8",
        )
        (root / "docs" / "product" / "features" / "F0001.inbox.feature").write_text(
            "Feature: Inbox <b>\n", encoding="utf-8")
        (root / "gtd" / "db.py").write_text("SECRET = 1\n", encoding="utf-8")
        (root / "notas.md").write_text("# Fuera de la lista\n", encoding="utf-8")
        patcher = patch.object(project_docs, "DOCS_ROOT", root)
        patcher.start()
        self.addCleanup(patcher.stop)

    def call(self, view, *args, admin=True):
        captured = {}

        def fake_render(template, **ctx):
            captured["template"] = template
            captured.update(ctx)
            return "ok"

        with application.app.test_request_context("/admin/docs"), \
             patch_all("admin_required", return_value=admin), \
             patch.object(project_docs, "render_template", side_effect=fake_render):
            result = view(*args)
        return result, captured

    def test_requires_admin(self):
        result, captured = self.call(project_docs.project_docs, admin=False)
        self.assertEqual(result.status_code, 302)
        self.assertTrue(result.location.endswith("/admin"))
        self.assertEqual(captured, {})

    def test_index_lists_only_documentation_files(self):
        _, ctx = self.call(project_docs.project_docs)
        paths = [d["path"] for d in ctx["docs"]]
        self.assertIn("README.md", paths)
        self.assertIn("docs/product/product.brief.md", paths)
        self.assertIn("docs/product/features/F0001.inbox.feature", paths)
        self.assertNotIn("gtd/db.py", paths)
        self.assertNotIn("notas.md", paths)

    def test_markdown_is_rendered_with_tables_anchors_and_mermaid(self):
        _, ctx = self.call(project_docs.project_doc, "docs/product/product.brief.md")
        html = ctx["content"]
        self.assertIn("<h1", html)
        self.assertIn('id="alcance"', html)
        self.assertIn("<table>", html)
        self.assertIn('<pre class="mermaid">', html)
        self.assertIn("A --&gt; B", html)

    def test_plain_files_are_escaped_in_pre(self):
        _, ctx = self.call(project_docs.project_doc, "docs/product/features/F0001.inbox.feature")
        self.assertIn("<pre", ctx["content"])
        self.assertIn("Inbox &lt;b&gt;", ctx["content"])

    def test_directory_shows_listing(self):
        _, ctx = self.call(project_docs.project_doc, "docs/product/features/")
        self.assertEqual([d["path"] for d in ctx["docs"]], ["docs/product/features/F0001.inbox.feature"])

    def test_files_outside_the_whitelist_are_not_found(self):
        for path in ("gtd/db.py", "notas.md", "../etc/passwd", "docs/../gtd/db.py", "docs/nada.md"):
            with self.subTest(path=path), self.assertRaises(NotFound):
                self.call(project_docs.project_doc, path)


class AdminPanelTests(unittest.TestCase):
    def test_admin_has_docs_panel(self):
        self.assertIn("docs", admin_views.ADMIN_PANEL_KEYS)
        template = (BASE_DIR / "templates" / "admin.html").read_text(encoding="utf-8")
        self.assertIn('data-admin-panel="docs"', template)
        self.assertIn("url_for('project_docs')", template)


LINK_RE = re.compile(r"\]\(([^)\s]+)\)")


class RepositoryDocsTests(unittest.TestCase):
    """Los documentos AIDD existen y sus enlaces relativos llevan a algún sitio."""

    REQUIRED = (
        "README.md", "AGENTS.md", "CHANGELOG.md", "ROADMAP.md", "ISSUELOG.md",
        "docs/product/product.brief.md",
        "docs/programming/programming.blueprint.md",
        "docs/process/process.playbook.md",
        "docs/process/session.notes.txt",
    )

    def test_foundation_documents_exist(self):
        for rel in self.REQUIRED:
            with self.subTest(doc=rel):
                self.assertTrue((BASE_DIR / rel).is_file())

    def test_relative_links_resolve(self):
        files = [BASE_DIR / p for p in project_docs.ROOT_DOCS if (BASE_DIR / p).is_file()]
        files += sorted((BASE_DIR / "docs").rglob("*.md"))
        for path in files:
            for target in LINK_RE.findall(path.read_text(encoding="utf-8")):
                if target.startswith(("http://", "https://", "#", "mailto:")):
                    continue
                file_part = target.split("#", 1)[0]
                with self.subTest(doc=str(path.relative_to(BASE_DIR)), link=target):
                    self.assertTrue((path.parent / file_part).exists())


if __name__ == "__main__":
    unittest.main()
