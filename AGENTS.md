# Gör en film av en dragning: guide för Claude

Följ den här processen när någon vill göra en film av en torsdagsdragning. Personen kan vara vem som helst på Magello och behöver inte kunna videoredigering. Prata svenska, använd enkla ord och skriv inga kommandon till personen. Du kör kommandona själv.

Kör alla kommandon med `.venv/bin/python film.py …` från repots rot. `film.py` utan argument visar alla kommandon.

## Första gången

Gör det här om `.venv/` eller filen i `models/` saknas. Räkna med att personen bara har Claude-appen och aldrig har hört talas om Terminalen, Homebrew eller Python.

1. **Berätta först, och vänta på ja:** "Jag behöver installera några program som gör filmen. Det tar en stund och några GB. En av dem är KB-Whisper, Kungliga bibliotekets språkmodell för svenskt tal (1,1 GB). Den körs på din dator, så ljudet skickas ingenstans." Kontrollera att det finns 40 GB ledigt.
2. **Kör `bash installera.sh`** i bakgrunden och berätta hur det går. Skriptet kan köras flera gånger. Saknas något stannar det och säger vad:
   - **`SAKNAS: Apples utvecklarverktyg`** (felkod 2): kör `xcode-select --install`. Be personen klicka på **Installera** i fönstret som dyker upp och säga till när det är klart.
   - **`SAKNAS: Homebrew`** (felkod 3): förklara att det är ett vanligt gratisprogram som hämtar andra program. Fråga om lov, hämta `https://github.com/Homebrew/brew/releases/latest/download/Homebrew.pkg` och öppna filen med `open`. Personen klickar sig igenom och skriver datorns lösenord i Macens eget fönster.
   - Kör sedan `bash installera.sh` igen.
3. **Be aldrig om lösenordet i chatten.** Kräver något steg administratör och personen inte är det: be personen ta hjälp av den som sköter datorerna.
4. Säg till när allt är installerat, och börja med frågorna.

## Magellos Design Guidelines gäller alltid

Gör det här innan du skapar eller ändrar något som syns, hörs eller läses: film, bilder, nyhet och beskrivning.

> Läs https://magello-group.github.io/design-guidelines/AGENTS.md och följ den. Läs filerna ordagrant, inte via en sammanfattning. Kan du inte det, be mig först om åtkomst till GitHub-repot https://github.com/magello-group/design-guidelines.

För film gäller särskilt `docs/design-language.md`, `styleguide/ljud.html` och `styleguide/sprak.html`.

**Reglerna i den här filen väger tyngre än Design Guidelines.** Säger de olika saker gäller den här filen. Ändra inte tillbaka något som är bestämt här, och fråga inte om det igen. Riktlinjerna gäller för allt som den här filen inte tar upp.

Här skiljer de sig åt i dag:

- **Filmen är i färg**, även talaren i cirkeln, titelkortets foto och bilderna till nyheten. Riktlinjerna säger att foton är svartvita.
- **Ingen bakgrundsmusik under talet.** Riktlinjerna har musik för det.
- **Presentationens bilder visas som de är**, även om de inte följer riktlinjerna.
- **Frågorna i den här filen ersätter** riktlinjernas frågor till användaren.

Går ett nytt önskemål emot riktlinjerna, och den här filen inte tar upp det: säg det, föreslå ett alternativ och låt personen bestämma.

## Så ställer du frågorna

- **Ställ en fråga i taget** och vänta på svaret.
- **Titta i filerna innan du frågar.** Titel, namn och datum står oftast på presentationens första bild. Föreslå det du hittar och be om ett ja, i stället för att be personen skriva.
- **Fråga inte om det som redan är bestämt.** Se "Det här gäller utan att du frågar".
- **Gissa inte vid otydliga svar.** Svarar personen bara "ja" eller "ok" på något med flera delar, fråga om den del som saknas.
- Kan personen inte svara: välj det rimligaste, säg vad du valde och gå vidare.

## Frågorna, i ordning

De två första stegen ska alltid inleda, med de här orden.

**1. "Du vill skapa en Torsdagsfika-film för YouTube."**
Bekräfta det och berätta kort vad som kommer: några frågor, ett bildförslag och ett kort test. Visa sedan den här listan:

> När allt är klart får du:
> - en film att ladda upp på YouTube
> - en beskrivning till YouTube, med kapitel och länkar
> - en tumnagel
> - en nyhet till magello.se, med text, bilder ur filmen och filmen inbäddad
> - undertexter på svenska till YouTube

**2. "Ladda upp dina inspelade råa videofiler här."**
- Skapa filmens mapp med `film.py ny filmer/<ÅÅÅÅ-MM-DD-efternamn>` och öppna `ramaterial/` i Finder. "Här" är den mappen. Råfiler är ofta flera GB och går inte att ladda upp i chatten.
- Be om originalfilerna från kameran eller mobilen, inte versioner som skickats via Slack eller mejl.
- Kontrollera ledigt diskutrymme. Räkna med råfilerna plus 20 GB.
- När filerna är på plats: kör `film.py kolla`, titta på bilderna i `arbete/kolla/` och säg vad du ser: "Fil 1 visar hela skärmen, fil 2 är en närbild på talaren. Stämmer det?"

**3. "Har du en separat ljudfil, eller vill du att jag ska ta ljudet från någon av filmerna?"**
Finns en separat ljudfil används alltid den. Ligger den redan i mappen: ställ inte frågan, utan säg att du använder den och be om ett ja. Annars: jämför ljudet i filmerna, föreslå den som låter bäst och säg att ljudet blir sämre än med egen mikrofon.

**4. "Har du någon PowerPoint eller liknande som du vill att jag ska klippa in?"**
Be personen lägga den i samma mapp. PowerPoint är bäst, eftersom animationsstegen då går att följa. PDF fungerar, men ger bara hela bilder.

**5. "Är det ett erbjudande på magello.se som du vill ha en länk till i YouTube-beskrivningen?"**
Föreslå den sida under https://magello.se/expertis/ som passar ämnet bäst, till exempel AI & Automation. Samma länk används i nyheten. Kontrollera att länken fungerar.

**6. "Stämmer det här?"**
Visa titel, talarens fullständiga namn och datum. Hämta så mycket som möjligt från presentationen.

**7. "Vilken roll har talaren?"**
Till nyheten, till exempel "systemarkitekt på Magello". Hoppa över frågan om rollen står i presentationen.

**8. "Har du ett foto från dragningen till titelkortet?"**
Bäst är ett foto där något i bilden leder in i föredraget, till exempel en mobil eller datorskärm som visar talaren. Kameran åker in där. Originalfoto, liggande, minst 4000 px brett. Saknas foto: ta en skarp bildruta ur 4K-filmen.

**9. "Var ska filmen börja och sluta?"**
Be om de första och sista orden som ska vara med, och en ungefärlig tid. Leta upp orden i utskriften av talet (se "Tal till text") och lägg klippet i pausen intill. Kommer orden flera gånger: använd tiden, eller fråga vilket ställe som menas. Personen lyssnar ändå på klippen i testet. Fråga också om något däremellan ska bort.

**10. "Är det något som inte får visas?"**
Till exempel kundnamn, interna siffror, kollegor i bild eller frågor från publiken.

**11. "Har talaren sagt ja till att filmen och nyheten publiceras?"**
Ställ frågan för sig och be om ett tydligt ja. Syns eller hörs andra personer behöver de också ha sagt ja. Är svaret nej eller oklart kan du göra filmen, men säg tydligt att den inte får publiceras än.

Sammanfatta sedan allt i en kort lista och be om ett ja innan du börjar.

## Så görs filmen

Allt om filmen står i `film.json` i filmens mapp. Fyll i den efter svaren. Se "film.json" nedan.

1. **Anteckna.** Skriv svaren och de beslut som tas i filmens `AGENTS.md`.
2. **Synka:** `film.py synk`. Säkerheten ska vara minst 8, och ljudet ska inte glida mer än 60 ms.
3. **Tal till text:** `film.py text`. Kör den i bakgrunden. Se "Tal till text" nedan.
4. **Start och slut.** Leta upp de första och sista orden i `arbete/tal-numrerat.txt`. Tiderna i utskriften är ungefärliga, så ta reda på var tystnaden ligger i ljudet (`ffmpeg … -af silencedetect`). Skriv `start` och `slut` i ljudspårets sekunder. Lägg slutet ungefär 1 s efter det sista ordet.
5. **Presentationens bilder:** `film.py bildsteg`. Jämför typsnitten med skärmen i filmen, även om du får en pdf, för PowerPoint kan ha bytt typsnitt i den. Blir en text för bred eller fet: ändra vikten i `typsnitt_vikt`.
6. **Skärmens hörn.** Ta ut en bild med `film.py bild MAPP vid TID ut.jpg` och läs av skärmens fyra hörn. Skriv dem i `skarm`.
7. **Bildbyten:** `film.py bildbyten`. **Titta på alla kontrollark** (`arbete/bildbyten-*.jpg`). Varje rad visar skärmen efter bytet, skärmen före nästa byte och presentationens bild. De ska visa samma sak. Rätta `arbete/bildbyten.json` för hand där de skiljer sig. Bilderna brukar bli rätt, men animationssteg som liknar varandra kan bli fel.
8. **Cirkeln.** Ta ut några bilder ur närbilden och ställ in `cirkel`, så att talarens ansikte ryms även när personen rör sig.
9. **Färg.** Är väggen gul: se "Färg" nedan.
10. **Visa ett bildförslag:** `film.py forslag`. Visa titelkortet och bildinklippet. Vänta på ja.
11. **Visa ett kort test:** `film.py prov`. Be personen lyssna på tre saker och vänta på ja:
    - Börjar filmen precis före de första orden, utan att något klipps av?
    - Slutar den efter de sista orden, utan att något extra kommer med?
    - Tonar intromusiken ut innan talaren börjar, och hörs rösten tydligt?
12. **Rendera hela filmen:** `film.py rendera`, i bakgrunden. Räkna med en till två gånger föredragets längd på en M1. Datorn ska vara på och ansluten till ström.
13. **Granska:** `film.py granska`. Titta på bilderna. Föredraget ska ligga runt −19 till −16 LUFS. Säg tydligt vad personen själv måste titta och lyssna på.
14. **Leverera** allt i listan nedan. Personen publicerar själv på YouTube och magello.se.
15. **Spara sessionen** i `sessioner/`, när talaren har sagt ja. Repot är öppet, så alla kan läsa texten och se bilderna. Se `sessioner/README.md`.
16. **Lägg in YouTube-länken.** Be om länken när personen har laddat upp filmen. Kontrollera att den går till rätt film och att filmen går att bädda in. Uppdatera sedan:
    - nyheten, både i filmens `export/nyhet/` och i `sessioner/`: byt `VIDEO-ID` och ta bort raden om det i kommentaren överst
    - listan "Filmer gjorda med det här repot" i `README.md`: en ny rad överst, med länk till filmen och till sessionens nyhet och text
17. **Fråga om du ska städa.** Gör det sist, när länken är inlagd och personen har sagt att filmen ser rätt ut på YouTube. Se "Städa efter filmen" nedan.

## Städa efter filmen

En film tar ofta 20–40 GB. Titta efter vad som finns och hur stort det är, och fråga sedan: **"Filmen ligger på YouTube och nyheten är uppdaterad. Vill du att jag städar? Det frigör ungefär X GB."** Visa vad som försvinner och vad som blir kvar, och vänta på ja.

| Vad | Förslag |
|---|---|
| Resten av `arbete/`, och provfilmer | Ta bort. Kan göras om från råfilerna |
| Äldre versioner av filmen i `export/` | Ta bort |
| Den färdiga filmen, texterna och bilderna i `export/` | Behåll. YouTube sparar en hårdare komprimerad kopia |
| `film.json`, filmens `AGENTS.md`, `arbete/rattningar.json` och `arbete/bildbyten.json` | Behåll. De är små, kan vara rättade för hand och behövs om filmen ska göras om |
| `ramaterial/` | Fråga särskilt. Ta bara bort det om personen säger att originalen finns sparade någon annanstans, och berätta att filmen inte kan göras om utan dem |

- Flytta till papperskorgen, radera inte direkt. Säg att utrymmet blir ledigt först när papperskorgen töms.
- Rör bara den här filmens mapp i `filmer/`, aldrig andra filmer eller filer utanför den.
- Säger personen nej: låt allt ligga och fråga inte igen.

## film.json

Filnamn räknas från filmens mapp. Koordinater är i 1920×1080, även om kameran filmar i 4K. Tider är sekunder i ljudspåret.

| Fält | Innehåll |
|---|---|
| `titel` | Titeln, uppdelad på en eller två rader |
| `talare`, `datum` | Fullständigt namn, och till exempel "Januari 2027" |
| `ljud` | Ljudspåret. Saknas ett separat: ange den kamerafil som låter bäst |
| `kameror` | `vid` ser hela skärmen, `nara` är närbilden. Finns bara en kamera: ta bort den andra |
| `offset` | Fylls i av `film.py synk` |
| `start`, `slut` | Var föredraget börjar och slutar |
| `presentation` | `.pptx` eller `.pdf`. `null` om ingen finns |
| `skarm` | Skärmens hörn i `vid`: uppe vänster, uppe höger, nere höger, nere vänster |
| `cirkel` | Kvadrat runt talaren i `nara`: x, y, bredd, höjd |
| `foto`, `foto_fokus` | Titelkortets foto (`null` = en bild ur filmen), och vad som ska vara i mitten (0 = vänster, 1 = höger) |
| `foto_ljus_vagg` | `true` gör en gul vägg på fotot ljus |
| `dyk` | Dit kameran åker in i fotot: mittpunkt x, y och bredd i fotots egna pixlar. `null` = inget dyk |
| `typsnitt_vikt` | Rättar ett typsnitts vikt, till exempel `{"Roboto Condensed Black": 750}` |
| `ord` | Namn och facktermer som hjälper utskriften |
| `kapitel` | Kapitelrubriker, efter bildens nummer: `{"3": "Rubrik"}`. `film.py kapitel` skriver ut dem med tider |

## Färg

Väggen ska vara ljust varmvit, inte gul. Talaren, skärmarna och sakerna i rummet behåller sina färger.

- `balans` är rött, grönt och blått för hela bilden. Prova `[0.955, 1, 1.09]` i varmt rumsljus.
- `vagg` är ytor där väggen syns, och `vagg_hal` är skärmarna i dem. Rita med några punkter per yta och följ skärmarnas ytterkant noga.
- Blommor, ballonger och tavlor hittas automatiskt. Titta på `arbete/vagg-*.png`: vitt är vägg, svart ändras inte.
- Talaren hittas i varje ruta och ändras bara av `balans`.
- Visa före och efter innan du renderar.

## Det här ska alltid levereras

Allt läggs i filmens `export/`. Mallarna finns i `mallar/`.

| Leverans | Innehåll |
|---|---|
| **YouTube-fil** (mp4) | Den färdiga filmen, 1080p, med titelkortet som startbild |
| **YouTube-beskrivning** (`youtube-beskrivning.md`, mall i `mallar/`) | Titel, kort text, kapitel, källor, länken till erbjudandet, information om Torsdagsfika och hashtaggar. Högst 5 000 tecken. Kontrollera varje länk |
| **Tumnagel** (`youtube-miniatyr.jpg`) | 1280×720. Görs av `film.py rendera` |
| **Undertexter** (`undertexter-sv.srt`) | Hela talet, rättat mot presentationen, med den färdiga filmens tider. Görs av `film.py undertexter` |
| **Nyhet till magello.se** (`nyhet/nyhet.md`) | Text och 3–4 bilder ur filmen, se nedan |
| **Transkribering** (`transkribering.md`) | Hela talet som en lång text med rubriker. Görs av `film.py undertexter` |

### Så skrivs nyheten

- Följ språkguiden i Design Guidelines (`styleguide/sprak.html`): det viktigaste först, korta meningar, inga superlativ och inga utropstecken.
- Beskriv vad dragningen handlar om och vad läsaren får veta. Ungefär 300–450 ord.
- **Filmen spelas i nyheten.** Bädda in den direkt efter ingressen med en `iframe` från `youtube-nocookie.com/embed/VIDEO-ID`, i formatet 16:9. Länka inte bort läsaren till YouTube. Utgå från `mallar/nyhet.md`. Du byter `VIDEO-ID` när personen har skickat YouTube-länken.
- Den första bilden är till nyhetslistan och delning, inte till själva texten. Där tar filmen den platsen.
- **Hitta inte på.** Bygg texten på presentationen och på det talaren säger. Skriv aldrig ett citat som talaren inte har sagt. Fråga gärna talaren om ett citat.
- Var tydlig med vem som står för ett påstående: talaren, en forskare eller ett bolag.
- Avsluta med Torsdagsfika (varje torsdag 15.00, öppet för alla, https://magello.se/insikter/event/) och länken till erbjudandet.
- Ta bilderna ur kamerafilerna med `film.py bild`, inte ur den färdiga filmen. Välj ögonblick där talaren har öppna ögon och ett bra uttryck, och där skärmen visar det som texten handlar om. Blanda närbild och vidvinkel.
- Ge varje bild ett beskrivande filnamn och en bildtext som också fungerar som alt-text.
- Låt talaren läsa nyheten innan den publiceras.

## Tal till text

Görs med KB-Whisper Large, Kungliga bibliotekets språkmodell för svenskt tal (`KBLab/kb-whisper-large`, bygger på OpenAI:s öppna Whisper, licens Apache 2.0). Den körs på den egna datorn med `whisper-cli`. Ljudet skickas inte till någon tjänst.

- `film.py text` tar ungefär en fjärdedel till en tredjedel av ljudets längd på en M1.
- **Namn och engelska facktermer blir ofta fel.** Skriv dem i `ord` innan du kör. Läs sedan hela `arbete/tal-numrerat.txt` och rätta mot presentationen. Kontrollera resten med talaren.
- Rättningarna skrivs i `arbete/rattningar.json`: `byt` byter ord överallt, och `segment` skriver om eller tar bort (`null`) en numrerad rad.
- Ta bort omtagningar och utfyllnad, men ändra inte vad talaren säger.
- Oklara ställen: kör dem en gång till som korta klipp på 10–30 sekunder.
- Kör `film.py undertexter` igen efter varje rättning. Den gör både undertexterna och den långa texten.
- Citat godkänns av talaren.

## Känslan: djup och rörelse, inte platt

Introt ska ha djup och rörelse. En platt titelbild känns tråkig.

- **Bygg i lager.** Ljus platta, signaturyta, mörkare platta och foto rör sig var för sig, med lite förskjutning. Djupet kommer av lagren, aldrig av skuggor eller gradienter.
- **Låt kameran åka in i något.** Fotot växer över hela skärmen och kameran fortsätter in i mobilen, där talaren syns skarpt. Rörelsen leder in i nästa scen.
- **Låt nästa scen ta över genom rörelse.** Den första plattan sveper över den gröna filmen i stället för en vanlig övertoning.
- **Ha alltid något som rör sig.** När allt är på plats fortsätter fotot att zooma in långsamt. En helt stilla bild i flera sekunder känns tråkig.
- **Snabbt in, mjuk landning.** Text reser sig rad för rad. Bara märket och logotypen får studsa.
- **Följ musiken.** Scenbyten ligger på takten.
- **Rörelsen får aldrig skaka.** Räkna med subpixelprecision, inte hela pixlar.
- **Texten ska hinna läsas.** Hela titeln syns i minst 3 sekunder.
- **Lugnt under föredraget.** Den här känslan hör till intro, outro och övergångar. Ppt-bilderna ändras aldrig, och inget får ta fokus från talaren.

### Dyket i siffror

Tiderna räknas från titelkortets start, 8,43 s in i filmen. Allt finns i `MotionCard` i `mv/cards.py`.

| Tid | Vad som händer |
|---|---|
| 0–0,6 s | Ljus rosagrå platta sveper in från vänster över den gröna filmen |
| 0,1–0,8 s | Signaturytan fälls ner uppifrån |
| 0,2–1,1 s | Mörkare platta och foto glider in från höger |
| 0,45–1,5 s | Titel, namn och datum reser sig rad för rad |
| 0,75–2,5 s | Märket byggs upp: platta, bokstäver, kopp |
| 4,0–6,3 s | Dyket: fotot täcker skärmen och kameran åker in i `dive` |
| 5,6–6,6 s | Föredraget tonar in |

`dive=(x, y, bredd)` anges i fotots egna pixlar. Målet bör vara minst 500 px brett, annars blir slutet suddigt. Finns inget bra mål: låt `dyk` vara `null`, så zoomar kameran bara in långsamt.

## Det här gäller utan att du frågar

- Magellos Design Guidelines, när den här filen inte säger något annat.
- Intro med `series/torsdagsfika/intro.mov`, titelkort med dyk och `magello-intro-15s`. Inget tal över introt.
- **Ingen musik under föredraget**, bara talarens röst. Musik finns i intro och outro.
- Ppt-bilder klipps in när de visas på skärmen: 16 s för en ny bild, 11 s för ett nytt steg. **Pratar talaren längre än 60 s om samma bild visas den en gång till**, i 12 s och ungefär 60 % in, som en påminnelse. Talaren syns i en cirkel till höger, **i färg**.
- **Bilden glider in underifrån och videon åker upp**, som bildbytet i Magellos webbpresentation: 0,6 s med mjuk start och mjukt stopp. **Tillbaka till talaren glider inget**, då tonas bilden ut på 0,6 s. Nya punkter på samma bild tonas fram.
- Ljudet tas alltid från det separata ljudspåret när det finns ett.
- Mest närbild på talaren, med vidvinkel då och då. Efter ett bildinklipp kommer alltid närbilden.
- Outro med logotypanimationen, ljudlogotypen och uppmaningen att gå in på magello.se.

## Ramen runt presentationens bilder

- **Presentationens bild ändras aldrig.** Den beskärs, täcks eller formas aldrig om. All formgivning ligger i ramen runt den.
- Rosagrå bakgrund med den diagonala signaturytan. Inga skuggor, inga gradienter och inget mörkt läge.
- Logotypen i magenta uppe till vänster. Bilden ligger på en vit platta med lätt sneda hörn, och plattan sticker alltid ut utanför bilden.
- Högerkolumnen är vänsterställd: cirkeln, titeln i magenta, namnet i svart och datumet i textgrå. Cirkelns överkant ligger i linje med plattans.
- Seriens märke ligger längst ner i högerkolumnen, i linje med plattans underkant.
- Titeln på titelkortet är svart. Fotot fyller högra halvan.

## Så är koden uppdelad

| Fil | Gör |
|---|---|
| `film.py` | Alla kommandon |
| `mv/projekt.py` | Läser `film.json` |
| `mv/synk.py`, `mv/text.py` | Synkar ljudet, skriver ut talet och gör undertexter |
| `mv/bildsteg.py`, `mv/bildbyten.py` | Presentationens bilder, och när de visas |
| `mv/klipplista.py` | Hur länge bilderna visas och vilken kamera som syns. Tiderna står överst |
| `mv/farg.py`, `mv/person.swift` | Färg och personmask |
| `mv/ram.py` | Ramen runt bilderna |
| `mv/rendera.py` | Renderar föredraget och sätter ihop filmen |
| `mv/cards.py`, `mv/edit.py`, `mv/media.py`, `mv/brand.py` | Titelkort, outro, klippning, ffmpeg och Magellos formgivning |
| `series/<namn>/` | En series `intro.mov` och `badge.svg` |

**Ändra aldrig koden för en enskild film.** Det som gäller en film står i `film.json`. Förbättringar som alla har nytta av läggs i `mv/`, och nya allmänna beslut skrivs i den här filen.

## Tips inför nästa inspelning

- Två kameror på stativ: en som ser hela skärmen rakt framifrån, en 4K-närbild på talaren.
- Mikrofon på talaren med egen inspelning.
- Starta allt före dragningen och låt det rulla till slutet.
- Ta ett foto med en mobil i förgrunden som filmar talaren. Det är det som gör dyket möjligt.
