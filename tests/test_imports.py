import importlib
import pathlib
import py_compile
import tempfile
import unittest

from tests.support import REPO_ROOT

# ``Classes/TweetnaclCrypto/setup.py`` is a legacy C-extension build script
# that imports the removed ``distutils`` package.  It is not part of the
# pure-Python server and is intentionally excluded from the import smoke test.
EXCLUDED_MODULES = {"Classes.TweetnaclCrypto.setup"}


def discover_modules():
    modules = []
    for path in sorted((REPO_ROOT / "Classes").rglob("*.py")):
        parts = list(path.with_suffix("").relative_to(REPO_ROOT).parts)
        if parts[-1] == "__init__":
            parts = parts[:-1]
        name = ".".join(parts)
        if name not in EXCLUDED_MODULES:
            modules.append(name)
    return modules


class ModuleImportTests(unittest.TestCase):
    def test_discovery_finds_the_server_package(self):
        modules = discover_modules()
        self.assertGreater(len(modules), 50)
        self.assertIn("Classes.ByteStream", modules)
        self.assertIn("Classes.Logic.LogicLaserMessageFactory", modules)

    def test_every_module_imports_without_error(self):
        failures = {}
        for name in discover_modules():
            try:
                importlib.import_module(name)
            except Exception as error:  # pragma: no cover - failure reporting
                failures[name] = f"{type(error).__name__}: {error}"
        self.assertEqual({}, failures)

    def test_all_sources_compile(self):
        skipped = {".git", "__pycache__", ".venv", "venv", ".pytest_cache"}
        sources = [
            path for path in sorted(REPO_ROOT.rglob("*.py"))
            if not any(part in skipped for part in path.relative_to(REPO_ROOT).parts)
        ]
        self.assertGreater(len(sources), 60)
        self.assertIn(REPO_ROOT / "Core.py", sources)
        self.assertIn(REPO_ROOT / "Configuration.py", sources)
        with tempfile.TemporaryDirectory() as tmp:
            for path in sources:
                try:
                    py_compile.compile(
                        str(path),
                        cfile=str(pathlib.Path(tmp) / "out.pyc"),
                        doraise=True,
                    )
                except py_compile.PyCompileError as error:
                    self.fail(f"{path.relative_to(REPO_ROOT)}: {error}")


if __name__ == "__main__":
    unittest.main()
