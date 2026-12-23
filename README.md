# Filma en Torsdagsfika

Gör en färdig film av en inspelad dragning, med intro, presentationens bilder och outro i Magellos formgivning. Du behöver bara kunna prata med Claude. Claude installerar det som behövs, ställer frågorna och gör filmen.

## Kom igång

**1. Hämta mappen.** [Ladda ner den som en zip-fil](https://github.com/magello-group/torsdagsfika/archive/refs/heads/main.zip). Du behöver inget konto på GitHub. Dubbelklicka på filen när den är nedladdad. Lägg mappen på en plats som inte synkas till iCloud eller OneDrive, för filmerna blir stora.

**2. Öppna mappen i Claude.** Starta Claude-appen på din Mac, välj **Code** och välj mappen. Har du inte appen finns den på [claude.com/download](https://claude.com/download).

**3. Skriv det här till Claude:**

> Jag vill göra en Torsdagsfika-film.

Claude leder dig genom resten.

### Första gången

Claude installerar några program åt dig. Det kan ta en halvtimme eller mer, beroende på hur snabbt ditt internet är.

- Claude frågar innan något installeras. Svara ja.
- Din Mac kan visa ett fönster där du ska godkänna eller skriva datorns lösenord. Skriv det bara i Macens eget fönster, aldrig i chatten med Claude.
- Blir något fel: berätta för Claude vad du ser, gärna med en skärmbild.

### Det här händer sedan

1. Claude ställer några frågor, en i taget.
2. Du lägger dina filer i en mapp som Claude öppnar åt dig.
3. Du får se ett bildförslag och ett kort test, och säger vad du tycker.
4. Claude gör hela filmen. Räkna med en till två timmar för 45 minuter film. Datorn ska vara på och ansluten till ström.
5. Du tittar igenom filmen och laddar upp den på YouTube.
6. Du ger länken till Claude, som lägger in den i nyheten och frågar om det ska städas efter filmen.

## Det här behöver du

- En Mac, helst med Apple-chip (M1 eller nyare)
- Claude-appen, med ett konto där **Code** ingår
- Ungefär 40 GB ledigt utrymme
- Inspelningen från en eller två kameror
- Presentationen, helst som PowerPoint
- Gärna ett separat ljudspår och ett foto från dragningen

Saknar du något av det sista? Säg det till Claude, det går ofta att lösa.

## Det här får du

- en film att ladda upp på YouTube, med startbild och miniatyrbild
- en beskrivning till YouTube, med kapitel och länkar
- undertexter på svenska
- en nyhet till magello.se, med bilder
- hela talet som text

## Filmer gjorda med det här repot

| Datum | Film på YouTube | Talare | Innehåll i repot |
|---|---|---|---|
| 17 december 2026 | [Finns det någon där inne? Kan en AI vara medveten, och hur skulle vi märka det?](https://youtu.be/T0sO78aq1Zw) | Simon Olander Sahlén | [Nyhet](sessioner/finns-det-nagon-dar-inne-simon-olander-sahlen/nyhet.md) · [Hela talet som text](sessioner/finns-det-nagon-dar-inne-simon-olander-sahlen/transkribering.md) · [Bilder](sessioner/finns-det-nagon-dar-inne-simon-olander-sahlen/bilder) |

## Så blir talet till text

Undertexterna görs med **KB-Whisper, Kungliga bibliotekets språkmodell för svenskt tal**. Den laddas ner första gången och är på 1,1 GB.

- Den är gjord av KBLab på Kungliga biblioteket och tränad på över 50 000 timmar svenskt tal. Grunden är OpenAI:s öppna modell Whisper.
- **Den körs på din egen dator.** Ljudet skickas varken till Kungliga biblioteket, OpenAI eller någon annan.
- Den färdiga texten läser Claude, för att rätta den och skriva nyheten.
- Modellen är gratis och har licensen Apache 2.0. Den finns på [Hugging Face](https://huggingface.co/KBLab/kb-whisper-large).

## Bra att veta

- **Repot är öppet**, så alla kan läsa det som ligger här. Lägg inte in något om en dragning innan talaren har sagt ja.
- Dina egna filmer i `filmer/` följer inte med hit.
- Musiken, logotypen och introt tillhör Magello.

## För dig som är van vid Terminalen

Du behöver [Homebrew](https://brew.sh) och Apples utvecklarverktyg (`xcode-select --install`). Resten installeras med:

```bash
./installera.sh
```

Alla steg går att köra själv. Det här visar kommandona:

```bash
.venv/bin/python film.py
```

| Plats | Innehåll |
|---|---|
| `AGENTS.md` | Frågorna, arbetsgången och alla beslut om formen. Den läser Claude |
| `film.py`, `mv/` | Verktyget |
| `assets/`, `series/` | Logotyp, musik, typsnitt och seriens intro |
| `mallar/` | Mallar för en ny film, nyheten och YouTube-beskrivningen |
| `filmer/` | Dina filmer. Följer **inte** med till Git |
| `sessioner/` | Nyhet, bilder och text från varje dragning |

Skriptet installerar ffmpeg, Poppler, Cairo, whisper.cpp och LibreOffice, och Python om din version är för gammal. Typsnittet Roboto har licensen SIL Open Font License och Roboto Condensed har Apache 2.0. Licenserna ligger i `assets/fonts/`.
