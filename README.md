# 444 Checker

Ez a repó egy egyszerű példát tartalmaz arra, hogyan lehet magyar nyelvű helyesírás- és nyelvhelyesség-ellenőrzést végezni Python segítségével.

## Funkciók

- Magyar nyelvi ellenőrzés a [LanguageTool](https://languagetool.org) szolgáltatásán keresztül.
- Ha a LanguageTool nem érhető el (például internet- vagy proxyprobléma miatt), automatikus visszaesés egy lokális szólistán alapuló ellenőrzőre.
- CLI-eszköz (`spellcheck_hu.py`), amely a bemeneti szövegben található hibákat listázza és javaslatokat ad a javításra.

## Telepítés

1. Győződj meg róla, hogy Python 3.9 vagy újabb verzió telepítve van.
2. Telepítsd a függőségeket:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

## Használat

Futtathatod a szkriptet közvetlenül parancssorból:

```bash
python spellcheck_hu.py "Ez egy rosz példa mondat."
```

A futtatás eredményeként megkapod a hibák listáját, azok pozícióját és a lehetséges javítási javaslatokat. Ha a LanguageTool elérhető, részletes nyelvhelyességi szabályokat is kapsz; ellenkező esetben a lokális szólista alapján kapott javaslatokat látod.

Fájl ellenőrzéséhez használd a `--file` kapcsolót:

```bash
python spellcheck_hu.py --file szoveg.txt
```

## Megjegyzés

- A `language_tool_python` alapértelmezetten a LanguageTool távoli szolgáltatását használja, így internetkapcsolatra szükség lehet az első futtatáskor vagy a szabályok frissítésekor.
- Amennyiben a távoli szolgáltatás nem elérhető, a beépített, `wordfreq` és `pyspellchecker` csomagokra épülő lokális megoldás továbbra is képes az ismeretlen szavak azonosítására.

