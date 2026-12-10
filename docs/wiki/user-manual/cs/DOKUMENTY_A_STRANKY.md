# Dokumenty a stránky

Po přihlášení PeopleGator otevře seznam **Documents**: vlevo filtry, nahoře
hledání a řazení, pod nimi tabulka dokumentů.

![Seznam Documents s filtry, hledáním a tabulkou dokumentů](../../images/user-manual/02-documents.png)

## Najít dokument

**Cíl:** otevřít dokument podle názvu nebo identifikátoru.

1. V horní liště klikněte na **Documents**.
2. Do pole **Search a document, person or archive UUID…** napište například
   `Portrait album`. Počet výsledků je na konci pole a nejlepší shody jsou
   nahoře (**Sort: Relevance**).
3. Klikněte na podtržený **název dokumentu** nebo na náhled jeho první stránky.

**Výsledek:** editor stránky otevře první stránku dokumentu.

![Hledání „Portrait album“ v Documents se třemi seřazenými výsledky](../../images/user-manual/04-document-search.png)

Každý řádek ukazuje první stránku, název, odkaz **NDK** do katalogu knihovny,
**Library**, **Pages**, **Linked entities** (osoby) a počty anotací.
Kliknutím na hodnotu **Library** zobrazíte jen dokumenty této knihovny.

Tabulku si můžete upravit:

- **Add column** (poslední záhlaví) přidá skrytý údaj, například ověření nebo
  počty ověřených tváří. **Restore default columns** změny vrátí.
- Kliknutím na název sloupce zvolíte **Move left**, **Move right** nebo **Remove column**.
- Šipky u levého okraje záhlaví řadí podle sloupce; tažením za úchyt nahoře
  sloupec přesunete.

Prohlížeč si sloupce pamatuje.

## Zúžit seznam filtry

**Cíl:** zobrazit například jen dokumenty jedné knihovny.

1. V panelu filtrů vlevo klikněte na **Libraries**.
2. Vyberte `preview-mzk` a klikněte na **Done**.

**Výsledek:** seznam se zúží, **Libraries (1)** ukazuje výběr a pod
**APPLIED FILTERS** se objeví štítek **Library: preview-mzk**.

![Otevřený filtr Libraries s vybranou knihovnou preview-mzk a jejím štítkem v Applied filters](../../images/user-manual/05-library-filter.png)

| Skupina filtrů | Ovládání |
| --- | --- |
| **SOURCE** | **Libraries** |
| **REVIEW** | **Verification**: všechny, ověřené (Verified) nebo neověřené (Not verified) dokumenty |
| **COUNTS** | Nejmenší a největší počet **All annotations**, **Faces**, **Text mentions** nebo **People**; zvolte stav přiřazení a klikněte na **Apply** |
| **CREATED** / **MODIFIED** | Kdo data vytvořil nebo naposledy změnil (uživatel nebo API klíč) a v jakém období |

- Křížkem **×** na štítku odstraníte jeden filtr.
- **Clear all filters** odstraní všechny filtry, ale ponechá hledaný text.
- Křížek **×** uvnitř pole hledání smaže jen text.

Na úzké obrazovce jsou filtry skryté; otevřete je tlačítkem s posuvníky vedle hledání.

## Pracovat v editoru stránky

Editor stránky ukazuje jednu naskenovanou stránku s jejími tvářemi a textem.

![Editor stránky: přepis vlevo, sken uprostřed, pás stránek dole, panel People vpravo](../../images/user-manual/07-page-editor.png)

| Oblast | Jak ji použít |
| --- | --- |
| **Přepis** (vlevo) | Text stránky po řádcích. Zvýrazněná jména jsou zmínky; kliknutím zmínku vyberete. Volbou **All**, **Annotated** nebo **Person** určíte zobrazené řádky a tlačítky stavů, které zmínky zvýraznit. |
| **Sken** (uprostřed) | Kliknutím na rámeček tváře ji vyberete. **−**/**+** mění zvětšení, terčík stránku vycentruje, **Names** zobrazí či skryje jmenovky a tlačítka stavů určují, které tváře ukázat. |
| **‹ ›** a **Verify** (nad skenem) | Předchozí či další stránka; potvrzení celé stránky (viz [Ověřování a opravy](OVEROVANI_A_OPRAVY.md)). |
| **Pás stránek** (pod skenem) | Náhledy stránek dokumentu; kliknutím stránku otevřete. **Not verified only** skryje ověřené stránky a **With annotations** stránky bez tváří a zmínek; v úzkém pásu jsou tyto volby v nabídce **Filters**. **Expand pages** zobrazí všechny stránky v mřížce. |
| **Pravý panel** | **People** hledá osoby k přiřazení, **Faces** a **Mentions** vypisují doklady stránky, **Info** zobrazí údaje o stránce. |

Tlačítka na okrajích lišty skryjí nebo zobrazí přepis a pravý panel. Klávesy
**↑**/**↓** přecházejí mezi řádky a **←**/**→** mezi tvářemi.

**Info** ukazuje, zda je stránka ověřená, její číslo stránky (lze upravit
a uložit tlačítkem **Save**), počty tváří a zmínek podle stavu a **Latest changes**.

![Záložka Info s ověřením stránky, statistikou a posledními změnami](../../images/user-manual/08-page-info.png)

Dále: [Propojení tváří a zmínek](PROPOJENI_TVARI_A_ZMINEK.md).
