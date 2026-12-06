#!/usr/bin/env python3
"""Regression tests for tooling-suggest. Stdlib only.

Run: python3 -I plugins/tooling-suggest/tests/test_tooling_suggest.py
Each test runs the hook as a subprocess with an isolated HOME / CLAUDE_CONFIG_DIR and
an empty PATH dir, so results don't depend on the machine's plugins or binaries.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from typing import Any

PLUGIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(PLUGIN, "scripts", "tooling-suggest.py")
GIT: str = shutil.which("git") or "/usr/bin/git"


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(text)


class ToolingSuggestTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.home = os.path.join(self.tmp, "home")
        self.cfg = os.path.join(self.home, ".claude")
        self.repo = os.path.join(self.tmp, "repo")
        self.bin = os.path.join(self.tmp, "bin")
        for d in (self.cfg, self.repo, self.bin):
            os.makedirs(d)
        subprocess.run([GIT, "init", "-q", self.repo], check=True)
        os.symlink(GIT, os.path.join(self.bin, "git"))  # only git on PATH, no host binaries
        # every marketplace known, so only plugin lines appear unless a test removes them
        write(os.path.join(self.cfg, "plugins", "known_marketplaces.json"), json.dumps(
            {m: {} for m in ("zenhive", "oliver-kriska", "elixir-agent-tools", "tauri-mcp-skills",
                             "tauri-v2-skills", "claude-plugins-official")}))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_hook(self, cwd=None, **env_extra) -> Any:
        env = {"HOME": self.home, "PATH": self.bin,
               "CLAUDE_PLUGIN_ROOT": PLUGIN}
        env.update(env_extra)
        r = subprocess.run([sys.executable, "-I", SCRIPT], input=json.dumps({"cwd": cwd or self.repo}),
                           capture_output=True, text=True, env=env, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout) if r.stdout.strip() else None

    def fake_bin(self, name):
        p = os.path.join(self.bin, name)
        write(p, "#!/bin/sh\n")
        os.chmod(p, 0o755)

    def settings(self, path, enabled):
        write(path, json.dumps({"enabledPlugins": enabled}))

    # --- detection -------------------------------------------------------

    def test_elixir_repo_suggests_project_plugins_and_expert(self):
        write(os.path.join(self.repo, "mix.exs"), "defmodule X.MixProject do end\n")
        out = self.run_hook()
        msg = out["systemMessage"]
        self.assertIn("claude plugin install elixir-phoenix@oliver-kriska --scope project", msg)
        self.assertIn("claude plugin install elixir-lsp@elixir-agent-tools --scope project", msg)
        self.assertIn("mise use -g expert", msg)
        self.assertNotIn("harness@zenhive", msg)
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "SessionStart")
        self.assertIn("elixir-phoenix@oliver-kriska", out["hookSpecificOutput"]["additionalContext"])

    def test_umbrella_child_is_found_within_depth(self):
        write(os.path.join(self.repo, "apps", "core", "mix.exs"), "x\n")
        self.assertIn("elixir@zenhive", self.run_hook()["systemMessage"])

    def test_vendored_dirs_are_skipped(self):
        write(os.path.join(self.repo, "deps", "foo", "mix.exs"), "x\n")
        write(os.path.join(self.repo, "node_modules", "bar", "package.json"), "{}")
        self.assertIsNone(self.run_hook())

    def test_harness_needs_real_dep_not_comment(self):
        write(os.path.join(self.repo, "mix.exs"), '  # {:harness, "~> 0.1"}\n')
        self.assertNotIn("harness@zenhive", self.run_hook()["systemMessage"])
        write(os.path.join(self.repo, "mix.exs"), 'defp deps, do: [\n  {:harness, "~> 0.1"}\n]\n')
        self.assertIn("claude plugin install harness@zenhive --scope project", self.run_hook()["systemMessage"])

    def test_tauri_v1_config_is_not_v2(self):
        write(os.path.join(self.repo, "src-tauri", "tauri.conf.json"), json.dumps({"tauri": {}}))
        out = self.run_hook()
        self.assertTrue(out is None or "tauri-v2-skills" not in out["systemMessage"])
        write(os.path.join(self.repo, "src-tauri", "tauri.conf.json"), json.dumps({"app": {}, "identifier": "x"}))
        self.assertIn("tauri-v2-skills@tauri-v2-skills", self.run_hook()["systemMessage"])
        # v2 config without the optional "app" section (identifier is required in v2, absent at top level in v1)
        write(os.path.join(self.repo, "src-tauri", "tauri.conf.json"),
              json.dumps({"$schema": "https://schema.tauri.app/config/2", "identifier": "com.example.app"}))
        self.assertIn("tauri-v2-skills@tauri-v2-skills", self.run_hook()["systemMessage"])

    def test_lsp_rules_use_user_scope(self):
        write(os.path.join(self.repo, "go.mod"), "module x\n")
        self.assertIn("claude plugin install gopls-lsp@claude-plugins-official --scope user",
                      self.run_hook()["systemMessage"])

    def test_web_frontend_suggests_modern_web_guidance_in_project_scope(self):
        write(os.path.join(self.repo, "assets", "package.json"), "{}")
        msg = self.run_hook()["systemMessage"]
        self.assertIn("claude plugin marketplace add GoogleChrome/modern-web-guidance", msg)
        self.assertIn("claude plugin install modern-web-guidance@googlechrome --scope project", msg)

    def test_plain_html_site_suggests_modern_web_guidance(self):
        write(os.path.join(self.repo, "site", "index.html"), "<!doctype html>\n")
        self.assertIn("modern-web-guidance@googlechrome", self.run_hook()["systemMessage"])

    # --- staying quiet ---------------------------------------------------

    def test_silent_when_all_enabled_and_bins_present(self):
        write(os.path.join(self.repo, "mix.exs"), "x\n")
        self.fake_bin("expert")
        self.settings(os.path.join(self.repo, ".claude", "settings.json"), {
            "elixir-phoenix@oliver-kriska": True, "elixir@zenhive": True,
            "dep-audit@zenhive": True, "elixir-lsp@elixir-agent-tools": True})
        self.assertIsNone(self.run_hook())

    def test_user_scope_false_is_respected(self):
        write(os.path.join(self.repo, "pyproject.toml"), "[project]\n")
        self.fake_bin("pyright-langserver")
        self.settings(os.path.join(self.cfg, "settings.json"), {"pyright-lsp@claude-plugins-official": False})
        self.assertIsNone(self.run_hook())

    def test_local_overrides_project(self):
        write(os.path.join(self.repo, "go.mod"), "module x\n")
        self.fake_bin("gopls")
        self.settings(os.path.join(self.repo, ".claude", "settings.json"), {"gopls-lsp@claude-plugins-official": True})
        self.settings(os.path.join(self.repo, ".claude", "settings.local.json"), {"gopls-lsp@claude-plugins-official": False})
        self.assertIsNone(self.run_hook())

    def test_ignore_file_covers_plugins_and_bins(self):
        write(os.path.join(self.repo, "go.mod"), "module x\n")
        write(os.path.join(self.repo, ".claude", "tooling-suggest-ignore"),
              "# not wanted\ngopls-lsp@claude-plugins-official\ngopls\n")
        self.assertIsNone(self.run_hook())

    def test_silent_in_home(self):
        write(os.path.join(self.home, "mix.exs"), "x\n")
        self.assertIsNone(self.run_hook(cwd=self.home))

    def test_opt_out_env(self):
        write(os.path.join(self.repo, "mix.exs"), "x\n")
        self.assertIsNone(self.run_hook(TOOLING_SUGGEST="0"))

    # --- config dir / marketplaces --------------------------------------

    def test_claude_config_dir_is_honored(self):
        write(os.path.join(self.repo, "go.mod"), "module x\n")
        self.fake_bin("gopls")
        alt = os.path.join(self.tmp, "alt-profile")
        self.settings(os.path.join(alt, "settings.json"), {"gopls-lsp@claude-plugins-official": True})
        self.assertIsNone(self.run_hook(CLAUDE_CONFIG_DIR=alt))

    def test_unknown_marketplace_gets_add_line(self):
        write(os.path.join(self.repo, "mix.exs"), "x\n")
        write(os.path.join(self.cfg, "plugins", "known_marketplaces.json"), json.dumps({"zenhive": {}}))
        msg = self.run_hook()["systemMessage"]
        self.assertIn("claude plugin marketplace add oliver-kriska/claude-elixir-phoenix", msg)
        self.assertNotIn("marketplace add ZenHive/claude-marketplace", msg)

    def test_legacy_contains_condition_still_filters(self):
        write(os.path.join(self.repo, "mix.exs"), "defmodule X do end\n")
        write(os.path.join(self.cfg, "tooling-suggest.json"), json.dumps({"rules": [
            {"name": "Legacy", "markers": ["mix.exs"], "contains": ["mix.exs", ":nope"],
             "plugins": [], "bins": {"legacy-bin": "install-legacy"}}]}))
        self.assertNotIn("install-legacy", self.run_hook()["systemMessage"])

    def test_personal_rules_are_appended(self):
        write(os.path.join(self.repo, "foundry.toml"), "[profile.default]\n")
        write(os.path.join(self.cfg, "tooling-suggest.json"), json.dumps({"rules": [
            {"name": "Solidity", "markers": ["foundry.toml"], "plugins": [], "bins": {"forge": "foundryup"}}]}))
        self.assertIn("foundryup", self.run_hook()["systemMessage"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
