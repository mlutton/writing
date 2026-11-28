"""Check the private repo's records, for `scripts/writing check`.

Each check is a small function that yields findings. There are 13 finding codes (see
CODES): article-status, article-folder, frontmatter-duplicate-key, published-fields,
entry-missing, entry-orphan, entry-mismatch, series-part-duplicate, topic-link,
topic-fields, dead-path, secret, check-error. A finding has a stable key of the form
`code:relative-path[:detail]`. No key, message or JSON field ever holds a value taken
from a file: where a key must tell values apart it carries `v-` and the first 10 hex
characters of the value's SHA-256. The relative path of the file, a fixed field name, a
short normalised part number and the `secret` occurrence count may stay readable. A
check that fails unexpectedly on one file becomes a `check-error` finding for that file
and the run goes on. The private repo may list known keys in
`settings/check-baseline.txt`; those are reported as known and do not fail the run. The
check only reads, except that `--write-baseline` rewrites the baseline file.
"""

from datetime import date
import hashlib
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
    "topic-link", "topic-fields", "dead-path", "secret", "check-error",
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
LISTED_FENCE = re.compile(r"[ \t]*(`{3,}|~{3,})")
LIST_ITEM = re.compile(r"[ ]{0,3}(?:[-*+]|[0-9]{1,9}[.)])[ \t]")
NUMBER = re.compile(r"([0-9]+)(?:\.([0-9]*))?")
# A part number up to this many digits stays readable in a key; longer ones use a digest.
READABLE_DIGITS = 6
BACKTICKED = re.compile(r"`([^`\s]+)`")
LINKED = re.compile(r"\]\(([^)\s]+)\)")
NOT_A_PATH = re.compile(r"[*<>{}$|\\]|\.\.\.|://")


class Finding:
    """One problem. The code must be in CODES, so an unknown code fails at once."""

    def __init__(self, code, path, detail=None, message=""):
        assert code in CODES, f"unknown finding code {code!r}"
        self.code, self.path, self.detail, self.message = code, path, detail, message
        self.key = ":".join(part for part in (code, path, detail) if part is not None)

    def as_dict(self):
        return {"key": self.key, "code": self.code, "message": self.message}


def digest(value):
    """What a key holds in place of a value taken from a file: `v-` and 10 hex characters."""
    return "v-" + hashlib.sha256(value.encode("utf-8", "replace")).hexdigest()[:10]


def shown(value, empty="missing"):
    """A value as a key detail: the digest, or a fixed token when there is no value."""
    return digest(value) if value else empty


def part_number(value):
    """Numeric series parts in normal form, compared without floats: 2, "02", 2.0 and 2.50
    are the parts 2, 2, 2 and 2.5. Anything else (nan, inf, 1e5, words) stays as written."""
    match = NUMBER.fullmatch(value)
    if not match:
        return value
    fraction = (match[2] or "").rstrip("0")
    return (match[1].lstrip("0") or "0") + (f".{fraction}" if fraction else "")


def part_detail(part):
    """The key form of a part: a short normalised number as is, anything else a digest."""
    if NUMBER.fullmatch(part) and len(part.replace(".", "")) <= READABLE_DIGITS:
        return part
    return digest(part)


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


def listing(base, pattern=None):
    """The sorted entries of a folder; [] when it does not exist."""
    if not base.is_dir():
        return []
    return sorted(base.glob(pattern) if pattern else base.iterdir())


def check_article_folder(private, item):
    if item.name.startswith("."):
        return
    if item.is_symlink() or not item.is_dir():
        # A dangling symlink is not a directory either; report it instead of skipping it.
        if not item.is_symlink():
            return
        message = "this entry under articles/ is not a dated article folder"
    elif not FOLDER.fullmatch(item.name):
        message = "this folder under articles/ is not a dated article folder"
    elif not (item / "article.md").is_file():
        message = "this article folder has no article.md"
    else:
        return
    yield Finding("article-folder", relative(private, item), None, message)


def check_duplicate_keys(path, duplicates):
    """Repeated frontmatter keys in an article or topic note."""
    for name in duplicates:
        yield Finding("frontmatter-duplicate-key", path, shown(name),
                      "a frontmatter key appears twice (value not shown); "
                      "the first value wins")


def check_article_status(path, fields):
    if fields is None:
        yield Finding("article-status", path, "no-frontmatter",
                      "the article has no readable frontmatter")
    elif fields.get("status") not in ARTICLE_STATUSES:
        yield Finding("article-status", path, shown(fields.get("status")),
                      "the status field of this article is not one the CLI knows "
                      "(value not shown)")


def valid_date(value):
    try:
        return bool(DATE.fullmatch(value or "")) and bool(date.fromisoformat(value))
    except ValueError:
        return False


def check_published_fields(path, fields):
    if not fields or fields.get("status") != "published":
        return
    if not fields.get("url"):
        yield Finding("published-fields", path, "url", "a published article needs a url")
    if not valid_date(fields.get("published_date")):
        yield Finding("published-fields", path, "published_date",
                      "a published article needs a published_date in YYYY-MM-DD form")


def check_entry(entries, folder, path, fields):
    if not fields or fields.get("status") != "published":
        return
    entry = entries.get(folder)
    if entry is None:
        yield Finding("entry-missing", path, None, "no published entry in the public repo")
        return
    entry_fields = read_fields(entry) or {}
    for field in ENTRY_FIELDS:
        if (fields.get(field) or "") != (entry_fields.get(field) or ""):
            yield Finding("entry-mismatch", path, field,
                          f"the article and its published entry differ in {field}")


def published_entries(public):
    entries = {}
    for item in listing(public / "published", "*.md"):
        if item.name != "README.md":
            entries[item.stem] = item
    return entries


def check_orphan(public, entry, names):
    if entry.stem not in names:
        yield Finding("entry-orphan", relative(public, entry), None,
                      "no published article matches this entry")


def series_member(path, folder, fields):
    """((series, part), sort key) of an article that belongs to a numbered series."""
    part = part_number((fields or {}).get("series_part") or "")
    series = (fields or {}).get("series")
    if series and part and part != "standalone":
        return (series, part), (fields.get("status") != "published", folder, path)
    return None


def series_findings(groups):
    for (series, part), members in groups.items():
        # The published article (or the earliest folder) owns the part; the rest repeat it.
        for _, _, path in sorted(members)[1:]:
            yield Finding("series-part-duplicate", path, f"{shown(series)}/{part_detail(part)}",
                          "the series_part of this article repeats one already used in "
                          "its series (value not shown)")


def check_topic_link(private, path, fields):
    topic = (fields or {}).get("topic")
    if not topic:
        return
    if not SLUG.fullmatch(topic):
        yield Finding("topic-link", path, "not-a-slug", "topic is not a bare slug")
    elif not (private / "topics" / f"{topic}.md").is_file():
        yield Finding("topic-link", path, f"missing:{digest(topic)}",
                      "the topic field of this article names a note that does not exist "
                      "(value not shown)")


def check_topic_fields(private, item):
    path = relative(private, item)
    fields = read_fields(item)
    if fields is None:
        yield Finding("topic-fields", path, "no-frontmatter", "the topic has no frontmatter")
        return
    for name in TOPIC_REQUIRED:
        if not fields.get(name):
            yield Finding("topic-fields", path, f"{name}-missing", f"the topic lacks {name}")
    for name, allowed in (("status", TOPIC_STATUSES), ("origin", TOPIC_ORIGINS)):
        if fields.get(name) and fields[name] not in allowed:
            yield Finding("topic-fields", path, f"{name}-value:{digest(fields[name])}",
                          f"the {name} field of this topic is outside the CLI's vocabulary "
                          "(value not shown)")


def outside_code(text):
    """The lines of a guide that are not in a fenced or an indented code block.

    An indented block is code only after a blank line (or another code line) and outside a
    list item, where a deeper indent only continues the item."""
    fence, in_list, in_code, after_blank = None, False, False, True
    for line in text.splitlines():
        match = (LISTED_FENCE if in_list else FENCE).match(line)
        if fence is not None:
            if match and match[1][0] == fence[0] and len(match[1]) >= len(fence) \
                    and not line.strip().strip(fence[0]):
                fence = None
            continue
        if not line.strip():
            after_blank = True
            yield line
            continue
        indented = line.startswith(("    ", "\t"))
        if indented and not in_list and (after_blank or in_code):
            in_code = True
        elif match:
            fence, in_code = match[1], False
        else:
            in_code = False
            if not indented:
                in_list = bool(LIST_ITEM.match(line))
            yield line
        after_blank = False


def check_dead_paths(private, item):
    if item.is_symlink() or not item.is_file():
        return
    text = "\n".join(outside_code(item.read_text(encoding="utf-8", errors="replace")))
    seen = set()
    for match in sorted((*BACKTICKED.finditer(text), *LINKED.finditer(text)),
                        key=lambda m: m.start()):
        target = re.split(r"#", match[1], maxsplit=1)[0].rstrip(".,:;")
        target = LINE_SUFFIX.sub("", target).rstrip(".,:;")
        if (target in seen or not target.startswith(PATH_PREFIXES)
                or NOT_A_PATH.search(target)):
            continue
        seen.add(target)
        if not (private / target).exists():
            yield Finding("dead-path", relative(private, item), digest(target),
                          "a guide points at a path that does not exist (value not shown)")


def tracked_files(private):
    result = subprocess.run(["git", "ls-files", "-z"], cwd=private, capture_output=True)
    if result.returncode == 0:
        return [private / name.decode() for name in result.stdout.split(b"\0") if name]
    return [p for p in sorted(private.rglob("*"))
            if p.is_file() and ".git" not in p.relative_to(private).parts]


def check_secret(private, item, credential):
    try:
        lines = item.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return
    count = 0
    for number, line in enumerate(lines, 1):
        if credential.search(line):
            count += 1
            # Keyed by occurrence, not line, so the key survives edits above it.
            yield Finding("secret", relative(private, item), str(count),
                          f"a credential-like pattern on line {number} (the text is not shown)")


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
    found = []

    def guarded(path, work):
        """Run one unit of work; an unexpected error becomes a finding for `path`."""
        try:
            return list(work())
        except AssertionError:
            raise
        except Exception as error:
            found.append(Finding(
                "check-error", path, None,
                f"the check failed on this file with {type(error).__name__}"))
            return []

    def each(base, pattern, work):
        """Apply `work(item)` to every entry of a folder, each one guarded."""
        for item in guarded(relative(private, base), lambda: listing(base, pattern)):
            found.extend(guarded(relative(private, item), lambda item=item: work(item)))

    articles, groups, entries = [], {}, {}

    def article(item):
        path = relative(private, item / "article.md")
        if not (FOLDER.fullmatch(item.name) and not item.is_symlink()
                and (item / "article.md").is_file()):
            return
        fields, duplicates = read_matter(item / "article.md")
        articles.append((item.name, path, fields))
        yield from check_duplicate_keys(path, duplicates)
        yield from check_article_status(path, fields)
        yield from check_published_fields(path, fields)
        yield from check_topic_link(private, path, fields)
        member = series_member(path, item.name, fields)
        if member:
            groups.setdefault(member[0], []).append(member[1])

    def topic(item):
        yield from check_duplicate_keys(relative(private, item), read_matter(item)[1])
        yield from check_topic_fields(private, item)

    def load_entries():
        entries.update(published_entries(public))
        return []

    each(private / "articles", None, lambda item: check_article_folder(private, item))
    each(private / "articles", None, article)
    guarded("published", load_entries)
    for folder, path, fields in articles:
        found.extend(guarded(path, lambda: check_entry(entries, folder, path, fields)))
    names = {folder for folder, _, fields in articles
             if fields and fields.get("status") == "published"}
    for entry in entries.values():
        found.extend(guarded(relative(public, entry),
                             lambda entry=entry: check_orphan(public, entry, names)))
    found.extend(guarded("articles", lambda: series_findings(groups)))
    each(private / "topics", "*.md", topic)
    each(private / "guides", "**/*.md", lambda item: check_dead_paths(private, item))
    for item in guarded("tracked-files", lambda: tracked_files(private)):
        found.extend(guarded(relative(private, item),
                             lambda item=item: check_secret(private, item, credential)))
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


def unwritable(error):
    return ValueError(f"the baseline could not be written: {BASELINE.as_posix()} was left "
                      f"as it was ({error.strerror or type(error).__name__})")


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
    try:
        path.parent.mkdir(exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=".check-baseline-")
    except OSError as error:
        raise unwritable(error) from None
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write("".join(f"{line}\n" for line in lines))
        os.chmod(temporary, path.stat().st_mode & 0o777 if path.exists() else 0o644)
        os.replace(temporary, path)
    except OSError as error:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise unwritable(error) from None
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
