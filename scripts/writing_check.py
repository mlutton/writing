"""Check the private repo's records, for `scripts/writing check`.

Each check is a small function that yields findings. A finding has a stable key of
the form `code:relative-path[:detail]`. The private repo may list known keys in
`settings/check-baseline.txt`; those are reported as known and do not fail the run.
The check only reads, except that `--write-baseline` rewrites the baseline file.
"""

from datetime import date
import json
from pathlib import Path
import re
import subprocess

ARTICLE_STATUSES = ("draft", "published")
TOPIC_STATUSES = ("proposed", "queued", "researching", "researched", "drafting",
                  "published", "rejected")
TOPIC_ORIGINS = ("proposed", "clipped", "idea")
TOPIC_REQUIRED = ("status", "origin", "first_seen")
ENTRY_FIELDS = ("title", "url", "published_date", "series")
BASELINE = Path("settings") / "check-baseline.txt"
BASELINE_HEADER = (
    "# Known findings of `scripts/writing check`, one key per line.\n"
    "# Entries may only be removed, once the problem is fixed. A new problem is never\n"
    "# added here to make the check pass.\n"
)

FOLDER = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9-]+")
SLUG = re.compile(r"[a-z0-9-]+")
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
FIELD = re.compile(r"([A-Za-z0-9_-]+):[ \t]*(.*?)\s*$")
PATH_PREFIXES = ("guides/", "articles/", "personas/", "topics/", "research/", "docs/")
BACKTICKED = re.compile(r"`([^`\s]+)`")
LINKED = re.compile(r"\]\(([^)\s]+)\)")
NOT_A_PATH = re.compile(r"[*<>{}$|\\]|\.\.\.|://")


class Finding:
    def __init__(self, code, path, detail=None, message=""):
        self.code, self.path, self.detail, self.message = code, path, detail, message
        self.key = ":".join(part for part in (code, path, detail) if part is not None)

    def as_dict(self):
        return {"key": self.key, "code": self.code, "message": self.message}


def scalar(value):
    """Read a plain or quoted frontmatter value; never raises."""
    value = value.strip()
    if value.startswith('"'):
        try:
            decoded, _ = json.JSONDecoder().raw_decode(value)
            return str(decoded)
        except ValueError:
            return value.strip('"')
    if value.startswith("'"):
        match = re.match(r"'((?:[^']|'')*)'", value)
        return match[1].replace("''", "'") if match else value.strip("'")
    if value.startswith("#"):
        return ""
    return re.split(r"[ \t]+#", value, maxsplit=1)[0].rstrip()


def read_fields(path):
    """The top-level frontmatter fields as {key: value}, or None without frontmatter."""
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError):
        return None
    if not lines or lines[0].rstrip() != "---":
        return None
    fields = {}
    for line in lines[1:]:
        if line.rstrip() in ("---", "..."):
            return fields
        match = FIELD.fullmatch(line)
        if match and match[1] not in fields:
            fields[match[1]] = scalar(match[2])
    return None


def relative(root, path):
    return path.relative_to(root).as_posix()


def load_articles(private):
    """[(folder, relative path, fields or None)] for every article folder."""
    found = []
    base = private / "articles"
    for item in sorted(base.iterdir()) if base.is_dir() else []:
        article = item / "article.md"
        if FOLDER.fullmatch(item.name) and not item.is_symlink() and article.is_file():
            found.append((item.name, relative(private, article), read_fields(article)))
    return found


def check_article_status(articles):
    for _, path, fields in articles:
        if fields is None:
            yield Finding("article-status", path, "no-frontmatter",
                          "the article has no readable frontmatter")
        elif fields.get("status") not in ARTICLE_STATUSES:
            yield Finding("article-status", path, fields.get("status") or "missing",
                          "the article's status is not one the CLI knows")


def published(articles):
    return [(folder, path, fields) for folder, path, fields in articles
            if fields and fields.get("status") == "published"]


def valid_date(value):
    try:
        return bool(DATE.fullmatch(value or "")) and bool(date.fromisoformat(value))
    except ValueError:
        return False


def check_published_fields(articles):
    for _, path, fields in published(articles):
        if not fields.get("url"):
            yield Finding("published-fields", path, "url", "a published article needs a url")
        if not valid_date(fields.get("published_date")):
            yield Finding("published-fields", path, "published_date",
                          "a published article needs a published_date in YYYY-MM-DD form")


def check_entries(public, private, articles):
    entries = {}
    directory = public / "published"
    for item in sorted(directory.glob("*.md")) if directory.is_dir() else []:
        if item.name != "README.md":
            entries[item.stem] = item
    names = set()
    for folder, path, fields in published(articles):
        names.add(folder)
        entry = entries.get(folder)
        if entry is None:
            yield Finding("entry-missing", path, None,
                          "no published entry in the public repo")
            continue
        entry_fields = read_fields(entry) or {}
        for field in ENTRY_FIELDS:
            if (fields.get(field) or "") != (entry_fields.get(field) or ""):
                yield Finding("entry-mismatch", path, field,
                              f"the article and its published entry differ in {field}")
    for stem, entry in entries.items():
        if stem not in names:
            yield Finding("entry-orphan", relative(public, entry), None,
                          "no published article matches this entry")


def check_series_parts(articles):
    groups = {}
    for folder, path, fields in articles:
        part = (fields or {}).get("series_part")
        series = (fields or {}).get("series")
        if series and part and part != "standalone":
            groups.setdefault((series, part), []).append(
                (fields.get("status") != "published", folder, path))
    for (series, part), members in groups.items():
        # The published article (or the earliest folder) owns the part; the rest repeat it.
        for _, _, path in sorted(members)[1:]:
            yield Finding("series-part-duplicate", path, f"{series}/{part}",
                          "another article in the series already uses this series_part")


def check_topic_links(private, articles):
    for _, path, fields in articles:
        topic = (fields or {}).get("topic")
        if not topic:
            continue
        if not SLUG.fullmatch(topic):
            yield Finding("topic-link", path, "not-a-slug", "topic is not a bare slug")
        elif not (private / "topics" / f"{topic}.md").is_file():
            yield Finding("topic-link", path, "missing", "topic names a note that does not exist")


def check_topic_fields(private):
    base = private / "topics"
    for item in sorted(base.glob("*.md")) if base.is_dir() else []:
        path = relative(private, item)
        fields = read_fields(item)
        if fields is None:
            yield Finding("topic-fields", path, "no-frontmatter", "the topic has no frontmatter")
            continue
        for name in TOPIC_REQUIRED:
            if not fields.get(name):
                yield Finding("topic-fields", path, f"{name}-missing",
                              f"the topic lacks {name}")
        for name, allowed in (("status", TOPIC_STATUSES), ("origin", TOPIC_ORIGINS)):
            if fields.get(name) and fields[name] not in allowed:
                yield Finding("topic-fields", path, f"{name}-value",
                              f"the topic's {name} is outside the CLI's vocabulary")


def check_dead_paths(private):
    base = private / "guides"
    for item in sorted(base.glob("*.md")) if base.is_dir() else []:
        text = item.read_text(encoding="utf-8", errors="replace")
        seen = set()
        for match in (*BACKTICKED.finditer(text), *LINKED.finditer(text)):
            target = re.split(r"#", match[1], maxsplit=1)[0].rstrip(".,:;")
            if (target in seen or not target.startswith(PATH_PREFIXES)
                    or NOT_A_PATH.search(target)):
                continue
            seen.add(target)
            if not (private / target).exists():
                yield Finding("dead-path", relative(private, item), target,
                              "a guide points at a path that does not exist")


def tracked_files(private):
    result = subprocess.run(["git", "ls-files", "-z"], cwd=private, capture_output=True)
    if result.returncode == 0:
        return [private / name.decode() for name in result.stdout.split(b"\0") if name]
    return [p for p in sorted(private.rglob("*"))
            if p.is_file() and ".git" not in p.relative_to(private).parts]


def check_secrets(private, credential):
    for item in tracked_files(private):
        try:
            lines = item.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for number, line in enumerate(lines, 1):
            if credential.search(line):
                yield Finding("secret", relative(private, item), str(number),
                              "a credential-like pattern (the text is not shown)")


def credential_pattern(public):
    """The guard's own credential regex, so the two never drift apart."""
    source = (public / "scripts" / "guard").read_text(encoding="utf-8")
    namespace = {"__name__": "guard"}
    exec(compile(source, "guard", "exec"), namespace)
    return namespace["RULES"]["credential"]


def find_findings(public, private):
    articles = load_articles(private)
    found = [
        *check_article_status(articles),
        *check_published_fields(articles),
        *check_entries(public, private, articles),
        *check_series_parts(articles),
        *check_topic_links(private, articles),
        *check_topic_fields(private),
        *check_dead_paths(private),
        *check_secrets(private, credential_pattern(public)),
    ]
    unique = {}
    for finding in found:
        unique.setdefault(finding.key, finding)
    return sorted(unique.values(), key=lambda f: f.key)


def read_baseline(private):
    try:
        lines = (private / BASELINE).read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    return [line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")]


def write_baseline(private, findings):
    path = private / BASELINE
    comments = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip() and not line.lstrip().startswith("#"):
                break
            comments.append(line)
    header = "\n".join(comments).rstrip("\n") + "\n" if any(c.strip() for c in comments) \
        else BASELINE_HEADER
    path.parent.mkdir(exist_ok=True)
    path.write_text(header + "\n" + "".join(f"{f.key}\n" for f in findings), encoding="utf-8")


def run(public, private, write=False):
    """Return (result dict, exit status, human lines)."""
    findings = find_findings(public, private)
    if write:
        write_baseline(private, findings)
    baseline = set(read_baseline(private))
    new = [f for f in findings if f.key not in baseline]
    known = [f for f in findings if f.key in baseline]
    current = {f.key for f in findings}
    stale = sorted(key for key in baseline if key not in current)
    result = {"ok": not new, "new": [f.as_dict() for f in new],
              "known": [f.as_dict() for f in known], "stale": stale}
    lines = []
    if new:
        lines.append("new:")
        lines += [f"  {f.key}  ({f.message})" for f in new]
    lines += [f"known: {len(known)}", f"stale: {len(stale)}"]
    if stale:
        lines += ["warning: baseline entries that no longer match a finding:"]
        lines += [f"  {key}" for key in stale]
    if write:
        lines.append(f"wrote {BASELINE.as_posix()} with {len(findings)} entries")
    return result, 1 if new else 0, lines
