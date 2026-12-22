# Filma en Torsdagsfika

Gör en färdig film av en inspelad dragning: intro, föredrag med bilder ur presentationen och outro, i Magellos formgivning. Du behöver inte kunna videoredigering. Claude ställer frågorna och gör jobbet.

## Det här får du

- en film att ladda upp på YouTube, med startbild och tumnagel
- en beskrivning till YouTube, med kapitel och länkar
- undertexter på svenska
- en nyhet till magello.se, med bilder
- hela talet som text

## Det här behöver du

- En Mac, helst med Apple-chip
- [Claude Code](https://claude.com/claude-code) och [Homebrew](https://brew.sh)
- Ungefär 40 GB ledigt utrymme
- Inspelningen: en eller två kameror, gärna ett separat ljudspår, presentationen och ett foto från dragningen

## Kom igång

1. Ladda ner repot.
2. Installera programmen. Språkmodellen är på 1,1 GB, så det tar en stund.

   ```bash
   ./installera.sh
   ```

3. Öppna katalogen i Claude Code och skriv: **"Jag vill göra en Torsdagsfika-film."**

Claude ställer frågorna en i taget, visar ett bildförslag och ett kort test, och renderar sedan hela filmen. Räkna med en till två timmar för 45 minuter film på en M1.

## Så är det ordnat

| Plats | Innehåll |
|---|---|
| `AGENTS.md` | Frågorna, arbetsgången och alla beslut om formen. Den läser Claude |
| `film.py`, `mv/` | Verktyget |
| `assets/`, `series/` | Logotyp, musik, typsnitt och seriens intro |
| `mallar/` | Mallar för en ny film, nyheten och YouTube-beskrivningen |
| `filmer/` | Dina filmer. Följer **inte** med till Git |
| `sessioner/` | Nyhet, bilder och text från varje dragning |

Det går också att köra stegen själv. `.venv/bin/python film.py` visar alla kommandon.

## Bra att veta

- **Repot ska vara privat.** Musiken, logotypen och introt tillhör Magello.
- Tal görs om till text på din egen dator. Ljudet skickas inte till någon tjänst.
- Publicera inget innan talaren har sagt ja.
- Roboto har licensen SIL Open Font License och Roboto Condensed har Apache 2.0. Licenserna ligger i `assets/fonts/`.
