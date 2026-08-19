import urllib.request
import urllib.parse
import json
import logging

logger = logging.getLogger("translator")

def translate(text: str, src: str, dest: str) -> str:
    if src == dest or not text.strip():
        return text
    try:
        encoded_text = urllib.parse.quote(text)
        url = f"https://api.mymemory.translated.net/get?q={encoded_text}&langpair={src}|{dest}"
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        )
        with urllib.request.urlopen(req, timeout=3) as response:
            data = json.loads(response.read().decode("utf-8"))
            translated = data["responseData"]["translatedText"]
            if translated:
                return translated
    except Exception as e:
        logger.error(f"Translation failed from {src} to {dest}: {e}")
    return text

def translate_to_english(text: str, source_lang: str) -> str:
    return translate(text, source_lang, "en")

def translate_from_english(text: str, target_lang: str) -> str:
    return translate(text, "en", target_lang)
