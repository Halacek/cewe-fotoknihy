# Automatická sazba podle uloženého výrobku

Pracuj s novou kopií prázdného projektu z českého CEWE fotosvět 8.1.3 na macOS. Zkontroluj výrobek, rozměry a vazbu. Pro jiný produkt, počet stran či rozvržení pokračuj ve [skutečném editoru](cewe.md). Formát a počet stran neměň jen kvůli šabloně.

Příkaz `book.py` čte kontejner SQLite a jeho záznam `data.mcf` s XML. Pro nový návrh vytvoří kopii prázdné šablony, přidělí jí vlastní identifikátory, vloží plné fotografie a zapíše polohy, výřezy a podporované texty. Před předáním znovu čte výsledný soubor. Samostatná kontrola `python3 -B "$SKILL/scripts/book.py" Navrh.mcfx plan.json` funguje i před uložením v aplikaci. Změny oproti plánu před novým sestavením posuď podle editoru, zejména ruční úpravy grafiky, stylu textu a doplňků, které kontrola nezachytí.

## A4 panorama na spad

Pro ALB41 na matném fotopapíru s plochou vazbou, katalogové číslo 9733, vyber přesný počet stran. Vycházej z místního katalogu produktu a ceny. Přidání stran mění šířku hřbetu. Konzervativně podporujeme tyto dva základy.

| Stran | Soubor v assets | Obálka v mm | Rámeček včetně přesahu v mm |
| --- | --- | --- | --- |
| 38 | Panorama38.mcfx | 560,5 × 210 | `[-10,-10,580.5,230]` |
| 82 | Panorama82.mcfx | 569,5 × 210 | `[-10,-10,589.5,230]` |

První základ byl uložen v CEWE. Druhý vznikl z prázdného prvního základu s rozšířením bloku a přepočtem hřbetu podle místního katalogu. Všechny hodnoty níže patří tomuto konkrétnímu pracovnímu postupu. Skutečnou linii ořezu a kryt desek ověř v CEWE.

- Klíče v `spreads` jsou `cover`, `1`, potom všechna sudá čísla od `2` po poslední stranu jako řetězce. Na deskách je jedna fotografie s `box` podle tabulky a `across` nastaveným na true. Celá vnitřní dvojstrana měří 540 × 205 mm a s pracovním přesahem má rámeček `[-3,-3,546,211]`. Vlevo použij `[-3,-3,273,211]`, vpravo `[270,-3,273,211]`. Úvodní strana 1 vyplní jen pravou polovinu, poslední strana jen levou.
- Koláž sestav z navazujících obdélníků, které přesně pokryjí danou plochu. U každé fotografie přesahující osu použij `across: true`. Plán kontroluje pokrytí, výrazy podle záznamu a ochranu zadaných oblastí při ořezu. Ručně ověř skutečné motivy u švu a za ořezem. `zoom` od 1 výše zvětšuje obraz uvnitř rámečku. Zkontroluj výsledné PPI.
- `text` je volitelná mapa dvojstran. Každý řádek má rámeček v mm, název písma, velikost v bodech, šestimístnou barvu RGB a obsah. `spine` přebírá polohu z desek. Pro text na vnitřních stranách nech alespoň 8 mm od hran a 12 mm od středu, na deskách 15 a 20 mm. Ověř délku řádku a kontrast po načtení v CEWE.
- Pro sestavení použij postup níže se zvoleným souborem z tabulky. Kontrola navíc ověřuje obsah a pozice popisků a pořadí vrstev nad fotkami. Výsledné zalomení, skutečné zobrazení barvy a ostrost posuzuj vizuálně.

Ukázka části plánu pro panorama s titulkem v obloze

```json
{
  "spreads": {"4": [{"id":"a11b22c33d44","box":[-3,-3,546,211],"across":true,"focus":[0.5,0.38]}]},
  "text": {"4": [[[302,18,190,14], "Arial", 16, "FFFFFF", "NA POBŘEŽÍ"]]},
  "spine": ["Arial", 12, "201C19", "NA CESTĚ"]
}
```

## Alternativní A4 na výšku s okraji

`assets/A4-26.mcfx` podporuje ALB15 s tvrdou vazbou a 26 stranami. Použij pro záměrnou sazbu s okraji. U požadavku na spad pro tento výrobek sázej v editoru.

## Společný plán a příklad pro ALB15

Vyžaduje Python 3.10+ s Pillow. Vytvoř `plan.json` v pracovním projektu. Příklad ukazuje výřez plánu pro strany 2 a 3. Skutečné klíče převezmi z `proof.json` vytvořeného nad definitivními JPEG. Přehledové listy do tiskového plánu nepatří.

```json
{
  "proofs": ["detail/proof.json"],
  "picks": {
    "a11b22c33d44": {"eyes":"open","note":"Oba se na sebe dívají","keep":[[0.32,0.59,0.20,0.13]]},
    "b11b22c33d44": {"eyes":"none","note":"Stejná cesta v ranním světle"}
  },
  "spreads": {
    "2": [
      {"id":"a11b22c33d44","box":[18,30,170,210]},
      {"id":"b11b22c33d44","box":[233,78,154,114],"focus":[0.5,0.3]}
    ]
  }
}
```

- `proofs` obsahuje cesty k seznamům vůči plánu. ID je prvních 12 znaků SHA-256 skutečné tiskové verze. Při sestavení skript načte každý použitý soubor a porovná jej s celým otiskem. Kontrola již uložené knihy porovnává vložená data s otiskem ze seznamu. Funguje i po přesunu původních souborů a neprokazuje, co je dnes na jejich původní cestě. U každého záběru můžeš uložit i UUID z Fotek, zdůvodnění, kapitolu a úpravy. Pro tiskově upravený soubor nastav `developed` na true. Výchozí laboratorní korekce je vypnutá, u neupravené verze ji lze výslovně zvolit pomocí `abk` nastaveného na true.
- `eyes` vyplň teprve po vizuální kontrole. `open` platí pro přirozený výraz bez mrknutí, `none` pro scénu bez hodnotitelných tváří, `intentional` pro přirozeně zavřené oči a `exception` pro odsouhlasený výjimečný případ. U posledních dvou vyžaduj důvod v `note`. Nejasné či zamítnuté snímky nezařazuj. Při chybě detektoru popiš ruční kontrolu v `note`.
- Všechny nalezené tváře jsou chráněné automaticky. Do `keep` přidej vlasy, ruce, důležité předměty a chybějící tváře v souřadnicích orientované fotografie od 0 do 1. Tvar je [x,y,šířka,výška] zleva nahoře. `ignore` uvádí čísla falešných nebo nepodstatných detekcí od jedné, důvod patří do `note`.
- Do `subjects` u vybraného snímku vyznač obdélníky ve stejném formátu jako `keep`. U zvířat zahrň celou siluetu včetně uší, rohů, nohou a ocasu. Skript kontroluje rezervu 5 mm od ořezu, sousedního snímku a vazby i při menším `pad`. U více motivů použij samostatné obdélníky. Při kolizi změň výřez nebo rozložení a zkontroluj i prostor ve směru pohybu.
- Pro ALB15 `spreads` musí obsahovat `cover`, `1` a všechny sudé klíče od `2` do `26`. Dvojstrana 2 zahrnuje i 3. Strana 1 je vpravo, 26 vlevo, obě vedle nepotisknutelné předsádky. Na obálce je vlevo zadní, vpravo přední deska. Úmyslnou stranu bez fotografie uveď v `quiet` s důvodem podle čísla strany nebo jako `back` či `front`. Příslušná dvojstrana musí být v plánu i s prázdným seznamem. Při opakování stejné verze nastav u dalších umístění `repeat` na true.
- `box` udává [x,y,šířka,výška] v mm od levého horního rohu celé dvojstrany. U ALB15 má vnitřek 410 × 270 mm, obálka 427,5 × 275 mm. Pro tuto konzervativní sazbu s bílým okrajem se nechává uvnitř alespoň 8 mm od vnějších hran a 14 mm od osy hřbetu na každé straně, na deskách 15 a 20 mm. Jsou to pracovní hodnoty tohoto skriptu. Výrobní linie zkontroluj v CEWE.
- Skript vyplní rámeček bez deformace a posune výřez od středu jen tolik, aby zachoval chráněná místa. `pad` je rezerva v rámečku, výchozí 3 mm. Volitelný `focus` je podíl přebývající šířky a výšky odříznutý vlevo a nahoře, od 0 do 1. Konflikt řeš přednostně změnou poměru stran rámečku, ne zrušením ochrany.

## Provedení pro panorama

```sh
python3 -B "$SKILL/scripts/book.py" "$SKILL/assets/Panorama38.mcfx"
python3 -B "$SKILL/scripts/book.py" "$SKILL/assets/Panorama38.mcfx" plan.json --build Navrh.mcfx
```

První příkaz vypíše strukturu. Druhý vytváří nový soubor v existující místní složce s podporou pevných odkazů. Do nového kontejneru vkládá celé JPEG včetně telefonních MPO jako upravitelné objekty. Nepřepisuje existující výstup. Původní snímky mohou obsahovat soukromá metadata. Návrh otevři v CEWE, u ALB15 doplň texty a hřbet, zkontroluj skutečné výřezy. Po uložení a novém načtení spusť nad výsledkem kontrolu.

```sh
python3 -B "$SKILL/scripts/book.py" Navrh.mcfx plan.json --saved
```

Ověřují se vložené bajty podle SHA-256, pozice, výřez, stav laboratorní korekce a uložené skóre rozlišení. `--saved` používá jako přísný cíl skóre 1, jiná hodnota vyžaduje posouzení. Chybějící skóre může znamenat, že CEWE ještě projekt neuložilo. Ruční posun fotografie vyžaduje ověření záměru a aktualizaci plánu. Volná kompozice, text, viditelnost tváří a skutečná výroba vyžadují samostatnou vizuální kontrolu.

Zjištěná zvláštnost tohoto souboru je společné uložení obou stran na prvním prvku dvojstrany, včetně první strany u předsádky. Nespoléhej na číslo prvku XML. Při zkoušce CEWE snímky na nesprávných prvcích po uložení odstranilo. Při odlišné struktuře se vrať do editoru.
