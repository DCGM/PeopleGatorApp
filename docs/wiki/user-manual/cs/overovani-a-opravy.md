# Ověřování a opravy

## Stavy přiřazení

Každá tvář a zmínka má jeden ze čtyř stavů, zobrazený barevným štítkem s ikonou.

| Stav | Význam |
| --- | --- |
| **Automatic** (robot) | Přiřazeno automatickým zpracováním. |
| **Manual** (ruka) | Přiřazeno nebo změněno člověkem. |
| **Verified** (odznak s fajfkou) | Člověk přiřazení potvrdil. |
| **Unassigned** (přeškrtnutá postava) | Nepřiřazeno nikomu. |

Ověření potvrzuje, že tvář nebo zmínka patří přiřazené osobě. Nepotvrzuje
správnost přepisu ani celé stránky.

## Ověřit jednu tvář nebo zmínku

1. Na stránce vyberte tvář nebo zmínku a zkontrolujte jméno na kartě.
2. Klikněte na **Verify this link** (odznak s fajfkou).

**Výsledek:** štítek se změní na **Verified**. Po najetí myší na štítek uvidíte,
kdy a kterým uživatelským účtem bylo přiřazení ověřeno.

![Karta tváře po Verify this link se stavem Verified](../../images/user-manual/12-face-verified.png)

## Ověřit více tváří

**Cíl:** potvrdit najednou více tváří jedné osoby.

1. Otevřete profil osoby na záložce **Faces**.
2. Tváře označte políčkem v rohu karty (**Shift** vybere rozsah).
3. Ve spodní liště klikněte na **Verify selected (*počet*)**.

![Dvě vybrané tváře a Verify selected (2)](../../images/user-manual/22-faces-selected.png)

**Výsledek:** zobrazí se zpráva *2 faces verified.*, výběr se zruší a tváře mají
stav **Verified** a vás jako poslední změnu.

![Obě tváře nyní ukazují Verified](../../images/user-manual/23-faces-verified.png)

Při výběru jediné tváře nabízí lišta také **Use as portrait** pro obrázek osoby.

U zmínek otevřete **Mentions**, zaškrtněte řádky a v liště klikněte na **Verify**.

## Ověřit celou stránku

Když jsou všechny tváře a zmínky na stránce správně, klikněte nad skenem na
**Verify**. Tlačítko se změní na zelenou nabídku **Verified**, která ukazuje,
kdo a kdy stránku ověřil; volbou **Remove verification** ověření zrušíte.
Ověřené stránky jsou označené v pásu stránek a lze je skrýt volbou
**Not verified only**.

![Ověřená stránka: nabídka ukazuje uživatele, čas a Remove verification](../../images/user-manual/16-page-verified.png)

## Opravit chybné přiřazení

| Problém | Oprava |
| --- | --- |
| Tvář nebo zmínka patří jiné osobě | Vyberte ji, klikněte na **Reassign to another profile**, vyhledejte správnou osobu a klikněte na **Reassign face** (u zmínek **Assign to mentions**). |
| Osoba ještě nemá profil | **Create and assign a new profile**. |
| Nikdo vhodný | **Unassign current profile**. Doklad zůstane a bude **Unassigned**. |
| Chybné tváře v profilu | Na **Faces** je vyberte a klikněte na **Unassign selected**. |
| Chybné zmínky v profilu | Na **Mentions** je vyberte a klikněte na **Unlink**. |
| Rámeček není tvář nebo zmínka není jméno | **Delete detection** nebo smazání zmínky (správci). |

Po opravě je přiřazení **Manual**; až bude správné, znovu je ověřte.
Postupy popisuje kapitola [Propojení tváří a zmínek](propojeni-tvari-a-zminek.md).
