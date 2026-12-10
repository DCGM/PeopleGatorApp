"""Build the GitHub wiki from the repository's Markdown.

`SIDEBAR.md` in this directory is the wiki's table of contents (published as
`_Sidebar`). Every Markdown file it links becomes a wiki page named after the
link text; `HOME.md` becomes the wiki's front page, `Home`. Relative links are
rewritten for the wiki: links to published files become page links, images in
this directory are copied, and anything else points at the file on GitHub.
Broken files and anchors fail.

    python3 docs/wiki/publish.py check          # validate only
    python3 docs/wiki/publish.py build <dir>    # write the wiki into <dir>
"""
from __future__ import annotations

import os
import re
import shutil
import sys
import tempfile
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote

WIKI = Path(__file__).resolve().parent
ROOT = WIKI.parents[1]
REPOSITORY = os.environ.get("GITHUB_REPOSITORY", "DCGM/PeopleGatorApp")
BRANCH = "main"
FENCE = re.compile(r"^\s{0,3}(```|~~~)")
CODE_SPAN = re.compile(r"(`+)(?:.+?)\1")
LINK = re.compile(r"(!?)\[((?:[^\[\]]|\[[^\]]*\])*)\]\((<[^>]*>|[^)\s]+)((?:\s+\"[^\"]*\")?)\)")
HTML_TARGET = re.compile(r"""\b(src|href)=(["'])([^"']+)\2""")
HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$")
EXPLICIT_ANCHOR = re.compile(r"""<a\s+(?:id|name)=["']([^"']+)["']""")


class WikiError(Exception):
    pass


def page_name(title: str) -> str:
    """Wiki file name for a sidebar title: ASCII words joined by hyphens."""
    ascii_title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    name = re.sub(r"[^A-Za-z0-9]+", "-", ascii_title).strip("-")
    if not name:
        raise WikiError(f"sidebar title {title!r} gives an empty page name")
    return name


def slug(heading: str) -> str:
    """GitHub's heading anchor: lower case, punctuation dropped, spaces to hyphens."""
    text = re.sub(r"<[^>]+>", "", heading)
    text = LINK.sub(lambda match: match.group(2), text).replace("`", "")
    text = re.sub(r"[^\w\- ]", "", text.lower())
    return text.replace(" ", "-")


def outside_code(text: str):
    """Yield (line, in_code) so links inside fenced code are left alone."""
    fence = None
    for line in text.splitlines(keepends=True):
        match = FENCE.match(line)
        if match and (fence is None or match.group(1) == fence):
            fence = None if fence else match.group(1)
            yield line, True
        else:
            yield line, fence is not None


def anchors(path: Path) -> set[str]:
    found: set[str] = set()
    seen: dict[str, int] = {}
    for line, in_code in outside_code(path.read_text(encoding="utf-8")):
        if in_code:
            continue
        found.update(EXPLICIT_ANCHOR.findall(line))
        match = HEADING.match(line)
        if match:
            base = slug(match.group(1))
            count = seen.get(base, 0)
            seen[base] = count + 1
            found.add(base if count == 0 else f"{base}-{count}")
    return found


@dataclass
class Wiki:
    pages: dict[Path, str] = field(default_factory=dict)  # source -> page name
    assets: set[Path] = field(default_factory=set)
    errors: list[str] = field(default_factory=list)
    _anchors: dict[Path, set[str]] = field(default_factory=dict)

    @classmethod
    def load(cls) -> "Wiki":
        wiki = cls()
        wiki.pages[WIKI / "HOME.md"] = "Home"
        sidebar = WIKI / "SIDEBAR.md"
        for line, in_code in outside_code(sidebar.read_text(encoding="utf-8")):
            for match in [] if in_code else LINK.finditer(line):
                target = match.group(3).strip("<>").split("#")[0]
                if match.group(1) or "://" in target or not target.endswith(".md"):
                    continue
                source = (sidebar.parent / unquote(target)).resolve()
                name = page_name(match.group(2))
                if not source.is_file():
                    wiki.errors.append(f"SIDEBAR.md: {target} does not exist")
                elif wiki.pages.setdefault(source, name) != name:
                    wiki.errors.append(f"SIDEBAR.md: {target} is listed under two titles")
        names = list(wiki.pages.values())
        for name in {name for name in names if names.count(name) > 1}:
            wiki.errors.append(f"SIDEBAR.md: page name {name} is used by more than one file")
        return wiki

    def anchors_of(self, path: Path) -> set[str]:
        if path not in self._anchors:
            self._anchors[path] = anchors(path)
        return self._anchors[path]

    def rewrite_target(self, source: Path, target: str, image: bool) -> str:
        bracketed = target.startswith("<")
        raw = target.strip("<>")
        if re.match(r"^[a-z][a-z0-9+.-]*:", raw, re.I) or raw.startswith("//"):
            return target
        path_part, _, anchor = raw.partition("#")
        path_part = path_part.split("?")[0]
        label = source.relative_to(ROOT).as_posix()
        resolved = source if not path_part else (
            (ROOT / unquote(path_part).lstrip("/")) if path_part.startswith("/")
            else (source.parent / unquote(path_part))).resolve()
        try:
            relative = resolved.relative_to(ROOT).as_posix()
        except ValueError:
            self.errors.append(f"{label}: {raw} leaves the repository")
            return target
        if not resolved.exists():
            self.errors.append(f"{label}: {raw} does not exist")
            return target
        if anchor and resolved.suffix == ".md" and anchor not in self.anchors_of(resolved):
            self.errors.append(f"{label}: {raw} has no anchor #{anchor}")
        suffix = f"#{anchor}" if anchor else ""
        if not path_part:
            return target  # an anchor on the same page
        if resolved in self.pages:
            result = self.pages[resolved] + suffix
        elif resolved.is_file() and resolved.is_relative_to(WIKI) and resolved.suffix != ".md":
            self.assets.add(resolved)
            result = resolved.relative_to(WIKI).as_posix() + suffix
        else:
            kind = "raw" if image else ("tree" if resolved.is_dir() else "blob")
            result = f"https://github.com/{REPOSITORY}/{kind}/{BRANCH}/{relative}{suffix}"
        return f"<{result}>" if bracketed else result

    def render(self, source: Path) -> str:
        def link(match: re.Match) -> str:
            target = self.rewrite_target(source, match.group(3), image=bool(match.group(1)))
            return f"{match.group(1)}[{match.group(2)}]({target}{match.group(4)})"

        def html(match: re.Match) -> str:
            image = match.group(1) == "src"
            target = self.rewrite_target(source, match.group(3), image=image)
            return f"{match.group(1)}={match.group(2)}{target}{match.group(2)}"

        out = []
        for line, in_code in outside_code(source.read_text(encoding="utf-8")):
            if in_code:
                out.append(line)
                continue
            # Rewrite only between inline code spans.
            pieces, last = [], 0
            for span in CODE_SPAN.finditer(line):
                pieces.append(HTML_TARGET.sub(html, LINK.sub(link, line[last:span.start()])))
                pieces.append(span.group(0))
                last = span.end()
            pieces.append(HTML_TARGET.sub(html, LINK.sub(link, line[last:])))
            out.append("".join(pieces))
        text = "".join(out).rstrip() + "\n"
        if source.parent != WIKI:
            relative = source.relative_to(ROOT).as_posix()
            text += (f"\n---\n\n<sub>Source: [{relative}](https://github.com/{REPOSITORY}/blob/{BRANCH}/{relative}) — "
                     "edit it in the repository; the wiki is regenerated from `main`.</sub>\n")
        return text

    def build(self, out: Path) -> None:
        outputs = {name + ".md": self.render(source) for source, name in self.pages.items()}
        outputs["_Sidebar.md"] = self.render(WIKI / "SIDEBAR.md")  # the name GitHub wikis require
        if self.errors:
            raise WikiError("\n".join(sorted(set(self.errors))))
        out.mkdir(parents=True, exist_ok=True)
        for name, text in outputs.items():
            (out / name).write_text(text, encoding="utf-8")
        for asset in sorted(self.assets):
            destination = out / asset.relative_to(WIKI)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(asset, destination)


def main(argv: list[str]) -> int:
    if argv[:1] == ["check"] and len(argv) == 1:
        target = None
    elif argv[:1] == ["build"] and len(argv) == 2:
        target = Path(argv[1])
    else:
        print((__doc__ or "").strip(), file=sys.stderr)
        return 2
    try:
        wiki = Wiki.load()
        if target is None:
            with tempfile.TemporaryDirectory() as scratch:
                wiki.build(Path(scratch))
        else:
            wiki.build(target)
    except WikiError as error:
        print(f"wiki: {error}", file=sys.stderr)
        return 1
    print(f"wiki: {len(wiki.pages)} pages, {len(wiki.assets)} images")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
