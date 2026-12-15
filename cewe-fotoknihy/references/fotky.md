# Získání fotografií z Macu

Použij tento postup, pokud zadání zahrnuje knihovnu Fotek. Vymez album, období nebo konkrétní názvy. Při vývoji byl vyzkoušen `osxphotos` 0.76.1 s Pythonem 3.13 na macOS 27.2.1. `osxphotos run` spouští skript v prostředí balíčku. Ověř cestu k nástroji a knihovnu, se kterou pracuje. Výchozí je naposledy otevřená knihovna. Při nejasné knihovně neexportuj naslepo. Nikdy do balíčku knihovny nezapisuj.

## Jedna rešerše pro celou dávku

```sh
osxphotos --version
osxphotos run "$SKILL/scripts/photos.py" scan kandidati --start 2026-06-01 --until 2026-07-01 --previews
swift "$SKILL/scripts/proof.swift" --overview prehled kandidati/PREVIEW-*
```

Výstupní složky jsou nové. Koncové datum je vyloučené. Používá se místní kalendářní datum položky ve Fotkách včetně případných oprav. U cest a změn data porovnej EXIF a časové pásmo. Dotazy na více měsíců spoj, pokud jsou součástí jednoho hledání. Nedělej jeden start databáze pro každou jednotlivou fotku.

- Rozsah může místo dat určit `--album "Název"` nebo opakovatelný `--name "IMG_0123.HEIC"`. U shodných názvů běžných alb vyber správné podle složky a UUID, které lze zadat místo názvu. Omezit lze ještě pomocí `--person "Jméno ve Fotkách"` nebo `--favorites`. Filtry se kombinují průnikem, více názvů souborů sjednocením. Ověř přiřazení ve Fotkách podle obsahu. Výsledek bez správného jména můžeš hledat ve stejném povoleném období. Nevyvozuj identitu z podobnosti.
- U velké knihovny začni bez `--previews` a prohlédni si počty a data v `index.json`. Zúžený dotaz s `--previews` zkopíruje pouze dostupné místní odvozeniny. Pokud chybějí, nevolej Swift s prázdným seznamem. Zkontroluj příslušné položky v aplikaci nebo přidej odůvodněné kandidáty k exportu. Metadata hledej v indexu, náhled sám se může lišit od poslední úpravy.
- Výstup zahrnuje statické snímky. Vynechá skryté, smazané, sdílená alba a neuložené položky ze zpráv. Sdílená knihovna na iCloudu a sdílená alba jsou odlišné. U sérií zkontroluj ve Fotkách i další dostupné varianty. Značka oblíbené, počet pixelů a pořadí v sérii samy nerozhodují. Při upozornění na chybějící vyhledávací databázi ověř úplnost přes čas, název nebo album.

## Export až po předvýběru

Přelož čísla z přehledu přes `proof.json` a název `PREVIEW-UUID` na přesné položky v `index.json`. Do souboru `vyber.txt` zapiš jedno celé UUID na řádek. Zahrň i blízké alternativy pro rozhodnutí o výrazu. Vyber najednou všechny snímky vyžadující stejnou verzi.

```sh
osxphotos run "$SKILL/scripts/photos.py" export kandidati/index.json vyber.txt plne --version original
swift "$SKILL/scripts/proof.swift" detail plne/*/*
```

`original` žádá původní statický zdroj. `current` vybere uloženou upravenou verzi, u neupravené fotky originál. Při chybě upravené verze ji potichu nenahrazuj. Zkontroluj otočení, uživatelský ořez, vzhled a velikost. Každé UUID má vlastní složku. Prázdný výběr i neznámé UUID jsou odmítnuty a opakované UUID se exportuje jednou. `export.json` mapuje UUID na skutečnou cestu, verzi, SHA-256 nebo chybu. Před použitím ověř počet úspěchů, dekódování a shodu otisků se seznamem detailů. U RAW+JPEG a Live Photo ověř konkrétní statický záběr a potřebný zdroj. Video se běžně neexportuje.

Chybějící položky odděl podle `export.json`. Je-li v rozsahu zakázky iCloud a je dostupná odpovídající systémová knihovna, zopakuj export pouze pro chybějící UUID do nové složky s `--icloud`. Volba využívá PhotoKit. Zkontroluj výsledek jednotlivě, zejména u sérií a RAW. Nezapínej plošné stahování knihovny ani neměň oprávnění systému. Při nedostupnosti nástroje, jiném albu nebo nejasném exportu vyber přesné položky ve Fotkách a použij Soubor → Exportovat. Pro zdroj použij nezměněný originál, pro aktuální vzhled JPEG v plné velikosti, vysoké kvalitě a vhodném profilu. Kontrolu opakuj nad tímto souborem.

Podrobnosti uvádí [Apple pro oba způsoby exportu](https://support.apple.com/cs-cz/guide/photos/pht6e157c5f/12.0/mac/27), [Apple pro iCloud](https://support.apple.com/cs-cz/guide/photos/phtfa50fd1ec/mac) a [dokumentace osxphotos](https://rhettbull.github.io/osxphotos/API_README.html). Dostupnost voleb ověř podle instalované verze.
