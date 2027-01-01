import re
import unittest
from pathlib import Path

from tests.support import REPO_ROOT

SKIPPED_DIRS = {".git", "__pycache__", ".venv", "venv", ".pytest_cache", "htmlcov"}
TEXT_SUFFIXES = {".py", ".md", ".txt", ".yml", ".yaml", ".toml", ".json", ".csv", ".ps1", ".sh"}
PRIVATE_IPV4 = re.compile(
    r"(?<![\d.])(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}"
    r"|192\.168\.\d{1,3}\.\d{1,3}"
    r"|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(?![\d.])"
)
WINDOWS_PATH = re.compile(r"(?<![A-Za-z])[A-Za-z]:\\[A-Za-z0-9_]")
USER_HOME_PATH = re.compile(r"/(?:Users|home)/[A-Za-z0-9_.-]+")
SECRET_ASSIGNMENT = re.compile(
    r"(?i)\b(?:api[_-]?key|secret|password|passwd|token)\b\s*[:=]\s*[\"'][A-Za-z0-9_\-]{16,}[\"']"
)
MARKDOWN_LINK = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")


def project_files():
    for path in sorted(REPO_ROOT.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIPPED_DIRS for part in path.relative_to(REPO_ROOT).parts):
            continue
        if path.resolve() == Path(__file__).resolve():
            continue
        if path.suffix.lower() in TEXT_SUFFIXES or path.name in (".gitignore", ".gitattributes"):
            yield path


def read_text(path):
    try:
        return path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return None


class RepositoryPrivacyTests(unittest.TestCase):
    def test_no_private_ipv4_addresses_in_text_files(self):
        findings = []
        for path in project_files():
            text = read_text(path)
            if text is None:
                continue
            for number, line in enumerate(text.splitlines(), 1):
                if PRIVATE_IPV4.search(line):
                    findings.append(f"{path.relative_to(REPO_ROOT)}:{number}")
        self.assertEqual(findings, [])

    def test_no_absolute_local_paths_in_text_files(self):
        findings = []
        for path in project_files():
            text = read_text(path)
            if text is None:
                continue
            for number, line in enumerate(text.splitlines(), 1):
                if WINDOWS_PATH.search(line) or USER_HOME_PATH.search(line):
                    findings.append(f"{path.relative_to(REPO_ROOT)}:{number}")
        self.assertEqual(findings, [])

    def test_no_hardcoded_secret_assignments(self):
        findings = []
        for path in project_files():
            text = read_text(path)
            if text is None:
                continue
            for number, line in enumerate(text.splitlines(), 1):
                if SECRET_ASSIGNMENT.search(line):
                    findings.append(f"{path.relative_to(REPO_ROOT)}:{number}")
        self.assertEqual(findings, [])

    def test_gitignore_covers_secrets_caches_and_databases(self):
        text = read_text(REPO_ROOT / ".gitignore")
        self.assertIsNotNone(text)
        for pattern in (".env", ".env.*", "__pycache__", "*.py[cod]", "*.sqlite", ".pytest_cache/"):
            with self.subTest(pattern=pattern):
                self.assertIn(pattern, text)


class DocumentationLinkTests(unittest.TestCase):
    def markdown_files(self):
        return [path for path in project_files() if path.suffix.lower() == ".md"]

    def test_relative_markdown_links_resolve(self):
        findings = []
        for path in self.markdown_files():
            text = read_text(path)
            if text is None:
                continue
            for target in MARKDOWN_LINK.findall(text):
                target = target.strip()
                if not target or target.startswith(("#", "http://", "https://", "mailto:")):
                    continue
                target = target.split("#", 1)[0]
                if not target:
                    continue
                resolved = (path.parent / target).resolve()
                if not resolved.exists():
                    findings.append(f"{path.relative_to(REPO_ROOT)} -> {target}")
        self.assertEqual(findings, [])

    def test_readme_links_main_documents(self):
        readme = read_text(REPO_ROOT / "README.md")
        self.assertIsNotNone(readme)
        for name in ("ARCHITECTURE.md", "PROTOCOL.md", "CONFIGURATION.md",
                     "TESTING.md", "TROUBLESHOOTING.md", "SECURITY.md", "DEVELOPMENT.md"):
            with self.subTest(name=name):
                self.assertIn(f"docs/{name}", readme)
                self.assertTrue((REPO_ROOT / "docs" / name).is_file())

    def test_required_document_files_exist(self):
        for name in ("README.md", "docs/ARCHITECTURE.md", "docs/PROTOCOL.md",
                     "docs/CONFIGURATION.md", "docs/TESTING.md",
                     "docs/TROUBLESHOOTING.md", "docs/SECURITY.md",
                     "docs/DEVELOPMENT.md"):
            with self.subTest(name=name):
                self.assertTrue((REPO_ROOT / name).is_file())


if __name__ == "__main__":
    unittest.main()
