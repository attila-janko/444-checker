import requests
from bs4 import BeautifulSoup
import subprocess
import tempfile
import os
import re

def fetch_page(url: str) -> str:
    r = requests.get(url, timeout=15)
    r.raise_for_status()
    return r.text

def extract_visible_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    texts = []
    for elem in soup.find_all(string=True):
        t = elem.strip()
        if t and len(t) > 3:
            texts.append(t)
    return "\n".join(texts)

def hunspell_check(words, dict_code="hu_HU"):
    """Hunspell helyesírás-ellenőrzés"""
    with tempfile.NamedTemporaryFile(mode="w+", delete=False) as tmp:
        for w in words:
            tmp.write(w + "\n")
        tmp_path = tmp.name

    try:
        out = subprocess.check_output(
            ["hunspell", "-d", dict_code, "-l", tmp_path],
            text=True
        )
    except subprocess.CalledProcessError as e:
        print("hunspell hiba:", e.output)
        out = ""

    os.unlink(tmp_path)
    return [line.strip() for line in out.splitlines() if line.strip()]

def main():
    print("Letöltés: https://444.hu/")
    html = fetch_page("https://444.hu/")
    text = extract_visible_text(html)

    # 👉 direkt hibás szó hozzáadása a teszthez
    text += "\nEz egy teszt mondat, amit magyarrul írtam helytelenül.\n"

    # szavak kigyűjtése
    words = re.findall(r"[0-9A-Za-zÁÉÍÓÖŐÚÜŰáéíóöőúüű-]+", text)
    words = [w.lower().strip("-–—.,:;!?()[]„”\"'") for w in words if len(w) > 2 and not w.isdigit()]

    print(f"Összes szó: {len(words)}")
    print("Hunspell ellenőrzés folyamatban…")

    unknown = hunspell_check(words)

    unique = sorted(set(unknown))
    print("\n🔎 Ismeretlen / gyanús szavak (max 200):")
    for w in unique[:200]:
        print("-", w)
    print(f"\nÖsszes egyedi gyanús szó: {len(unique)}")

if __name__ == "__main__":
    main()
