import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import harness
from harness import extract, recall, upgrade

POST = """---
title: Queue recovery
permalink: /lab/queue-recovery/
tags: [reliability, recovery]
lab_stage: experiment
---
## Problem & goal
Resume a stalled consumer.
## Implementation
```python
save(cursor_offset)
```
## Tests & results
The consumer resumed.
## Limitations & next steps
Sequential only.
"""


class HarnessTests(unittest.TestCase):
    def test_first_review_without_setup(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp) / "cache"
            with patch.object(harness, "CACHE", cache), patch("sys.stdout", new_callable=io.StringIO) as out:
                with patch("sys.argv", ["harness.py", "session-start"]), \
                        patch("sys.stdin", io.StringIO(json.dumps({"cwd": tmp}))):
                    harness.main()
                self.assertIn("LAB_RECALL enabled", out.getvalue())
                with patch("sys.argv", ["harness.py", "review", "--suggest", "--risk", "duplicate orders on retry"]), \
                        patch("sys.stdin", io.StringIO("POST /orders")):
                    harness.main()
                self.assertIn("https://dlrudqls99.github.io/fde/w01-idempotent-faq-ingestion/", out.getvalue())
                self.assertFalse(cache.exists())

    def test_new_topic_from_example_without_mapping(self):
        index = dict(posts=[extract("queue.md", POST)], revision="123")
        result = recall(index, "diff --git a/x b/x\n+restore(cursorOffset)")
        self.assertIn("Queue recovery", result)
        self.assertIn("Sequential only.", result)
        self.assertIn("Lab URL: https://dlrudqls99.github.io/lab/queue-recovery/", result)
        for value in ("", "//example.org/path", "https://example.org/path"):
            post = extract("queue.md", POST.replace("/lab/queue-recovery/", value))
            self.assertNotIn("Lab URL:", recall(dict(posts=[post], revision="123"), "recovery"))
        self.assertEqual(recall(index, "diff --git a/x b/x\n-cursor_offset\n+color"), "SKIP")
        self.assertEqual(recall(index, "https://github.com/repo append json"), "SKIP")

    def test_ranked_suggestions(self):
        posts = [extract(f"{n}.md", POST.replace("Queue recovery", f"Queue {n}"))
                 for n in range(15)]
        posts.append(extract("last.md", POST.replace("Queue recovery", "Best match")
                             .replace("recovery]", "recovery, consumer]")))
        index = dict(posts=posts, revision="123")
        result = recall(index, "recovery consumer", suggest=True)
        lines = result.splitlines()
        self.assertTrue(lines[0].startswith("Multiple matches"))
        self.assertEqual(len(lines[1:]), 12)
        self.assertTrue(lines[1].startswith("Best match"))
        self.assertNotIn("Sequential only.", result)
        self.assertEqual(recall(index, "POST /orders", suggest=True), "SKIP")
        self.assertEqual(recall(dict(posts=posts[:1], revision="123"), "POST /orders", suggest=True), "SKIP")
        self.assertIn("Sequential only.", recall(dict(posts=posts[:1], revision="123"), "POST /orders",
                                                suggest=True, risk="stalled consumer"))
        self.assertEqual(recall(dict(posts=[]), "recovery", suggest=True), "SKIP")

    def test_repeated_upgrade_and_failed_refresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "lab"
            cache = Path(tmp) / "cache" / "lab.git"
            posts = repo / "_posts"
            posts.mkdir(parents=True)

            def git(*args):
                subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
                                "-c", "commit.gpgsign=false", *args], cwd=repo, check=True)

            git("init", "-q", "-b", "main")
            draft = POST.replace("title:", "published: false\ntitle:")
            (posts / "draft.md").write_text(draft)
            post = posts / "post.md"
            post.write_text(POST)
            git("add", "_posts")
            git("commit", "-qm", "fixture")
            upgrade(cache, repo)
            path = cache / "recall.json"
            first = path.read_bytes()
            self.assertEqual(len(json.loads(first)["posts"]), 1)
            upgrade(cache, repo)
            self.assertEqual(path.read_bytes(), first)
            post.write_text("invalid front matter")
            git("commit", "-qam", "broken")
            with self.assertRaises(ValueError):
                upgrade(cache, repo)
            self.assertEqual(path.read_bytes(), first)
            post.write_text(draft)
            git("commit", "-qam", "unpublish")
            upgrade(cache, repo)
            self.assertEqual(json.loads(path.read_bytes())["posts"], [])
