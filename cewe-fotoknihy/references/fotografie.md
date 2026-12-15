# Výběr a zpracování

## Od scén k záběrům

1. Rozděl materiál po scénách podle obsahu, místa, světla a času. Udržuj původní názvy i cesty. Sdruž duplikáty podle celého SHA-256 a zvlášť porovnej různé exporty a podobné kompozice. Snímky z různých telefonů mohou mít stejný název i jinak nastavené hodiny. Přednost dej nejlepšímu dostupnému zdroji, porovnej i uživatelský ořez. Z času stažení neurčuj děj.
2. Při velkém počtu použij `swift "$SKILL/scripts/proof.swift" --overview prvni-vyber soubory/*.jpg`. Na listu je až dvacet snímků bez detekce obličejů. Zahrň všechny relevantní přípony. Z každé situace podrž kandidáty včetně sousedních záběrů. Uveď, co se nepodařilo načíst.
   Pro náhledy a exporty z Fotek použij `--index kandidati/index.json` nebo `--index plne/export.json` bez seznamu souborů. Nástroj použije opravená data Fotek, sdruží skutečné série podle `burst_id` a ověří UUID v cestě. Podrobnosti a příkazy jsou v [získání fotografií](fotky.md#čas-série-a-úpravy).

3. Pro druhé kolo pošli vedle sebe nejlepší varianty ve skutečném rozlišení. Zadej explicitní cesty ve správném pořadí do nové složky. Volba `--chronological` je seřadí podle místního EXIF času. Chybějící časy jsou poslední a shody zachovávají vstupní pořadí. Nejdřív sjednoť čas fotoaparátů a časová pásma. Sérii určuje kontext a `burst_id` v exportním přehledu, nikoli samotná blízkost časů.

```sh
swift "$SKILL/scripts/proof.swift" detail "foto/prvni.jpg" "foto/druha.jpg"
```

U vzdálených tváří a větších skupin přidej v druhém kole `--tiles`. Po kontrole celku prohledá překrývající se části plného obrazu a spojí pravděpodobně totožné detekce. Je pomalejší, může najít jeden obličej dvakrát i některé přehlédnout. Výsledky porovnej s obrazem a znovu přiřaď čísla. Volby pro tváře nekombinuj s `--overview`.

Volba `--faces-1to1` navíc uloží každý nalezený obličej jako samostatný PNG bez změny rozlišení. Položky `faceFiles` v JSON odkazují na výřezy. Otevři je při 100 %, protože list může tvář zmenšit nebo zvětšit. Detekce není úplná inventura lidí.

`frames-*.png` ukazují celek, `faces-*.png` detaily z originálů. Nejprve otevři všechny listy celků, pak všechny listy tváří. V `proof.json` je mapování pořadí, názvu, SHA-256, rozměru po orientaci, dostupného EXIF, varování a nalezených tváří zleva doprava. Zkontroluj počet viditelných tváří proti výřezům. Apple Vision dává obdélníky, nerozhoduje o otevřených očích. U profilů, malých postav, brýlí, okrajů a překrytí otevři ručně detail v měřítku 1:1. Pokud z detailu stav nepoznáš, uveď nejistotu, použij čitelnější variantu nebo si vyžádej rozhodnutí u nenahraditelného momentu.

### Co rozhoduje mezi dvěma snímky

- Porovnávej stejnou osobu napříč sérií. U skupiny postupuj od kraje ke kraji včetně zadní řady. Hledej mrknutí jen jednoho oka, řeč uprostřed slabiky, ztuhlý úsměv, zakrytí, rušivé odrazy a nechtěné pohybové rozmazání. U slavnostního portrétu dej přednost variantě, kde se každému podařil výraz. U reportáže může být pohled na druhého člověka důležitější než pohled do objektivu. Zavřené oči během spánku či objetí mohou nést příběh.
- V plném měřítku kontroluj kresbu na bližším oku, druhém plánu skupiny, prstech a hlavním předmětu. V cílové velikosti ověř, zda je gesto čitelné. Rozlišení souboru nezaručuje zaostření na správnou osobu. Mírně měkký neopakovatelný záběr může obstát menší. U běžného záběru se špatným výrazem nebo výrazným pohybem použij alternativu.
- Posuď také pozadí, svislice, horizont a optické dotyky. Dej přednost variantě s čistou siluetou, prostorem pro pohled a přirozeným gestem. Při výběru do makety porovnej konkrétní plánovaný poměr stran. U podepisování může tvář a ruka s perem potřebovat široký obraz, i když portrétní výřez působí líbivěji.
- Ulož výsledek k přesné verzi. Neskládej tváře z různých fotek ani uměle neotvírej oči. Po výměně nebo korekci porovnej novou verzi znovu včetně ostatních osob.

## Úprava podle konkrétního záběru

Začni jedním referenčním snímkem pro každé světlo. Správně působící fotku ponech. Oprav barevný nádech podle známého neutrálního místa a pleti, zachovej teplo západu slunce. Uprav expozici podle hlavního motivu. Zkontroluj kresbu na čele a světlém oblečení i v tmavých vlasech. Stáhni jen potřebná světla, stíny otevírej s ohledem na šum. Až potom dolaď kontrast a sytost. U rozdílného světla na tváři a v pozadí zvaž místní korekci v editoru, který ji podporuje. Ztracené detaily přepalu nelze spolehlivě získat z bílého JPEG.

Pole `sourceProfile` eviduje název vstupního ICC profilu, případně `unspecified`. Náhledové listy jsou sRGB. Chybějící profil není důkaz sRGB.

V `tones` jsou orientační percentily jasu 0–255 ze zmenšeného sRGB obrazu, procento téměř černých pixelů a procento pixelů s alespoň jedním kanálem u horní meze. Porovnej stejnou scénu před a po. Větší změnu přezkoumej vizuálně, zejména červený kanál v pleti, světla na tvářích a syté látky. Tmavá scéna ani odlesk nejsou samy o sobě chyba. Viz [práce s tonalitou a vyvážením bílé](https://helpx.adobe.com/lightroom-classic/desktop/process-and-develop-photos/image-tone-color.html).

### Vzhled série

Při práci podle fotografických referencí vyhledej stejné místo a pokud možno podobnou denní dobu. Porovnej směr světla, rozhraní prostředí, kresbu stínů a vzájemný poměr barev. Zachovej skutečné podmínky v uživatelově záběru. Například u oslavy při svíčkách zachovej teplou atmosféru a hlídej kresbu v tvářích i ve světlé polevě. V poušti vycházej z rozdílu mezi světlým jílem, tmavými kmeny a červenou dunou. Modrý ranní stín nevytvářej uměle v poledním světle. U dun při oceánu posuzuj zvlášť zlatý písek, mořský opar a příboj. Snímky z internetu slouží jako vodítko. Do knihy vkládej uživatelovy záběry.

### Místní nedestruktivní zpracování na vyžádání

Pro úpravy přímo v CEWE použij [editor](cewe.md). Když máš zpracovat tiskové kopie pomocí lokálního nástroje, `develop.swift` přes Core Image načte JPEG či HEIC s orientací, zachová velikost a vyrobí nový sRGB JPEG v kvalitě 0,97 bez kopírování původních metadat. Jde o globální korekce pro SDR. U RAW, HDR, průhlednosti nebo již upravené fotografie s důležitou maskou zvol odpovídající export a vizuálně ověř převod. Neprováděj převod barev pouhým přiřazením jiného profilu.

```sh
swift "$SKILL/scripts/develop.swift" "foto/druha.jpg" "tisk/druha-v1.jpg" '{"ev":0.15,"highlights":0.18,"shadows":0.08}'
swift "$SKILL/scripts/proof.swift" porovnani "foto/druha.jpg" "tisk/druha-v1.jpg"
```

Příklad demonstruje malou korekci v protisvětle. Žádný recept nepoužívej automaticky na celou zakázku. Adresář cíle musí existovat a podporovat pevné odkazy. Vždy vycházej z původního zdroje. Ulož do plánu zdrojový otisk, přesný recept, otisk výsledku a důvod. Ponech vybranou verzi s lepším výsledkem při stejné velikosti. Ostatní zkoušky nedávej do výběru.

- `ev` mění expozici ve stupních, `shadows` přidává kresbu ve stínech a `highlights` tlumí světla. Oba poslední parametry rostou od nuly do jedné.
- `temperature` a `tint` nastavují cílovou neutrální hodnotu filtru vůči 6500 a 0. Nejde o změřené nastavení fotoaparátu. Zkontroluj směr účinku na pleti. `contrast` a `saturation` mají neutrální hodnotu 1.
- `sharpness` je intenzita jasového doostření. Přidávej ji jako poslední, jen když je v podkladu kresba. Při světlém lemu kolem vlasů, zvýraznění pórů nebo šumu uber. Nedělej opakované JPEG exporty. Při porovnání dvojstrany hlídej přirozený rozdíl mezi prostředími i konzistentní vzhled stejné osoby.
- U externě upravené kopie vypni laboratorní korekci pro danou fotografii a ověř ji i po vložení. [CEWE doporučuje vypnout další optimalizaci u externích úprav](https://www.cewe.co.uk/service/faqs.html).

Prázdný recept `{}` znamená neutrální převod do sRGB bez výtvarné křivky. Syntetický šedý klín včetně JPEG exportu ověřuje test `tests/check_tone.py` v toleranci jednoho stupně. To neprokazuje věrnost HDR nebo neznačeného vstupu. Výstup příkazu uvádí vstupní profil a cílové sRGB.

### Jemné tonální a barevné řízení v develop.swift

Měkkou křivku zapni výslovně `"softRoll":1`. Pro reprodukci starších receptů s některým z ovladačů `blackPoint`, `whitePoint`, `lift`, `vibrance`, `amber`, `blue`, `neutral`, `warmth` přidej tuto volbu. Dříve se zapínala skrytě. Samotné expoziční recepty ji dříve nepoužívaly. Hodnota 0 křivku vypíná. Před schválením porovnej stejné osoby a krajinu se sousedními snímky, zvlášť světlé oblečení a tmavou srst.

Doplňkové ovladače pracují v sRGB před doostřením. Hodnoty `blackPoint` a `whitePoint` jsou body jasu na stupnici 0–255. Ve výchozím stavu se krajní hodnoty omezí na rozsah 0–1. Vyšší první a nižší druhá hodnota zvýrazní kontrast zamlžené krajiny. `lift` zesvětlí hlavně stíny, `vibrance` posiluje především méně syté barvy. `amber` posouvá výrazné teplé odstíny k rezavé pro kladné hodnoty a ke zlaté pro záporné. `blue` řídí sytost studených tónů, `neutral` tlumí nádech světlých málo sytých ploch a `warmth` mění teplotu středních tónů. Rozsahy ověř v definici Recipe. Pro cílené doladění krajiny chraň pleť, odlesky, bílou i jemný přechod oblohy. Barevný výběr nerozlišuje člověka od písku podobné barvy. Zkontroluj také detaily na 100 % a histogramy po exportu. Pro dávky zkompiluj nástroj jednou pomocí `swiftc -O "$SKILL/scripts/develop.swift" -o ./develop` a předávej každé fotce vlastní recept.
