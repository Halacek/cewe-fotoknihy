# Místa, trasa a deník podle zadání

Použij jen vyžádané části. Název sálu může stačit i bez polohy. Kniha o výletu může zůstat beze slov. Před mapou rozhodni s uživatelem, zda má ukazovat zastávky, průběh cesty nebo obojí, a kde má být. U mapy trasy si ověř nejasné přesuny, například „Jeli jste celou cestu autem, nebo některé úseky pěšky, lodí či letadlem?“ Ujasni, zda má být deník v knize, nebo jako samostatná příloha. Ani jeden doplněk nevyžaduje druhý.

## Datování a místo

1. U [výběru z Fotek](fotky.md) přidej ke `scan` volbu `--locations` pouze při potřebě poloh. Vznikne místní index s časem, UUID, `latitude` a `longitude`. U souborů z jiného zdroje lze dodat místní JSON ve tvaru `{"ID":["2025-06-02T09:00:00+02:00",50.1,14.4]}` v pořadí čas ISO 8601, šířka, délka. Neznámé údaje označ `null`. Pro vazbu použij UUID původní položky nebo ID tiskové verze v plánu. Po retuši zachovej UUID.
2. Do volitelného souboru míst dej ověřené orientační body, například `[{"name":"Přístav","lat":50.1,"lon":14.4,"radius_km":0.5}]`. Poloměr přizpůsob velikosti místa. Skript seřadí kandidáty podle vzdálenosti. Přesná poloha fotoaparátu se může lišit od místa zobrazeného v dálce.
3. Pro každou stranu zkontroluj čas včetně pásma, sousední snímky, viditelné znaky a pojmenování od uživatele. U více přístrojů ověř posun hodin na společném okamžiku. Prověř shodné souřadnice z různých časů, skoky v rychlosti, výchozí nuly a staré polohy. Při rozporu zaznamenej míru jistoty a zdroj v poznámce výběru. Použij širší pravdivou oblast nebo se zeptej. Kvůli vyplnění titulku neodhaduj adresu ani konkrétní den.

```sh
python3 -B "$SKILL/scripts/locations.py" plan.json --locations kandidati/index.json --places mista.json > strany.json
```

Přehled obsahuje vnitřní strany tří podporovaných šablon. Počítá umístění fotografií včetně úvodu a závěru. Vynechá desky a objekty s `role` nastaveným na `map`. `missing_gps` slouží k posouzení mezer. Souřadnice, místní názvy, zdrojové soubory a mezivýsledky drž v soukromé složce mimo veřejné repo. Když není důvod uvádět přesné místo, zobraz jen oblast. K externí službě neposílej soukromou trasu bez odpovídajícího zadání.

## Popisky

Domluv rytmus textů podle námětu. Může stačit jeden titulek na kapitolu, datum události na úvodu nebo pouze věnování. Při volbě jednoho místa na stránku dej koláži jeden společný údaj. Panorama přes vazbu má jediný titulek. Pro přesun se hodí „Z přístavu do hor“, pro dvě souběžná místa krátká dvojice názvů. Pokud by to zkreslilo děj, rozděl scénu nebo vynech nepodloženou konkrétnost. Dodrž [pravidla čitelnosti](sazba.md#kontrola-spadu-a-písma).

Pouze pro režim jednoho popisku na každou stranu přidej k příkazu `--check-captions`. Lze jej spustit i bez poloh. Pro jednu fotografii přes obě strany počítá oba listy společně. Návrat 1 označuje odchylku v `caption_issues`. Počítá všechny samostatné textové rámečky plánu včetně titulů. Obsah, typ textu, slova uvnitř obrázků a texty přidané až v editoru posuď ručně. Výjimky jako čistá úvodní fotografie respektuj.

## Vlastní mapa a deník

Zkontroluj chronologii celé schválené série včetně průjezdních bodů, které se nedostaly do knihy. Pořadí fotografií v knize může být tematické. Zredukuj shluky na smysluplné zastávky. Rozliš potvrzená místa od rekonstrukce spojení. Pro mapu vyber měřítko podle významu cesty. Na dlouhém letu se může ztratit regionální okruh, proto je často lepší několik map nebo detail. Vyber čitelný kontrast, omezenou paletu a dost místa na jména. U plánku události mohou zůstat jen body.

V soukromém souboru `cesta.json` drž pouze potřebné části. Příklad je smyšlený. `xy` má pořadí **zeměpisná délka, šířka** ve WGS84 stejně jako GeoJSON. V přehledu `gps` je pořadí opačné. Pro samotný deník stačí `title` a `diary`. Pro samotnou mapu vynech `diary`. Strany odkazují na čísla v knize.

```json
{
  "title": "Podél řeky",
  "size_mm": [120, 211],
  "stops": {
    "a": {"name": "Přístav", "xy": [14.4, 50.1]},
    "b": {"name": "Ostrov", "xy": [14.41, 50.08]},
    "c": {"name": "Rozhledna", "xy": [14.43, 50.09]}
  },
  "legs": [
    {"mode": "boat", "via": ["a", "b"]},
    {"mode": "walk", "via": ["b", "c"]}
  ],
  "diary": [
    {"date": "2. června", "title": "Přeplavba na ostrov", "pages": "2–5", "note": "Po přistání jsme vyšli na rozhlednu."}
  ]
}
```

```sh
python3 -B "$SKILL/scripts/travel.py" cesta.json --map mapa.pdf --diary denik.pdf
```

- Každá výstupní volba je samostatná. Skript zapisuje nová vektorová PDF. Deník členěný po deseti položkách na list ověř po každé změně pořadí a rozsahu. Zážitky ani přímou řeč nedoplňuj bez podkladu.
- Bez `legs` vznikne mapa bodů. `via` obsahuje klíče zastávek v pořadí jízdy. Průjezdní bod bez `name` upřesní trasu bez popisku. `walk`, `boat`, `flight` a `approx` jsou rozlišené přerušované spojnice zadaných bodů. Pro věrný průběh použij ověřené mezibody. Neznámý úsek může zůstat bez spojení. U komplikované trasy doplň na maketě šipky a čísla důležitých silnic podle ověřeného podkladu. Na mapu světa přes datovou hranici nebo k pólům použij vhodnou jinou projekci.
- Pro `road` přidej `--roads cesta/k/gis_osm_roads_free_1.shp`. Vyžaduje volitelný balíček `pyshp>=3` a rozbalenou místní silniční vrstvu včetně DBF z [Geofabriku](https://download.geofabrik.de/). Stažení veřejného regionu obejde potřebu posílat ven osobní zastávky. Pracuj s přiměřeně velkým výřezem. Graf v paměti bere silniční body v okolí zastávek s rezervou `margin_deg` (výchozí 0,5°). Spojuje sdílené uzly, respektuje směr a preferuje hlavní komunikace. Ověř v mapě objížďky i výběr správné strany silnice. Neřeší všechna omezení vjezdu ani uzavírky. Jde o rekonstrukci pro ilustraci. Kilometry a čas z plánovače nevydávej za skutečně ujeté.
- Při nedostupném spojení ověř body, druh dopravy, hranice dat a případný krátký pěší úsek. Mez pro přiřazení k nejbližšímu vrcholu sítě je `snap_km` u daného úseku (výchozí 1 km). Neuvolňuj ji bez ověření. Při nejistotě rozpoj trasu nebo výslovně použij `approx`. Bez silničních dat neslibuj silniční průběh.
- Volba `--land pevnina.geojson` přidá místní FeatureCollection s polygony pevniny, například z [Natural Earth](https://www.naturalearthdata.com/). Doplň `credit` se zdrojem. Zdroj silnic se uvádí automaticky podle [OpenStreetMap](https://www.openstreetmap.org/copyright). Při vyžádaném porovnání s Google Maps použij dohodnuté zastávky, zkontroluj pořadí a omezení. Zachovej zdroj mapy a odstraň z náhledu osobní rozhraní. Srovnávej ve stejné tiskové velikosti.
- Nastav `size_mm` podle skutečného rámečku včetně spadu. `font` může obsahovat cestu k místnímu TTF s potřebnými znaky. Při kolizi uprav `offset_mm` zastávky na posun začátku řádku vůči bodu v mm doprava a nahoru. Ověř ručně názvy, vodicí linky, soulad s trasou, hranice popisků a čitelnost po ořezu. U dlouhé trasy rozděl kapitoly.

## Zařazení do knihy

Chce-li uživatel mapu v knize, zvaž samostatný rámeček vedle úvodní fotografie, celou stranu či závěr podle příběhu. Ukaž dopad na výřez a počet stran. Sleduj také náklady a zachování schválených panoramat. Pro samostatnou přílohu ponech sazbu knihy beze změny.

Pro ilustrační rámeček převeď vybraný list na kvalitní RGB JPEG, například pomocí Poppleru. Zachovej plné PDF. Text uvnitř rastru se upravuje ve zdrojovém návrhu, samostatné titulky sázej v CEWE.

```sh
pdftoppm -f 1 -singlefile -r 420 -jpeg -jpegopt quality=99 mapa.pdf mapa
```

Zkontroluj rozlišení v konečné velikosti a vytvoř [záznam tiskové kopie](fotografie.md) se skutečnými rozměry a SHA-256. Do [plánu](automatizace.md) dej samostatný objekt s `role: "map"`, bez falešného UUID fotky. Pro grafiku bez tváří zapiš do výběru důvod zařazení, `visible_faces: 0`, `eyes: "none"`, `developed: true`, `abk: false`. Vypni automatickou laboratorní korekci a proveď běžnou kontrolu sestavení a otevření. Po výměně srovnej obě verze včetně ostatních stran.
