"""Local, read-only recall for Kyungbin's Lab. Only upgrade uses the network."""

import argparse
import json
import re
import subprocess
import sys
import textwrap
from pathlib import Path
from tempfile import NamedTemporaryFile

SOURCE = "https://github.com/dlrudqls99/dlrudqls99.github.io.git"
CACHE = Path.home() / ".cache" / "personal-living-harness" / "lab.git"
PROJECTS = Path.home() / ".config" / "personal-living-harness" / "projects"
STOP = set("""and for the but can how its same goal another about after also before class could does else false first from have
    import into more none only pass return self should that their then there
    these they this true using what when where which with would assert print""".split())


def terms(text):
    text = re.sub(r"([a-z])([A-Z])", r"\1_\2", text).lower()
    return set(re.findall(r"\b[a-z][a-z0-9_]{2,}\b", text)) - STOP


def extract(path, markdown):
    # shortcut: Lab uses flat fields and inline tags, use a YAML parser if that changes.
    prefix, head, body = re.split(r"(?m)^---[ \t]*$", markdown, maxsplit=2)
    if prefix.strip():
        raise ValueError(f"Expected front matter in {path}")
    fields = dict(re.findall(r"(?m)^([a-z_]+):[ \t]*(.*)$", head))
    if fields.get("published", "true").strip().lower() != "true":
        return None
    tags = fields.get("tags", "[]").strip()
    if not (tags.startswith("[") and tags.endswith("]")):
        raise ValueError(f"Unsupported tags in {path}")
    sections = re.split(r"(?m)^## +(.+)$", body)
    by_heading = dict(zip(sections[1::2], sections[2::2]))
    excerpts = {}
    for name in ("Tests & results", "What I learned", "Limitations & next steps"):
        text = re.sub(r"```.*?```", "", by_heading.get(name, ""), flags=re.S)
        if text.strip():
            excerpts[name] = textwrap.shorten(text, width=300, placeholder="…")
    title = fields["title"].strip('"')
    problem = by_heading.get("Problem & goal", "")
    signals = terms(" ".join([title, fields.get("description", ""), problem]))
    signals.update(t.strip() for t in tags[1:-1].lower().split(",") if t.strip())
    examples = " ".join(re.findall(r"```[^\n]*\n(.*?)```", body, re.S))
    identifiers = {word for word in terms(examples) if "_" in word}
    permalink = fields.get("permalink", "").strip("\"'")
    url = ""
    if re.fullmatch(r"/[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*/?", permalink):
        url = "https://dlrudqls99.github.io" + permalink
    return dict(path=path, title=title, url=url, description=fields.get("description", "").strip('"'),
                tags=tags, stage=fields.get("lab_stage", "unknown"),
                signals=sorted(signals | identifiers), excerpts=excerpts)


def upgrade(cache=CACHE, source=SOURCE):
    def git(*args):
        return subprocess.check_output(["git", f"--git-dir={cache}", *args], text=True).strip()

    if not (cache / "HEAD").exists():
        cache.mkdir(mode=0o700, parents=True, exist_ok=True)
        git("init", "-q", "--bare")
    git("fetch", "-q", "--depth=1", source, "HEAD")
    revision = git("rev-parse", "FETCH_HEAD")
    paths = git("ls-tree", "-r", "--name-only", revision, "--", "_posts/").splitlines()
    if not any(p.endswith(".md") for p in paths):
        raise ValueError("No Lab Markdown found")
    posts = []
    for path in paths:
        if path.endswith(".md"):
            post = extract(path, git("show", f"{revision}:{path}"))
            if post:
                posts.append(post)
    with NamedTemporaryFile("w", dir=cache, delete=False, encoding="utf8") as tmp:
        json.dump(dict(revision=revision, posts=posts), tmp, ensure_ascii=False)
    Path(tmp.name).replace(cache / "recall.json")
    print(f"{revision[:10]} · {len(posts)} published Lab posts")


def recall(index, query, *, suggest=False, risk=""):
    if query.startswith("diff --git "):
        query = "\n".join(line[1:] for line in query.splitlines()
                          if line.startswith("+") and not line.startswith("+++"))
    query += "\n" + risk
    words = terms(query)
    words.update(part for word in list(words) for part in word.split("_") if len(part) >= 4)
    words.update(re.findall(r"\b[a-z]+(?:-[a-z]+)+\b", query.lower()))
    candidates = []
    for post in index["posts"]:
        hits = words.intersection(post["signals"])
        tags = {t.strip() for t in post["tags"][1:-1].lower().split(",")}
        specific = {w for w in hits if "_" in w or w in tags}
        if specific or len(hits) >= 2:
            candidates.append((len(hits) + len(specific), post, sorted(hits)))
    if not candidates:
        return "SKIP"
    candidates.sort(key=lambda item: item[0], reverse=True)
    if suggest and len(candidates) > 1:
        return "Multiple matches — select one if relevant:\n" + "\n".join(
            f'{post["title"]} — {post.get("description", "")} · matched: {", ".join(hits[:8])}'
            for _, post, hits in candidates[:12]
        )
    _, post, hits = candidates[0]
    return "\n".join([
        f'{post["title"]} · {post["stage"]} · {post["tags"]}',
        *([f'Lab URL: {post["url"]}'] if post.get("url") else []),
        f'{post["path"]} @ {index["revision"][:10]} · matched: {", ".join(hits[:8])}',
        *[f"{k}: {v}" for k, v in post["excerpts"].items()],
    ])


def personal(cwd, projects=PROJECTS):
    """Check only local Git metadata, before loading any code or Lab data."""
    def git(*args):
        return subprocess.check_output(["git", "-C", cwd, *args], stderr=subprocess.DEVNULL,
                                       text=True, timeout=2).strip()

    try:
        allowed = projects.read_text(encoding="utf8").splitlines()
        root = Path(git("rev-parse", "--show-toplevel")).resolve(strict=True)
        if not Path(cwd).resolve().is_relative_to(root):
            return False
        remotes = git("remote").splitlines()
        if not remotes:
            return str(root) in allowed
        for remote in remotes:
            for mode in ([], ["--push"]):
                urls = git("remote", "get-url", *mode, "--all", "--", remote).splitlines()
                if not urls:
                    return False
                for url in urls:
                    match = re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([\w-]+)/[\w.-]+/?", url)
                    if not match or "github:" + match[1].lower() not in allowed:
                        return False
        return True
    except (OSError, UnicodeError, subprocess.SubprocessError):
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["upgrade", "review", "session-start"])
    parser.add_argument("--suggest", action="store_true", help="List up to 12 relevant experiments when multiple posts match")
    parser.add_argument("--risk", default="", help="Add a possible failure scenario to the search")
    args = parser.parse_args()
    if args.command == "upgrade":
        upgrade()
        return
    if args.command == "session-start":
        cwd = json.load(sys.stdin).get("cwd")
        if cwd and personal(cwd):
            print("LAB_RECALL enabled in this personal repo only. For reviews or final checks "
                  "of writes, ingestion, indexing or retries, use personal-living-harness:lab-recall "
                  "once on the relevant diff. Skip documentation, cosmetic edits and unrelated work.")
        return
    if not personal(Path.cwd()):
        print("SKIP")
        return
    path = CACHE / "recall.json"
    if not path.exists():
        parser.error("Run python3 harness.py upgrade first")
    if sys.stdin.isatty():
        parser.error("Pipe a diff or a short review question to stdin")
    index = json.loads(path.read_text(encoding="utf8"))
    print(recall(index, sys.stdin.read(), suggest=args.suggest, risk=args.risk))


if __name__ == "__main__":
    main()
