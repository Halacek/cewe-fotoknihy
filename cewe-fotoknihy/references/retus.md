# Kontrola drobných rušivých míst a retuš

Spusť kontrolu nad plnorozměrovým RGB JPEGem přesně té verze, která má jít do knihy. Na náhledu celé fotky mohou zaniknout malí lidé, drobné odlesky a skvrny. Z přehledu posuzuj označená místa v plné velikosti, potom jejich viditelnost ve skutečném tiskovém výřezu a smysl v celé scéně. Kontrolu proveď také ručně ve světlých plochách, podél vzdálených hran a obzoru.

```sh
python3 "$SKILL/scripts/retouch.py" --out retus-kontrola tisk/zaber-1.jpg tisk/zaber-2.jpg
```

Použij Python 3 s balíky Pillow a NumPy. Složka zadaná přes `--out` musí být nová a její nadřazená složka musí existovat. Otevři `index.html`. Přehled uvádí pozici v orientovaném snímku a má očíslované výřezy PNG v původním rozlišení. Pro prohlídku 1:1 použij zobrazení ve skutečné velikosti. Kruh ukazuje okolí kontrastního bodu. Poloha i příslušný rozměr snímku platí po orientaci EXIF.

Skript hledá světlé a tmavé kompaktní detaily podle místního kontrastu a textury. Rozptýlené tmavé skvrny hodnotí podle tvaru, změny jasu kolem středu a malé ostrosti. Výchozí počet je nejvýše 12 výřezů pro každou ze tří skupin a samostatně pro kraje na snímek. Pro delší prohlídku použij `--limit`. Jde o kandidáty k prohlédnutí. Může se označit větev, stín, zvlněný písek nebo součást zamýšleného motivu. Slabé a maskované detaily, objekty mimo hledané velikosti mohou uniknout. Počet kandidátů vyjadřuje výsledek heuristiky, jejíž měřítka jsou v pixelech zdroje. Přehled obsahuje obsah snímků a patří mezi místní pracovní podklady.

## Kontrola podle finální sazby

```sh
python3 "$SKILL/scripts/retouch.py" --out retus-plan --project sablona.mcfx --plan plan.json
```

Tento režim načte geometrii přes `layout.plan_for`, ověří otisky zdrojů a kontroluje každé umístění zvlášť, včetně opakovaných fotografií. Nekombinuje se s pozičními JPEGy. Modrý obdélník ukazuje část zdroje viditelnou po čistém ořezu stránky a omezení rámem. Kandidáty, jejichž celé kontrolní okolí leží mimo výřez, vynechá před omezením počtu. Kontrastní skóre násobí velikostí kontrolního okolí v tisku do 1 mm. Nad touto velikostí rozhoduje kontrast. Jde o prioritu kontroly, nikoli měření skutečné velikosti vady. U výřezů uvádí průměr kontrolního okolí v milimetrech.

Samostatná skupina krajů zachycuje kandidáty do 56 pixelů od hran viditelného výřezu (bez plánu od hran zdroje). Detektor doplňuje kontext replikací krajních pixelů, aby nevyřazoval celý pás u okraje. Tento kontext může měnit skóre a nenahrazuje ruční prohlídku všech hran. Nulový výsledek není potvrzení čistoty. Skupina krajů může opakovat kandidáty z ostatních skupin. Tiskové milimetry jsou výpočtem z plánu, nikoli ověřením skutečného tisku nebo ztráty obrazu ve vazbě.

## Předání člověku a návrat do sazby

1. Ověř, zda je detail skutečně rušivý a zda patří do viditelné části. Vzdálený člověk může dát krajině měřítko. Neodstraňuj automaticky lidi, zvěř, větve ani text. Připrav přehled původního místa ve zvětšení s krátkým popisem polohy. Ukaž jen potvrzené kandidáty.
2. Použij přesné UUID z indexu Fotek a ověř původní název. Příkaz `show` zobrazí položku. Člověk v aplikaci Fotky provede vlastní čištění přes Upravit → Nástroje → Vyčistit a potvrdí Hotovo. [Návod Apple](https://support.apple.com/cs-cz/guide/photos/pht5c38b77c5/mac) popisuje také retušovací štětec. AppleScript neřídí tahy štětce. Během čekání pokračuj na jiných stranách.
3. Teprve po potvrzení vyexportuj aktuální snímek do nové prázdné složky. Pro upravenou verzi nepoužívej export neupraveného originálu. Pro dávky a alternativní získání dat viz [Fotky na Macu](fotky.md).

```sh
osascript "$SKILL/scripts/cleanup.applescript" show "$UUID" "$ORIGINAL_NAME"
# Po potvrzení úpravy
mkdir "$PWD/po-retusi"
osascript "$SKILL/scripts/cleanup.applescript" export "$UUID" "$ORIGINAL_NAME" "$PWD/po-retusi"
```

4. Zkontroluj rozměry, orientaci a stejná místa 1:1. Porovnej návaznost horizontu, kůru, stíny, opakované struktury a případný nový artefakt. Nový otisk nestačí jako doklad odstranění objektu. Pokud zmizel důležitý detail, ukaž ho uživateli před dalším zásahem. Schválený export použij jako zdroj tiskové kopie, zkontroluj barvy a ostrost a vlož její SHA-256 do plánu. Vygeneruj nový náhled dvojstrany. Kontrolní výřezy, UUID a rodinné fotografie zůstanou v pracovním projektu.

## Kdy navrhnout rozšíření pozadí

Pokud vhodný poměr stran chybí, ukaž nejdříve lepší výřez, posunutí spoje, vyšší políčko nebo sousední snímek. Změř chybějící prostor v milimetrech na stránce. Pro odhad potřebných pixelů vyděl milimetry hodnotou mm/px v přehledu. Po změně poměru stran měř znovu, protože se může změnit měřítko.

Rozšíření (Extend) nabídni u klidného pozadí, např. písku, vody nebo oblohy, pokud pomůže udržet celý motiv, uvolnit prostor pro pohled nebo umístit titulek. Jde o generativní zásah Apple Intelligence. Pro dokumentární záběry a při zákazu generativních úprav zůstaň u původních obrazových dat. Nezachraňuj tak chybějící anatomii, obličeje, části zvířat, text, stavby ani další podstatné události scény.

1. Ukaž původní a navrhovaný rám. Pojmenuj hranu, rozsah a důvod. Při ruční úpravě pracuj s duplikátem a poznamenej jeho vlastní UUID. Dostupnost nástroje ověř na daném Macu.
2. Člověk ve Fotkách zvolí Upravit → Nástroje → Extend, vytáhne jen potřebný okraj, prohlédne si výsledek a potvrdí ho. Viz [postup Apple](https://support.apple.com/guide/photos/crop-extend-reframe-straighten-photos-videos-pht13f0918f0/mac).
3. Převezmi aktuální verzi duplikátu stejným postupem jako po čištění. Ulož vazbu ke zdroji, druh zásahu a výsledek schválení. Na 100 % ověř původní obsah, novou hranu, perspektivu, světlo, odrazy a opakující se vzory. Při pochybnosti vrať původní variantu.
4. Z nového exportu vytvoř nový proof, přeměř chráněné oblasti a potvrď výrazy. Staré normalizované souřadnice po změně plátna neplatí. Znovu ověř rozlišení, vazbu i obě sousední strany. Přidané pixely nezlepší detail původního motivu.
