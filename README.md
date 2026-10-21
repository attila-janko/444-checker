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

## 444.hu grammatikai hibák keresése

A `444.py` szkript a 444.hu aktuális cikkein futtat nyelvhelyességi ellenőrzést. Kilistázza a talált hibákat, a teljes mondatot, a szabály leírását és – ha van – a szabályhoz tartozó hivatkozást. Igény esetén a talált hibák HTML formátumú e-mailben is kiküldhetők egy Gmail-fiókból.

### Alap használat

```
python 444.py --max-articles 5 --max-errors 50
```

### E-mail küldés beállítása

1. Hozz létre egy [Gmail alkalmazás jelszót](https://support.google.com/accounts/answer/185833) az általad használt fiókhoz.
2. Állítsd be az alábbi környezeti változókat:

   ```bash
   export GMAIL_USERNAME="sajat-felhasznalo@gmail.com"
   export GMAIL_APP_PASSWORD="alkalmazas-jelszo"
   export GRAMMAR_REPORT_RECIPIENTS="cimzett1@example.com,cimzett2@example.com"
   ```

3. Futtasd a szkriptet a `--send-email` kapcsolóval:

   ```bash
   python 444.py --send-email
   ```

   Az e-mail HTML formátumban tartalmazza a hibák listáját, a hivatkozásokat és a teljes mondatot is.

### Opciók

- `--max-articles`: hány friss cikket dolgozzon fel a program (alapértelmezés: 5).
- `--max-errors`: legfeljebb hány hibát jelenítsen meg összesítve (alapértelmezés: 50).
- `--recipients`: vesszővel elválasztott lista további e-mail címekről. Ha nincs megadva, a `GRAMMAR_REPORT_RECIPIENTS` környezeti változóban megadott címeket használja a program.
- `--gmail-user`: felülírja a `GMAIL_USERNAME` környezeti változót. A jelszó kizárólag a `GMAIL_APP_PASSWORD` környezeti változóból olvasható, így nem kerül a parancssori előzményekbe vagy a folyamatlistába.

## Megjegyzés

- A `language_tool_python` alapértelmezetten a LanguageTool távoli szolgáltatását használja, így internetkapcsolatra szükség lehet az első futtatáskor vagy a szabályok frissítésekor.
- Amennyiben a távoli szolgáltatás nem elérhető, a beépített, `wordfreq` és `pyspellchecker` csomagokra épülő lokális megoldás továbbra is képes az ismeretlen szavak azonosítására.

