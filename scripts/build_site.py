#!/usr/bin/env python3
"""Build the Traditional Chinese source into a bilingual VitePress site."""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any

import yaml
from opencc import OpenCC


ROOT = Path(__file__).resolve().parents[1]
CONTENT_ROOT = ROOT / "content"
SOURCE_ROOT = CONTENT_ROOT / "zh-mo"
SITE_ROOT = ROOT / "site"
OPENCC = OpenCC("t2s")

FENCE_START = re.compile(r"^ {0,3}(`{3,}|~{3,})")
INLINE_CODE = re.compile(r"(`+)(?!`)(.+?)(?<!`)\1(?!`)")
HTML_OR_AUTOLINK = re.compile(r"<[^>\n]+>")
URL = re.compile(r"https?://[^\s<>]+")
LANGUAGE_SWITCH = re.compile(r"^\s*\[.*\]\(readme\.md\).*\[.*\]\(readme_cn\.md\)\s*$", re.IGNORECASE)
UNTRANSLATED_KEYS = {"base", "href", "id", "link", "path", "permalink", "slug", "src", "url"}


def split_frontmatter(text: str) -> tuple[dict[str, Any] | None, str]:
    if not text.startswith("---\n"):
        return None, text

    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError("Unclosed YAML frontmatter")

    metadata = yaml.safe_load(text[4:end]) or {}
    if not isinstance(metadata, dict):
        raise ValueError("YAML frontmatter must be a mapping")
    return metadata, text[end + 5 :]


def serialize_frontmatter(metadata: dict[str, Any], body: str) -> str:
    frontmatter = yaml.safe_dump(
        metadata,
        allow_unicode=True,
        default_flow_style=False,
        sort_keys=False,
    ).rstrip()
    return f"---\n{frontmatter}\n---\n{body}"


def translate_metadata(value: Any, key: str | None = None) -> Any:
    if key and key.lower() in UNTRANSLATED_KEYS:
        return value
    if isinstance(value, dict):
        return {item_key: translate_metadata(item_value, str(item_key)) for item_key, item_value in value.items()}
    if isinstance(value, list):
        return [translate_metadata(item) for item in value]
    if isinstance(value, str):
        return OPENCC.convert(value)
    return value


def protected_spans(line: str) -> list[tuple[int, int]]:
    spans = [(match.start(), match.end()) for match in INLINE_CODE.finditer(line)]
    spans.extend((match.start(), match.end()) for match in HTML_OR_AUTOLINK.finditer(line))
    spans.extend((match.start(), match.end()) for match in URL.finditer(line))

    # Protect Markdown destinations, including nested parentheses in URLs or file names.
    cursor = 0
    while True:
        marker = line.find("](", cursor)
        if marker == -1:
            break
        start = marker + 1
        index = start + 1
        depth = 1
        escaped = False
        while index < len(line) and depth:
            char = line[index]
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
            index += 1
        if depth == 0:
            spans.append((start, index))
        cursor = max(index, marker + 2)

    return spans


def translate_prose_line(line: str) -> str:
    spans = sorted(protected_spans(line))
    if not spans:
        return OPENCC.convert(line)

    translated: list[str] = []
    cursor = 0
    for start, end in spans:
        if start < cursor:
            continue
        translated.append(OPENCC.convert(line[cursor:start]))
        translated.append(line[start:end])
        cursor = end
    translated.append(OPENCC.convert(line[cursor:]))
    return "".join(translated)


def translate_markdown_body(body: str) -> str:
    translated: list[str] = []
    fence_char: str | None = None
    fence_length = 0

    for line in body.splitlines(keepends=True):
        fence_match = FENCE_START.match(line)
        if fence_char is None and fence_match:
            marker = fence_match.group(1)
            fence_char, fence_length = marker[0], len(marker)
            translated.append(line)
            continue

        if fence_char is not None:
            translated.append(line)
            closing = re.match(r"^ {0,3}(`+|~+)[ \t]*$", line.rstrip("\r\n"))
            if closing and closing.group(1)[0] == fence_char and len(closing.group(1)) >= fence_length:
                fence_char, fence_length = None, 0
            continue

        # Four-space/tab-indented blocks are Markdown code blocks too.
        if line.startswith("    ") or line.startswith("\t"):
            translated.append(line)
        else:
            translated.append(translate_prose_line(line))

    if fence_char is not None:
        raise ValueError("Unclosed fenced code block")
    return "".join(translated)


def translate_markdown(text: str) -> str:
    had_trailing_newline = text.endswith(("\n", "\r"))
    text = "\n".join(line for line in text.splitlines() if not LANGUAGE_SWITCH.match(line))
    if had_trailing_newline:
        text += "\n"
    metadata, body = split_frontmatter(text)
    if metadata is not None:
        metadata = translate_metadata(metadata)
        return serialize_frontmatter(metadata, translate_markdown_body(body))
    return translate_markdown_body(body)


def validate_page(page: Path) -> tuple[dict[str, Any], str]:
    text = page.read_text(encoding="utf-8")
    metadata, body = split_frontmatter(text)
    if metadata is None or not isinstance(metadata.get("title"), str):
        raise ValueError(f"{page.relative_to(ROOT)} must define a string `title` in frontmatter")
    if not isinstance(metadata.get("order"), int):
        raise ValueError(f"{page.relative_to(ROOT)} must define an integer `order` in frontmatter")
    return metadata, body


def make_category_index(content_root: Path, category: str, title: str) -> str:
    category_root = content_root / category
    pages: list[tuple[int, str, str]] = []
    for folder in category_root.iterdir():
        page = folder / "index.md"
        if not folder.is_dir() or not page.is_file():
            continue
        metadata, _ = validate_page(page)
        pages.append((metadata["order"], str(metadata["title"]), folder.name))

    pages.sort(key=lambda page: page[0])
    if not pages:
        raise ValueError(f"No pages found under {category_root.relative_to(ROOT)}")

    metadata = {"title": title}
    items = [f"# {title}", "", f"共 {len(pages)} 篇內容。", ""]
    items.extend(f"- [{page_title}](./{slug}/)" for _, page_title, slug in pages)
    return serialize_frontmatter(metadata, "\n".join(items) + "\n")


def clean_generated_site() -> None:
    resolved_root = SITE_ROOT.resolve()
    if resolved_root.parent != ROOT.resolve() or resolved_root.name != "site":
        raise RuntimeError(f"Refusing to clean unexpected output path: {resolved_root}")
    SITE_ROOT.mkdir(parents=True, exist_ok=True)
    for child in SITE_ROOT.iterdir():
        if child.name == ".vitepress":
            continue
        if child.is_dir() and not child.is_symlink():
            shutil.rmtree(child)
        else:
            child.unlink()


def copy_site_content() -> tuple[int, int]:
    markdown_count = 0
    asset_count = 0
    traditional_locale = SITE_ROOT / "zh-mo"
    for source in SOURCE_ROOT.rglob("*"):
        if not source.is_file() or ".vitepress" in source.relative_to(SOURCE_ROOT).parts:
            continue
        relative = source.relative_to(SOURCE_ROOT)
        destination_root = SITE_ROOT if relative.parts and relative.parts[0] == "public" else traditional_locale
        destination = destination_root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if source.suffix.lower() == ".md":
            # This is the Traditional Chinese locale. OpenCC creates the Simplified default locale.
            shutil.copy2(source, destination)
            markdown_count += 1
        else:
            shutil.copy2(source, destination)
            asset_count += 1
    return markdown_count, asset_count


def copy_manual_locales() -> tuple[int, int]:
    markdown_count = 0
    asset_count = 0
    category_labels = {
        "en": {"articles": "Articles", "tools": "Tools"},
    }
    for locale_root in sorted(CONTENT_ROOT.iterdir()):
        if not locale_root.is_dir() or locale_root.name.lower() in {"zh-mo", "zh-cn"}:
            continue
        destination_root = SITE_ROOT / locale_root.name
        for source in locale_root.rglob("*"):
            if not source.is_file():
                continue
            relative = source.relative_to(locale_root)
            destination = destination_root / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            if source.suffix.lower() == ".md":
                shutil.copy2(source, destination)
                markdown_count += 1
            else:
                shutil.copy2(source, destination)
                asset_count += 1

        labels = category_labels.get(locale_root.name.lower(), {"articles": "Articles", "tools": "Tools"})
        for category in ("articles", "tools"):
            category_index = destination_root / category / "index.md"
            category_index.parent.mkdir(parents=True, exist_ok=True)
            category_index.write_text(
                make_category_index(locale_root, category, labels[category]),
                encoding="utf-8",
                newline="\n",
            )
            markdown_count += 1
    return markdown_count, asset_count


def generate_simplified_locale() -> tuple[int, int]:
    markdown_count = 0
    asset_count = 0
    traditional_locale = SITE_ROOT / "zh-mo"
    for source in sorted(traditional_locale.rglob("*")):
        if not source.is_file() or ".vitepress" in source.relative_to(traditional_locale).parts:
            continue
        relative = source.relative_to(traditional_locale)
        if relative.parts and relative.parts[0] == "public":
            # VitePress publishes root-level public assets for every locale.
            continue
        destination = SITE_ROOT / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if source.suffix.lower() == ".md":
            destination.write_text(translate_markdown(source.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
            markdown_count += 1
        else:
            shutil.copy2(source, destination)
            asset_count += 1
    return markdown_count, asset_count


def main() -> None:
    if not SOURCE_ROOT.is_dir():
        raise SystemExit(f"Missing Traditional Chinese source directory: {SOURCE_ROOT}")

    clean_generated_site()
    source_markdown, source_assets = copy_site_content()
    traditional_locale = SITE_ROOT / "zh-mo"
    for category, title in (("articles", "文章"), ("tools", "工具")):
        index_path = traditional_locale / category / "index.md"
        index_path.parent.mkdir(parents=True, exist_ok=True)
        index_path.write_text(make_category_index(SOURCE_ROOT, category, title), encoding="utf-8", newline="\n")
    translated_markdown, translated_assets = generate_simplified_locale()
    manual_markdown, manual_assets = copy_manual_locales()

    print(
        f"Built Traditional Chinese locale ({source_markdown} Markdown files, {source_assets} assets) "
        f"and OpenCC Simplified Chinese default locale ({translated_markdown} Markdown files, {translated_assets} assets); "
        f"copied additional locales ({manual_markdown} Markdown files, {manual_assets} assets)."
    )


if __name__ == "__main__":
    main()
