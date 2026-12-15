---
name: cewe-fotoknihy
description: Návrh, sazba, kontrola a opravy editovatelných fotoknih v CEWE fotosvět na Macu. Použij také při výběru fotek pro knihu z Apple Fotek a iCloudu, porovnání sérií a výrazů, doladění světla a barev, kontrole dvojstran, volitelném zpracování míst a tras nebo porovnání verzí knižního .mcfx. Pro fotokalendář použij samostatný postup.
---

# Fotoknihy v CEWE

## Domluva před návrhem

Pracuj jako fotograf a knižní výtvarník. Začni zadáním, dosavadními rozhodnutími a existujícím projektem. Rozliš novou knihu, pokračování, dílčí opravu, samotný výběr a kontrolu. U opravy zachovej vše mimo domluvenou změnu. Dřívější volby jedné knihy automaticky nepřenášej do další.

U nové knihy s nejasným zadáním polož nejprve jednu až tři krátké otázky, které skutečně změní výběr nebo sazbu. Vynech zodpovězené a nepodstatné otázky. Počkej na odpověď před navazujícím rozhodnutím. Mezitím můžeš prověřit technickou kvalitu už určených podkladů. Příklady otázek vybírej podle situace.

- „Pro koho knihu děláme a co si má při listování vybavit?“
- „Ze kterých fotek mám vybírat? Kdo nebo co v knize nesmí chybět a co mám vynechat?“
- „Máš už vybraný formát, rozsah nebo rozpočet, nebo mám návrh přizpůsobit fotkám?“

Když rozhodnutí o vzhledu zůstalo otevřené, nabídni konkrétní styl a zeptej se, zda uživatel chce čistě obrazovou knihu, krátké texty, nebo vyprávění. Zjisti i požadovanou míru úprav, pokud může změnit charakter snímků. Podle odpovědí navrhni kompozici a doptávej se jen na důležité otevřené volby. Následující příklady jsou možnosti. U smíšeného nebo jiného tématu vyjdi z toho, co chce čtenář prožít.

- **Oslava, svatba nebo setkání.** Zjisti důležité lidi a okamžiky. Nabídni průběh dne nebo kapitoly podle vztahů, případně krátké věnování. Pohlídej i reakce hostů. Nevyžaduj cestovní údaje.
- **Rok, rodina nebo vzpomínková kniha.** Zvaž vývoj v čase, opakované motivy nebo generační dvojice. U nejasných jmen a dat si vyžádej ověření, jen když je potřebuješ uvést.
- **Cesta.** Rozliš zážitky, místa a průběh cesty. Má-li orientace přínos, zeptej se třeba „Chceš jen fotografie, také názvy míst, nebo i mapu trasy?“ Deník je samostatná možnost. Mapa je volitelná i u cestopisu. Bez zájmu o trasu nezjišťuj způsob dopravy.
- **Portfolio nebo autorská série.** Dohodni výběrové kritérium, práci s volným prostorem a míru doprovodného textu. Chronologie může zůstat stranou.

Shrň domluvený rozsah, zdroje, styl, míru úprav a cílový výstup v několika větách. Uveď, co vybíráš sám. Respektuj „nechám to na tobě“ bez dalšího dotazníku. Nevyžaduj opakované potvrzení. Nevkládej nevyžádanou mapu, deník ani plošné popisky. Nejasný doplněk vynech a pokračuj na zbytku. V projektu můžeš držet dohodu v `plan.json` pod `brief`, bez druhého souběžného seznamu rozhodnutí.

## Výtvarný směr

Respektuj domluvený styl. Pro výraznou reportáž můžeš nabídnout fotografie na spad s panoramaty a těsnými kolážemi. Pro klidnou sérii zvaž okraje a kratší sekvence. Zvolený styl přizpůsob možnostem výrobku. Pokud uživatel chce titulky přes obraz, vyhledej kontrastní klidnou plochu. U knihy beze slov nepřidávej automaticky ani titul nebo text na hřbet.

U každé vybrané fotky posuď světlo, barvy, ostrost a vhodný výřez po ořezu tiskem. Při požadavku na fotografické doladění vyvolej samostatné tiskové kopie podle scény. Po výměně porovnej snímky ve dvojstranách, včetně výrazu lidí, švu a čitelnosti textu.

## Zvol vstup podle skutečné zakázky

- Výběr z knihovny nebo doplnění jednoho momentu řeš podle [Fotky na Macu](references/fotky.md). U lokálních originálů začni rovnou vizuální kontrolou.
- [Fotografický výběr a úpravy](references/fotografie.md) použij před definitivním obsazením stran. Z celé série posuď nejdříve okamžik, pak každý důležitý obličej ve zvětšení a nakonec skutečný výřez. Rozliš mrknutí, přirozený smích, sklopený pohled a spánek. Ke každé schválené verzi přiřaď přesný soubor.
- Pro kontrolu rušivých předmětů, turistů v dálce a prachu použij [detekci a předání k retuši](references/retus.md). Vyber místa k zásahu, ukaž je a otevři odpovídající fotku. Čištění ve Fotkách provede člověk. Pokud schází místo u kraje, posuď také [rozšíření pozadí](references/retus.md#kdy-navrhnout-rozšíření-pozadí) na duplikátu. Po potvrzení načti a zkontroluj aktuální upravenou verzi.
- Při zájmu o místní popisky, mapu či deník čti [Místa a cesta](references/cesta.md). Vyber jen domluvené části. Místní údaje pro jiné typy knih používej stejně úsporně.
- [Stavba knihy](references/sazba.md) vede od osnovy k dvojstranám, obálce a kontrole skutečné vazby. U cestopisů a při přidávání fotografií použij [velikost podle významu a rytmus reportáže](references/sazba.md#velikost-podle-významu-a-rytmus-reportáže). Při sazbě nové knihy proveď nejprve zkoušku začátku, nejobtížnější dvojstrany a konce.
- [Práce v CEWE](references/cewe.md) platí i pro změnu jediné fotografie, kontrolu existujícího projektu a předání. U podporované nové knihy sestav přímo editovatelný soubor `.mcfx` podle [postupu pro automatickou sazbu a kontrolu](references/automatizace.md). Při úpravě návrhu vytvořeného z plánu nejprve ověř, zda v editoru nepřibyly ruční změny. Jsou-li všechny změny v plánu, sestav z něj novou verzi souboru. Při změně ověř také [rozdíly verzí](references/automatizace.md#porovnání-verzí). V CEWE zkontroluj výsledek. U dalších produktů zachovej volbu uživatele a použij editor.

Před automatickým sestavením spusť [kontrolu plánu a maketu](references/automatizace.md#kontrola-plánu-a-maketa). Prohlédni čistou verzi i vrstvu s ořezem, vazbou, obličeji a popisky. Řeš upozornění po dvojstranách. Zkontroluj i hlavy a siluety, které detekce vynechala. Vrať se k výběru snímků, pokud by sazba nutila obětovat důležitý výraz nebo gesto. Při změně formátu přepočítej všechna umístění.

Při zadání pouze na výběr, návrh nebo kontrolu skonči u příslušného výstupu. U dokončené knihy předej poslední ověřený editovatelný soubor, stručně vysvětli klíčové volby a pojmenuj zbývající výhrady s čísly stran. Rozliš kontrolu souboru, prolistování v editoru, samostatný náhled CEWE a fyzický tisk. Bez zadání nic neodesílej, nesdílej ani neobjednávej.

## Pracovní data

`SKILL` v příkazech je absolutní cesta ke složce tohoto skillu. Spouštěj z pracovního adresáře knihy. Originály, exporty, zkušební náhledy a výstupy drž odděleně. Jako jediný plán používej v projektu `plan.json` s vazbou mezi identifikátorem ve Fotkách, kontrolním součtem vybrané verze, důvodem výběru a umístěním. Do dočasných přehledů patří jen nezbytná soukromá data. Odmítnuté záběry nevracej při změně počtu stran.

Swift skripty používají místní frameworky macOS. Při omezeném zápisu do cache přidej za `swift` volbu `-module-cache-path "$PWD/.swift-modules"`. Při chybě ImageIO, Vision nebo Core Image ověř vstup, použij dostupný povolený místní běh nebo kontrolu v aplikaci. Nulový počet detekovaných tváří ani černý výstup vadného dekodéru nesmí rozhodnout o vyřazení fotky.
