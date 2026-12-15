# Fotoknihy v CEWE pro Codex na Macu

Český skill pro Codex na Macu pomáhá s výběrem snímků, přípravou tiskových kopií a sazbou editovatelné fotoknihy. U nové knihy nejprve vyjasní záměr a respektuje zadaná rozhodnutí. Dokáže se také omezit na kontrolu nebo opravu jediné stránky.

**[Stáhnout instalační ZIP](https://github.com/Halacek/cewe-fotoknihy/releases/latest/download/cewe-fotoknihy.zip)** · [Všechna vydání](https://github.com/Halacek/cewe-fotoknihy/releases) · [Jak skill pracuje](cewe-fotoknihy/SKILL.md)

## Jak začít

1. Připrav si Codex a český CEWE fotosvět na Macu. Pro skripty potřebuješ Python 3.11 nebo novější, Pillow 10.1+, NumPy a ReportLab. Pro kontrolu a vyvolání fotografií se používá Swift z Xcode Command Line Tools. Pro výběr z Apple Fotek se hodí nástroj [osxphotos](https://rhettbull.github.io/osxphotos/). Začít můžeš i složkou vlastních fotografií.
2. Rozbal instalační ZIP. Ve Finderu stiskni ⌘⇧G a přejdi do `~/.codex/skills/`. Pokud složka chybí, vytvoř ji. Vlož sem rozbalenou složku `cewe-fotoknihy`. Výsledná cesta má být `~/.codex/skills/cewe-fotoknihy/SKILL.md`. Při aktualizaci si vlastní změny předem zazálohuj mimo složku skills.
3. Znovu spusť Codex. Otevři samostatnou pracovní složku a zkus třeba toto zadání.

> Použij $cewe-fotoknihy. Z fotek ve složce Výlet navrhni knihu A4 panorama na 38 stran. Vyber z každé série nejlepší výraz. Ukaž mi obálku, jednu klidnou a jednu akční dvojstranu. Před dokončením mi ukaž místa k retuši. Originály zachovej a nic neobjednávej.

## Co přináší verze 1.3.0

- [Krátká domluva na začátku](cewe-fotoknihy/SKILL.md#domluva-před-návrhem) se řídí námětem a tím, co už víme. U oslavy může být důležité, kdo na fotkách nesmí chybět. U portfolia může mít přednost obrazový rytmus a volný prostor.
- [Místa, mapa a deník](cewe-fotoknihy/references/cesta.md) se volí samostatně. Na přání lze ověřit počet popisků na stránce, přiřadit fotografie k místům podle času a GPS nebo zpracovat jízdu autem, pěší výlet, plavbu i let. Pro knihu beze slov se tyto kroky přeskočí.
- [Porovnání verzí](cewe-fotoknihy/references/automatizace.md#porovnání-verzí) odhalí změny fotek, ořezů, kompozice, textu i hřbetu. Může ověřit, že zásah zůstal na domluvených dvojstranách.

Pro výpočet trasy po místních silničních datech je navíc potřeba `pyshp>=3`. Pro porovnání pixelů dvou PDF slouží `pypdfium2`. Oba balíčky jsou volitelné. Instaluj je jen do zvoleného pracovního prostředí podle použité funkce. Mapa je rekonstrukcí pro ilustraci. Uvedené spojnice neprokazují skutečný průjezd každou odbočkou.

## Příklady zadání

> Chci knihu z oslavy sedmdesátin pro tátu. Pomoz mi nejprve vybrat, které momenty a lidi zdůraznit.

> Z alba Léto udělej knihu beze slov. Formát vyber podle fotek.

> Chci knihu z výletu. Na každé straně stačí název místa, u panoramatu společný. Mapu mi ukaž zvlášť, do knihy ji zatím nevkládej.

## Cestopis a rodinná reportáž

Při rozšíření knihy můžeš zadat třeba toto.

> Zachovej počet stran a velká panoramata. Vyber pár scén, u kterých mi chybí průběh události. Ukaž mi původní i bohatší sazbu vedle sebe. Ponech jen snímky, které vyprávějí něco dalšího.

[Jak se určuje velikost fotek a rytmus kapitoly](cewe-fotoknihy/references/sazba.md#velikost-podle-významu-a-rytmus-reportáže)

## Co přináší verze 1.2

- [Maketa a kontrola tisku](cewe-fotoknihy/references/automatizace.md#kontrola-plánu-a-maketa) používají stejné výřezy jako zápis do CEWE. V PDF lze zobrazit přesah, přehyb a riziková místa.
- [Výběr z Fotek](cewe-fotoknihy/references/fotky.md) drží série pohromadě. U skupin se zaznamenává rozhodnutí pro každou důležitou tvář. [Tiskové kopie](cewe-fotoknihy/references/fotografie.md) mají samostatný neutrální převod.
- [Rušivé detaily a rozšíření pozadí](cewe-fotoknihy/references/retus.md) se řeší podle finálního výřezu. Čištění i volitelný Extend provádí člověk ve Fotkách.

Před novým sestavením staršího plánu doplň záznamy o tvářích a panoramatech podle [příkladu](cewe-fotoknihy/references/automatizace.md). Při opakovaném vyvolání staršího receptu ověř nastavení `softRoll`. Původní soubory ponech stranou.

## Co si pohlídat

- **Výběr a ořez.** Skill připraví přehledy a detaily tváří. Výraz a kompozici posuzuje agent vizuálně. Kontrola výřezu vychází z nalezených tváří a ručně označených motivů. U zvířat je třeba označit celou siluetu.
- **Čištění.** Skript vyhledá podezřelé detaily a vytvoří místní přehled. Může se splést. Agent ukáže vybraná místa, člověk provede úpravu ve Fotkách a agent po potvrzení ověří novou verzi. [Postup retuše](cewe-fotoknihy/references/retus.md)
- **Sazba.** Přímý zápis do souboru `.mcfx` je připravený pro [tři konkrétní šablony](cewe-fotoknihy/references/automatizace.md) z českého CEWE fotosvět 8.1.3. Panorama na 38 nebo 82 stran podporuje sazbu na spad. A4 na výšku na 26 stran používá okraje. U jiných parametrů pokračuj v editoru.
- **Před tiskem.** Jde o nezávislý komunitní projekt. Ověř v CEWE správný výrobek, hřbet, texty, výřezy a kvalitu tisku. Ulož kopii a znovu ji otevři. Souborová kontrola sama nepotvrdí vzhled v editoru.
- **Soukromí.** Šablony jsou prázdné. Projekty, exporty, metadata a přehledy vytvářej mimo tento repozitář. Skripty pracují na Macu, Fotky mohou načíst originály z iCloudu. Při vizuální kontrole může Codex předat snímky modelu podle nastavení služby. Používej jen fotografie, které takto můžeš zpracovat.

## Kontrola instalace

V Terminálu se dá bez přístupu k osobním snímkům vypsat struktura prázdné knihy.

```sh
SKILL="$HOME/.codex/skills/cewe-fotoknihy"
python3 -B "$SKILL/scripts/book.py" "$SKILL/assets/Panorama82.mcfx"
```

Po stažení celého repozitáře spusť z kořenové složky `python3 -B tests/check_book.py`. Test v dočasné složce vytvoří zkušební obrázek, sestaví a znovu přečte všechny tři typy knih a prověří chyby sazby.
