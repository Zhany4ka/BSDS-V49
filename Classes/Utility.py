import sys


class Utility:
    @staticmethod
    def _safe_print(text=""):
        """Print text even when the console codec cannot represent it."""
        try:
            print(text)
        except UnicodeEncodeError:
            encoding = getattr(sys.stdout, "encoding", None) or "ascii"
            safe = text.encode(encoding, errors="backslashreplace").decode(encoding, errors="replace")
            print(safe)

    @staticmethod
    def parseFields(fields: dict):
        Utility._safe_print()
        for typeName, value in fields.items():
            Utility._safe_print(f"{typeName}: {value}")
        Utility._safe_print()
