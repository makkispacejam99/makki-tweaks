import json
import os

LOCALES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "locales")
_cache = {}


def lang():
    for key in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(key, "")
        for part in value.replace(":", " ").split():
            code = part.split("_")[0].split(".")[0].split("-")[0].lower()
            if code == "es":
                return "es"
            if code:
                return "en"
    return "en"


def _load(code):
    if code not in _cache:
        path = os.path.join(LOCALES, code + ".json")
        try:
            with open(path, encoding="utf-8") as handle:
                _cache[code] = json.load(handle)
        except Exception:
            _cache[code] = {}
    return _cache[code]


def t(text):
    if lang() == "es":
        return text
    return _load("en").get(text, text)
