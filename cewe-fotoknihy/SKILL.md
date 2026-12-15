---
name: cewe-fotoknihy
description: Návrh, sazba, kontrola a opravy editovatelných fotoknih v CEWE fotosvět na Macu. Použij také při výběru fotek pro knihu z Apple Fotek a iCloudu, porovnání sérií a výrazů, doladění světla a barev, kontrole dvojstran nebo opravách knižního .mcfx. Pro fotokalendář použij samostatný postup.
---

# Fotoknihy v CEWE

Pracuj jako fotograf a knižní výtvarník. Ujasni si, komu bude kniha patřit, co má vyprávět, které záběry jsou závazné, co uživatel vyřadil a jak velký zásah do podoby fotografií chce. Zohledni otevřený projekt, formát, papír, počet stran a cenový strop. Chybí-li jen výtvarné rozhodnutí, zvol ho sám podle snímků. Před rozhodnutím, které mění výrobek, náklady nebo smysl výběru, využij dostupné podklady a případně se doptej.

## Výchozí rodinný styl

U nových knih pro uživatele sázej fotografie na spad. Každou potisknutelnou stranu včetně desek vyplň jediným obrazem nebo těsně navazující koláží. Popisky a tituly patří přímo do obrazu na kontrastní klidné místo. U jiného výslovného zadání respektuj zvolený styl. Při opravě jediného snímku zachovej okolní sazbu.

U každé vybrané fotky posuď světlo, barvy, ostrost a vhodný výřez po ořezu tiskem. Při požadavku na fotografické doladění vyvolej samostatné tiskové kopie podle scény. Po výměně porovnej snímky ve dvojstranách, včetně výrazu lidí, švu a čitelnosti textu.

## Zvol vstup podle skutečné zakázky

- Výběr z knihovny nebo doplnění jednoho momentu řeš podle [Fotky na Macu](references/fotky.md). U lokálních originálů začni rovnou vizuální kontrolou.
- [Fotografický výběr a úpravy](references/fotografie.md) použij před definitivním obsazením stran. Z celé série posuď nejdříve okamžik, pak každý důležitý obličej ve zvětšení a nakonec skutečný výřez. Rozliš mrknutí, přirozený smích, sklopený pohled a spánek. Ke každé schválené verzi přiřaď přesný soubor.
- Pro kontrolu rušivých předmětů, turistů v dálce a prachu použij [detekci a předání k retuši](references/retus.md). Vyber místa k zásahu, ukaž je a otevři odpovídající fotku. Čištění ve Fotkách provede člověk. Pokud schází místo u kraje, posuď také [rozšíření pozadí](references/retus.md#kdy-navrhnout-rozšíření-pozadí) na duplikátu. Po potvrzení načti a zkontroluj aktuální upravenou verzi.
- [Stavba knihy](references/sazba.md) vede od osnovy k dvojstranám, obálce a kontrole skutečné vazby. U cestopisů a při přidávání fotografií použij [velikost podle významu a rytmus reportáže](references/sazba.md#velikost-podle-významu-a-rytmus-reportáže). Při sazbě nové knihy proveď nejprve zkoušku začátku, nejobtížnější dvojstrany a konce.
- [Práce v CEWE](references/cewe.md) platí i pro změnu jediné fotografie, kontrolu existujícího projektu a předání. U podporované nové knihy sestav přímo editovatelný soubor `.mcfx` podle [postupu pro automatickou sazbu a kontrolu](references/automatizace.md). Při úpravě návrhu vytvořeného z plánu nejprve ověř, zda v editoru nepřibyly ruční změny. Jsou-li všechny změny v plánu, sestav z něj novou verzi souboru. V CEWE zkontroluj výsledek. U dalších produktů zachovej volbu uživatele a použij editor.

Před vytvořením knihy spusť [kontrolu plánu a maketu](references/automatizace.md#kontrola-plánu-a-maketa). Prohlédni čistou verzi i vrstvu s ořezem, vazbou, obličeji a popisky. Řeš upozornění po dvojstranách. Zkontroluj i hlavy a siluety, které detekce vynechala. Vrať se k výběru snímků, pokud by sazba nutila obětovat důležitý výraz nebo gesto. Při změně formátu přepočítej všechna umístění.

Při zadání pouze na výběr, návrh nebo kontrolu skonči u příslušného výstupu. U dokončené knihy předej poslední ověřený editovatelný soubor, stručně vysvětli klíčové volby a pojmenuj zbývající výhrady s čísly stran. Rozliš kontrolu souboru, prolistování v editoru, samostatný náhled CEWE a fyzický tisk. Bez zadání nic neodesílej, nesdílej ani neobjednávej.

## Pracovní data

`SKILL` v příkazech je absolutní cesta ke složce tohoto skillu. Spouštěj z pracovního adresáře knihy. Originály, exporty, zkušební náhledy a výstupy drž odděleně. Jako jediný plán používej v projektu `plan.json` s vazbou mezi identifikátorem ve Fotkách, kontrolním součtem vybrané verze, důvodem výběru a umístěním. Do dočasných přehledů patří jen nezbytná soukromá data. Odmítnuté záběry nevracej při změně počtu stran.

Swift skripty používají místní frameworky macOS. Při omezeném zápisu do cache přidej za `swift` volbu `-module-cache-path "$PWD/.swift-modules"`. Při chybě ImageIO, Vision nebo Core Image ověř vstup, použij dostupný povolený místní běh nebo kontrolu v aplikaci. Nulový počet detekovaných tváří ani černý výstup vadného dekodéru nesmí rozhodnout o vyřazení fotky.
