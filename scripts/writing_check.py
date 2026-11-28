"""Check the private repo's records, for `scripts/writing check`.

Each check is a small function that yields findings. There are 12 finding codes (see
CODES). A finding has a stable key of the form `code:relative-path[:detail]`. A key
never holds raw frontmatter or file text: a value appears in a key only when it matches
SAFE, and otherwise a fixed token stands in for it. The private repo may list known keys
in `settings/check-baseline.txt`; those are reported as known and do not fail the run.
The check only reads, except that `--write-baseline` rewrites the baseline file.
"""

from datetime import date
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ARTICLE_STATUSES = ("draft", "published")
TOPIC_STATUSES = ("proposed", "queued", "researching", "researched", "drafting",
                  "published", "rejected")
TOPIC_ORIGINS = ("proposed", "clipped", "idea")
TOPIC_REQUIRED = ("status", "origin", "first_seen")
CODES = (
    "article-status", "article-folder", "frontmatter-duplicate-key", "published-fields",
    "entry-missing", "entry-orphan", "entry-mismatch", "series-part-duplicate",
    "topic-link", "topic-fields", "dead-path", "secret",
)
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
# `docs/` is not checked: a guide may cite the public repo's `docs/`, which cannot be told
# apart from a path in this repo.
PATH_PREFIXES = ("guides/", "articles/", "personas/", "topics/", "research/")
LINE_SUFFIX = re.compile(r"(?::[0-9]+){1,2}$")
FENCE = re.compile(r"[ ]{0,3}(`{3,}|~{3,})")
# A value may appear in a finding key only if it matches this: lowercase letters, digits,
# hyphens, underscores, dots and slashes, at most 40 characters.
SAFE = re.compile(r"[a-z0-9][a-z0-9._/-]{0,39}")
NUMBER = re.compile(r"[0-9]+(?:\.[0-9]*)?")
BACKTICKED = re.compile(r"`([^`\s]+)`")
LINKED = re.compile(r"\]\(([^)\s]+)\)")
NOT_A_PATH = re.compile(r"[*<>{}$|\\]|\.\.\.|://")


class Finding:
    def __init__(self, code, path, detail=None, message=""):
        self.code, self.path, self.detail, self.message = code, path, detail, message
        self.key = ":".join(part for part in (code, path, detail) if part is not None)

    def as_dict(self):
        return {"key": self.key, "code": self.code, "message": self.message}


CREDENTIAL = []  # the guard's credential pattern, once find_findings has loaded it


def safe(value, empty="missing"):
    """The value if it is safe to put in a key, else a fixed token."""
    if not value:
        return empty
    if not SAFE.fullmatch(value) or any(p.search(value) for p in CREDENTIAL):
        return "unknown"
    return value


def part_number(value):
    """Series parts that are numbers compare as numbers: 2, "02" and 2.0 are one part."""
    if NUMBER.fullmatch(value):
        number = float(value)
        return str(int(number)) if number == int(number) else value
    return value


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


def read_matter(path):
    """(fields, duplicate key names) of the frontmatter, or (None, []) without it.

    The first value of a repeated key wins, so repeats are reported separately."""
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError):
        return None, []
    if not lines or lines[0].rstrip() != "---":
        return None, []
    fields, duplicates = {}, []
    for line in lines[1:]:
        if line.rstrip() in ("---", "..."):
            return fields, duplicates
        match = FIELD.fullmatch(line)
        if not match:
            continue
        if match[1] in fields:
            if match[1] not in duplicates:
                duplicates.append(match[1])
        else:
            fields[match[1]] = scalar(match[2])
    return None, []


def read_fields(path):
    """The top-level frontmatter fields as {key: value}, or None without frontmatter."""
    return read_matter(path)[0]


def relative(root, path):
    return path.relative_to(root).as_posix()


def load_articles(private):
    """[(folder, relative path, fields or None, duplicate keys)] for every article folder."""
    found = []
    base = private / "articles"
    for item in sorted(base.iterdir()) if base.is_dir() else []:
        article = item / "article.md"
        if FOLDER.fullmatch(item.name) and not item.is_symlink() and article.is_file():
            fields, duplicates = read_matter(article)
            found.append((item.name, relative(private, article), fields, duplicates))
    return found


def check_article_folders(private):
    base = private / "articles"
    for item in sorted(base.iterdir()) if base.is_dir() else []:
        if item.name.startswith(".") or not item.is_dir():
            continue
        if item.is_symlink() or not FOLDER.fullmatch(item.name):
            message = "this folder under articles/ is not a dated article folder"
        elif not (item / "article.md").is_file():
            message = "this article folder has no article.md"
        else:
            continue
        yield Finding("article-folder", relative(private, item), None, message)


def check_duplicate_keys(private, articles):
    """Repeated frontmatter keys in articles and topic notes."""
    seen = [(path, duplicates) for _, path, _, duplicates in articles]
    topics = private / "topics"
    for item in sorted(topics.glob("*.md")) if topics.is_dir() else []:
        seen.append((relative(private, item), read_matter(item)[1]))
    for path, duplicates in seen:
        for name in duplicates:
            yield Finding("frontmatter-duplicate-key", path, safe(name),
                          "a frontmatter key appears twice; the first value wins")


def check_article_status(articles):
    for _, path, fields, _ in articles:
        if fields is None:
            yield Finding("article-status", path, "no-frontmatter",
                          "the article has no readable frontmatter")
        elif fields.get("status") not in ARTICLE_STATUSES:
            yield Finding("article-status", path, safe(fields.get("status")),
                          "the article's status is not one the CLI knows")


def published(articles):
    return [(folder, path, fields) for folder, path, fields, _ in articles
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
    for folder, path, fields, _ in articles:
        part = part_number((fields or {}).get("series_part") or "")
        series = (fields or {}).get("series")
        if series and part and part != "standalone":
            groups.setdefault((series, part), []).append(
                (fields.get("status") != "published", folder, path))
    for (series, part), members in groups.items():
        # The published article (or the earliest folder) owns the part; the rest repeat it.
        for _, _, path in sorted(members)[1:]:
            yield Finding("series-part-duplicate", path, f"{safe(series)}/{safe(part)}",
                          "another article in the series already uses this series_part")


def check_topic_links(private, articles):
    for _, path, fields, _ in articles:
        topic = (fields or {}).get("topic")
        if not topic:
            continue
        if not SLUG.fullmatch(topic):
            yield Finding("topic-link", path, "not-a-slug", "topic is not a bare slug")
        elif not (private / "topics" / f"{topic}.md").is_file():
            yield Finding("topic-link", path, f"missing:{safe(topic)}",
                          "topic names a note that does not exist")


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
                yield Finding("topic-fields", path, f"{name}-value:{safe(fields[name])}",
                              f"the topic's {name} is outside the CLI's vocabulary")


def outside_fences(text):
    """The lines of a guide that are not inside a fenced code block."""
    fence = None
    for line in text.splitlines():
        match = FENCE.match(line)
        if fence is None:
            if match:
                fence = match[1]
                continue
            yield line
        elif match and match[1][0] == fence[0] and len(match[1]) >= len(fence) \
                and not line.strip().strip(fence[0]):
            fence = None


def check_dead_paths(private):
    base = private / "guides"
    for item in sorted(base.rglob("*.md")) if base.is_dir() else []:
        if item.is_symlink() or not item.is_file():
            continue
        text = "\n".join(outside_fences(item.read_text(encoding="utf-8", errors="replace")))
        seen, unsafe = set(), 0
        for match in sorted((*BACKTICKED.finditer(text), *LINKED.finditer(text)),
                            key=lambda m: m.start()):
            target = re.split(r"#", match[1], maxsplit=1)[0].rstrip(".,:;")
            target = LINE_SUFFIX.sub("", target).rstrip(".,:;")
            if (target in seen or not target.startswith(PATH_PREFIXES)
                    or NOT_A_PATH.search(target)):
                continue
            seen.add(target)
            if not (private / target).exists():
                if safe(target) != "unknown":
                    detail = target
                else:
                    unsafe += 1
                    detail = f"unknown-{unsafe}"
                yield Finding("dead-path", relative(private, item), detail,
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
        count = 0
        for number, line in enumerate(lines, 1):
            if credential.search(line):
                count += 1
                # Keyed by occurrence, not line, so the key survives edits above it.
                yield Finding("secret", relative(private, item), str(count),
                              f"a credential-like pattern on line {number} "
                              "(the text is not shown)")


def credential_pattern(public):
    """The guard's own credential regex, so the two never drift apart."""
    source = (public / "scripts" / "guard").read_text(encoding="utf-8")
    namespace = {"__name__": "guard"}
    # The guard is a script, not a module, and holds the one definition of what a credential
    # looks like. Running its source here (with __name__ set so its main block does not run)
    # borrows that pattern instead of copying it. The source is this repo's own file.
    exec(compile(source, "guard", "exec"), namespace)
    return namespace["RULES"]["credential"]


def find_findings(public, private):
    credential = credential_pattern(public)
    CREDENTIAL[:] = [credential]
    articles = load_articles(private)
    found = [
        *check_article_folders(private),
        *check_duplicate_keys(private, articles),
        *check_article_status(articles),
        *check_published_fields(articles),
        *check_entries(public, private, articles),
        *check_series_parts(articles),
        *check_topic_links(private, articles),
        *check_topic_fields(private),
        *check_dead_paths(private),
        *check_secrets(private, credential),
    ]
    unique = {}
    for finding in found:
        unique.setdefault(finding.key, finding)
    return sorted(unique.values(), key=lambda f: f.key)


def baseline_lines(private):
    """The baseline's lines, [] when the file does not exist; a clear error if unreadable."""
    try:
        return (private / BASELINE).read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        return []
    except UnicodeDecodeError:
        raise ValueError(f"{BASELINE.as_posix()} is not valid UTF-8 text") from None
    except OSError as error:
        raise ValueError(f"{BASELINE.as_posix()} cannot be read ({error.strerror})") from None


def is_key_line(line):
    return bool(line.strip()) and not line.lstrip().startswith("#")


def read_baseline(private):
    return [line.strip() for line in baseline_lines(private) if is_key_line(line)]


def write_baseline(private, findings):
    """Replace the key lines of the baseline; every comment and blank line stays in place.

    A key that still matches a finding stays where it is, a stale key is dropped, and new
    keys are appended at the end. A new file gets a short comment header. The write is
    atomic. Returns (added keys, removed keys)."""
    path = private / BASELINE
    existing = baseline_lines(private)
    current = {f.key for f in findings}
    kept, lines, removed = set(), [], []
    for line in existing:
        if not is_key_line(line):
            lines.append(line)
        elif line.strip() in current and line.strip() not in kept:
            kept.add(line.strip())
            lines.append(line.strip())
        elif line.strip() not in current:
            removed.append(line.strip())
    added = [f.key for f in findings if f.key not in kept]
    if not path.exists():
        lines = BASELINE_HEADER.splitlines() + [""]
    lines += added
    path.parent.mkdir(exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=".check-baseline-")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write("".join(f"{line}\n" for line in lines))
        os.chmod(temporary, path.stat().st_mode & 0o777 if path.exists() else 0o644)
        os.replace(temporary, path)
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise
    return added, sorted(set(removed))


def run(public, private, write=False):
    """Return (result dict, exit status, human lines)."""
    findings = find_findings(public, private)
    wrote = None
    if write:
        baseline_lines(private)  # an unreadable baseline stops the run before any write
        added, removed = write_baseline(private, findings)
        wrote = {"file": BASELINE.as_posix(), "entries": len(findings),
                 "added": added, "removed": removed}
    baseline = set(read_baseline(private))
    new = [f for f in findings if f.key not in baseline]
    known = [f for f in findings if f.key in baseline]
    current = {f.key for f in findings}
    stale = sorted(key for key in baseline if key not in current)
    result = {"ok": not new, "new": [f.as_dict() for f in new],
              "known": [f.as_dict() for f in known], "stale": stale}
    if wrote:
        result["wrote"] = wrote
    lines = []
    if new:
        lines.append("new:")
        lines += [f"  {f.key}  ({f.message})" for f in new]
    lines += [f"known: {len(known)}", f"stale: {len(stale)}"]
    if stale:
        lines += ["warning: baseline entries that no longer match a finding:"]
        lines += [f"  {key}" for key in stale]
    if wrote:
        lines.append(f"wrote {wrote['file']} with {wrote['entries']} entries "
                     f"({len(wrote['removed'])} removed)")
        lines.append(f"added: {len(wrote['added'])}")
        lines += [f"  {key}" for key in wrote["added"]]
    return result, 1 if new else 0, lines
