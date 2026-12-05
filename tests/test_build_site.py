import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_site  # noqa: E402


class MarkdownTranslationTests(unittest.TestCase):
    def test_source_copy_preserves_traditional_chinese(self):
        original = "---\ntitle: 繁體標題\norder: 1\n---\n這是繁體中文內容。\n"
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_root = Path(temporary_directory)
            source_root = temporary_root / "content" / "zh-mo"
            site_root = temporary_root / "site"
            source_page = source_root / "articles" / "example" / "index.md"
            source_page.parent.mkdir(parents=True)
            source_page.write_text(original, encoding="utf-8")

            with (
                patch.object(build_site, "SOURCE_ROOT", source_root),
                patch.object(build_site, "SITE_ROOT", site_root),
            ):
                counts = build_site.copy_site_content()

            generated_source = site_root / "zh-mo" / "articles" / "example" / "index.md"
            self.assertEqual(generated_source.read_text(encoding="utf-8"), original)
            simplified = build_site.translate_markdown(generated_source.read_text(encoding="utf-8"))
            self.assertIn("title: 繁体标题", simplified)
            self.assertIn("这是繁体中文内容。", simplified)
            self.assertEqual(counts, (1, 0))

    def test_converts_prose_and_link_labels_but_preserves_targets(self):
        source = "繁體文字 [繁體連結](../some-file.md) ![繁體圖片](images/overview.png)\n"
        translated = build_site.translate_markdown_body(source)

        self.assertEqual(
            translated,
            "繁体文字 [繁体连结](../some-file.md) ![繁体图片](images/overview.png)\n",
        )

    def test_preserves_fenced_and_inline_code(self):
        source = "繁體敘述 `繁體識別字`\n\n```text\n繁體程式碼\n```\n"
        translated = build_site.translate_markdown_body(source)

        self.assertEqual(translated, "繁体叙述 `繁體識別字`\n\n```text\n繁體程式碼\n```\n")

    def test_translates_frontmatter_text_but_keeps_route_and_order(self):
        source = "---\ntitle: 繁體標題\norder: 2\nlink: ./articles/\n---\n繁體內文\n"
        translated = build_site.translate_markdown(source)
        metadata, body = build_site.split_frontmatter(translated)

        self.assertEqual(metadata["title"], "繁体标题")
        self.assertEqual(metadata["order"], 2)
        self.assertEqual(metadata["link"], "./articles/")
        self.assertIn("繁体内文", body)


if __name__ == "__main__":
    unittest.main()
