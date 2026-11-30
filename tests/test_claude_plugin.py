"""Offline checks for the Claude Code plugin and its skill.

- the marketplace and plugin manifests parse and point at each other;
- the skill has the frontmatter Claude Code needs;
- the routes the skill documents are exactly the routes of the OpenAPI snapshot, method by method,
  so the guide cannot silently fall behind the API (the spec-drift job keeps the snapshot current).

Standard library only, except PyYAML for the snapshot. Run: python -m unittest discover tests -v
CI runs these in a job that holds no secrets, because the verifier test executes the guide's code sample.
"""
import json
import pathlib
import re
import unittest

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
MARKETPLACE = ROOT / ".claude-plugin" / "marketplace.json"
PLUGIN_DIR = ROOT / "plugins" / "electe-developer"
SKILL_DIR = PLUGIN_DIR / "skills" / "electe-developer"
SPEC = ROOT / "openapi" / "electe-platform-api.yaml"
METHODS = ("get", "post", "put", "patch", "delete")


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise AssertionError(f"{path} has no frontmatter")
    return yaml.safe_load(m.group(1)), text[m.end():]


class Manifests(unittest.TestCase):
    def test_marketplace_lists_the_plugin(self):
        market = json.loads(MARKETPLACE.read_text(encoding="utf-8"))
        self.assertTrue(market.get("name"))
        self.assertTrue(market.get("owner", {}).get("name"))
        entries = {p["name"]: p for p in market["plugins"]}
        self.assertIn("electe-developer", entries)
        source = entries["electe-developer"]["source"]
        self.assertEqual((ROOT / source).resolve(), PLUGIN_DIR.resolve())

    def test_plugin_manifest(self):
        plugin = json.loads((PLUGIN_DIR / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin["name"], "electe-developer")
        self.assertRegex(plugin["version"], r"^\d+\.\d+\.\d+$")
        self.assertTrue(plugin["description"])
        self.assertEqual(plugin.get("license"), "MIT")


class Skill(unittest.TestCase):
    def test_frontmatter(self):
        meta, body = frontmatter(SKILL_DIR / "SKILL.md")
        self.assertEqual(meta["name"], "electe-developer")
        self.assertRegex(meta["name"], r"^[a-z0-9-]{1,64}$")
        self.assertTrue(20 < len(meta["description"]) <= 1024)
        self.assertTrue(body.strip())

    def test_references_exist(self):
        _, body = frontmatter(SKILL_DIR / "SKILL.md")
        for ref in re.findall(r"\(references/([a-z0-9-]+\.md)\)", body):
            self.assertTrue((SKILL_DIR / "references" / ref).is_file(), ref)

    def test_no_secret_shaped_strings(self):
        for path in PLUGIN_DIR.rglob("*"):
            if path.is_file():
                text = path.read_text(encoding="utf-8")
                self.assertNotRegex(text, r"(sk|mk|re|pk)_(live|test)_[A-Za-z0-9]{8,}", str(path))


class WebhookVerifier(unittest.TestCase):
    """The guide's Python verifier accepts what the platform signs and refuses the rest."""

    def setUp(self):
        import hashlib, hmac, time
        doc = (SKILL_DIR / "references" / "webhooks.md").read_text(encoding="utf-8")
        code = re.search(r"```python\n(.*?)```", doc, re.S).group(1)
        ns = {}
        exec(code, ns)
        self.verify = ns["verify"]
        self.secret, self.body = "whsec-test", b'{"id":"e1","event":"report.completed"}'
        self.ts = str(int(time.time() * 1000))
        # Signed as supabase/functions/_shared/outbound-webhooks.ts signDelivery does it.
        self.sig = "sha256=" + hmac.new(self.secret.encode(), f"{self.ts}.".encode() + self.body,
                                        hashlib.sha256).hexdigest()

    def test_accepts_a_fresh_delivery(self):
        self.assertTrue(self.verify(self.secret, self.body, self.ts, self.sig))

    def test_refuses_a_changed_body_a_wrong_secret_and_an_old_timestamp(self):
        self.assertFalse(self.verify(self.secret, self.body + b" ", self.ts, self.sig))
        self.assertFalse(self.verify("other", self.body, self.ts, self.sig))
        old = str(int(self.ts) - 10 * 60 * 1000)
        self.assertFalse(self.verify(self.secret, self.body, old, self.sig))
        self.assertFalse(self.verify(self.secret, self.body, "", self.sig))

    def test_malformed_headers_are_refused_not_raised(self):
        # "²".isdigit() is True but int("²") raises; compare_digest raises on non-ASCII str.
        self.assertFalse(self.verify(self.secret, self.body, "\u00b2", self.sig))
        self.assertFalse(self.verify(self.secret, self.body, self.ts, "sha256=\u00e9"))
        self.assertFalse(self.verify(self.secret, self.body, self.ts, None))
        self.assertFalse(self.verify(self.secret, self.body, "9" * 5000, self.sig))  # int() digit limit


class Sizes(unittest.TestCase):
    def test_skill_files_stay_small(self):
        for path in SKILL_DIR.rglob("*.md"):
            self.assertLess(path.stat().st_size, 20_000, str(path))


class RoutesMatchTheSpec(unittest.TestCase):
    def test_documented_routes_equal_spec_routes(self):
        spec = yaml.safe_load(SPEC.read_text(encoding="utf-8"))
        in_spec = {(m.upper(), p) for p, ops in spec["paths"].items() for m in ops if m in METHODS}
        doc = (SKILL_DIR / "references" / "routes.md").read_text(encoding="utf-8")
        documented = set(re.findall(r"`(GET|POST|PUT|PATCH|DELETE) (/v1/[^`\s]*)`", doc))
        self.assertEqual(documented - in_spec, set(), "documented but not in the spec")
        self.assertEqual(in_spec - documented, set(), "in the spec but not documented")

    def test_every_route_mentioned_anywhere_in_the_skill_exists(self):
        spec = yaml.safe_load(SPEC.read_text(encoding="utf-8"))
        in_spec = {(m.upper(), p) for p, ops in spec["paths"].items() for m in ops if m in METHODS}
        for path in SKILL_DIR.rglob("*.md"):
            for route in re.findall(r"`(GET|POST|PUT|PATCH|DELETE) (/v1/[^`\s]*)`", path.read_text(encoding="utf-8")):
                self.assertIn(route, in_spec, f"{path.name}: {route}")


if __name__ == "__main__":
    unittest.main()
