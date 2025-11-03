"""Egyszerű parancssori eszköz magyar nyelvű helyesírás-ellenőrzéshez."""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List

import language_tool_python
from language_tool_python.utils import LanguageToolError
from requests import RequestException
from spellchecker import SpellChecker
from wordfreq import top_n_list, zipf_frequency

_WORD_RE = re.compile(r"[A-Za-zÁÉÍÓÖŐÚÜŰáéíóöőúüű]+", re.UNICODE)


@dataclass
class SimpleMatch:
    offset: int
    error_length: int
    rule: str
    message: str
    context: str
    replacements: List[str]


class LocalSpellChecker:
    """Egyszerű helyesírás-ellenőrző szólistán alapuló javaslatokkal."""

    def __init__(self) -> None:
        words = top_n_list("hu", 50000)
        self._spell = SpellChecker(language=None, case_sensitive=False)
        self._spell.word_frequency.load_words(words)

    def check(self, text: str) -> list[SimpleMatch]:
        matches: list[SimpleMatch] = []
        for match in _WORD_RE.finditer(text):
            token = match.group(0)
            lower = token.lower()
            if lower in self._spell:
                continue
            suggestions = sorted(
                (s for s in self._spell.candidates(lower) if s != lower),
                key=lambda candidate: zipf_frequency(candidate, "hu"),
                reverse=True,
            )
            context = text[max(0, match.start() - 20) : match.end() + 20]
            matches.append(
                SimpleMatch(
                    offset=match.start(),
                    error_length=len(token),
                    rule="LOCAL_DICTIONARY",
                    message=f"Ismeretlen szó: '{token}'",
                    context=context,
                    replacements=suggestions[:5],
                )
            )
        return matches


def _iter_text(args: argparse.Namespace) -> Iterable[str]:
    if args.text:
        yield args.text
    if args.file:
        text = Path(args.file).read_text(encoding="utf-8")
        yield text


def _create_tool():
    for code in ("hu-HU", "hu"):
        try:
            return language_tool_python.LanguageTool(code)
        except (RequestException, LanguageToolError, ValueError, KeyError):
            continue
        except Exception:
            continue

    for code in ("hu-HU", "hu"):
        try:
            return language_tool_python.LanguageToolPublicAPI(code)
        except (RequestException, LanguageToolError, ValueError, KeyError):
            continue
        except Exception:
            continue

    print(
        "A LanguageTool szolgáltatás nem érhető el, lokális szólista alapú ellenőrzőt használunk."
    )
    return LocalSpellChecker()


def _check_text(tool, text: str) -> list[SimpleMatch]:
    if isinstance(tool, LocalSpellChecker):
        return tool.check(text)
    matches = tool.check(text)
    return [
        SimpleMatch(
            offset=m.offset,
            error_length=m.errorLength,
            rule=m.ruleId,
            message=m.message,
            context=m.context,
            replacements=list(m.replacements),
        )
        for m in matches
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "text",
        nargs="?",
        help="A parancssorban megadott szöveg, amelyet ellenőrizni szeretnénk.",
    )
    parser.add_argument(
        "--file",
        help="Fájl, amelynek a tartalmát ellenőrizzük.",
    )
    args = parser.parse_args()

    tool = _create_tool()

    any_text = False
    for text in _iter_text(args):
        any_text = True
        matches = _check_text(tool, text)
        if not matches:
            print("Nem találtunk hibát.")
            continue
        print("Talált hibák:")
        for match in matches:
            suggestions = ", ".join(match.replacements) if match.replacements else "-"
            print(
                f"- Kezdő pozíció: {match.offset}, Hossz: {match.error_length}, Szabály: {match.rule}\n"
                f"  Üzenet: {match.message}\n"
                f"  Kontextus: {match.context}\n"
                f"  Javaslat: {suggestions}\n"
            )

    if not any_text:
        parser.error("Adj meg szöveget vagy fájlt az ellenőrzéshez!")


if __name__ == "__main__":
    main()
