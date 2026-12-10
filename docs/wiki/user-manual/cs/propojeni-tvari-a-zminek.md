# Propojení tváří a zmínek

**Přiřazení** říká, že tvář nebo zmínka patří určité osobě. S přiřazeními
pracujete v editoru stránky (viz [Dokumenty a stránky](dokumenty-a-stranky.md)).

## Vybrat tvář

Klikněte na rámeček tváře na skenu. Vedle něj se otevře karta s přiřazenou
osobou nebo **Unassigned face** a se stavem přiřazení. Její tlačítka (názvy
uvidíte po najetí myší):

| Tlačítko | Akce |
| --- | --- |
| Lupa — **Search people by this face** | Vypíše osoby s podobnou tváří v panelu **People**. |
| Řetěz — **Link to an existing profile** | Zahájí přiřazení tváře k osobě. U přiřazené tváře jako **Reassign to another profile**. |
| Postava s plusem — **Create and assign a new profile** | Založí pro tvář novou osobu. |
| Přerušený řetěz — **Unassign current profile** | Zruší přiřazení; tvář na stránce zůstane. |
| Odznak s fajfkou — **Verify this link** | Potvrdí přiřazení (viz [Ověřování a opravy](overovani-a-opravy.md)). |
| Koš — **Delete detection** | Smaže samotný rámeček tváře. Jen pro správce. |
| **×** — **Close** | Zavře kartu. |

![Karta nepřiřazené tváře s tlačítky akcí](../../images/user-manual/09-face-card.png)

## Přiřadit tvář existující osobě

**Cíl:** říct, že vybraná tvář patří osobě, která už má profil.

1. Vyberte tvář.
2. Klikněte na **Link to an existing profile** (nebo **Reassign to another profile**).
   Kurzor se přesune do pole **Name or alias** v panelu **People**.
3. Napište jméno a stiskněte **Enter**. Pod **Results** se zobrazí odpovídající osoby.
4. Zkontrolujte správnou osobu a klikněte na **Assign to face** (**Reassign face**,
   pokud tvář patří někomu jinému).

![Hledání osoby Ada Novak v panelu People s tlačítkem Assign to face](../../images/user-manual/10-link-search.png)

**Výsledek:** karta ukáže jméno osoby a stav **Manual**; tlačítko se změní na
**Assigned**. Kliknutím na jméno otevřete profil.

![Karta tváře nyní ukazuje Ada Novak se stavem Manual](../../images/user-manual/11-face-linked.png)

Bez zadaného jména nabízí panel **People** nejprve osoby z této stránky a tohoto
dokumentu. Nabídka rozsahu přepíná **All people**, **This document**
a **This page**.

## Založit novou osobu z tváře

**Cíl:** tvář patří někomu, kdo ještě nemá profil.

1. Vyberte tvář a klikněte na **Create and assign a new profile**.
2. Vyplňte **Full name** a případně **Short description (optional)**.
3. Klikněte na **Save**. **Cancel** formulář zavře bez založení osoby.

![Formulář nové osoby s celým jménem a krátkým popisem](../../images/user-manual/13-new-profile-form.png)

**Výsledek:** zůstanete na stránce. Nová osoba existuje a tvář je k ní přiřazena
jako **Manual**. Pokud tvář patřila někomu jinému, přejde k nové osobě.

![Karta tváře ukazuje novou osobu Marie Example se stavem Manual](../../images/user-manual/14-new-profile-saved.png)

## Odpojit nebo smazat tvář

- **Unassign current profile** zruší chybné přiřazení. Tvář zůstane na stránce
  jako **Unassigned** a lze ji přiřadit znovu.
- **Delete detection** odstraní samotný rámeček, například když nejde o tvář.
  Potvrďte tlačítkem **Delete**. Akci nelze vrátit a odstraní i přiřazení.

## Pracovat se zmínkami

Zmínky jsou zvýrazněná jména v přepisu.

1. Kliknutím na zvýrazněné jméno zmínku vyberete. **Ctrl**/**Cmd**+klik přidá
   nebo odebere další zmínku; **Shift**+klik vybere rozsah; **Esc** výběr zruší.
2. Karta zmínky nabízí stejná tlačítka jako karta tváře; koš smaže zmínku,
   nikoli text přepisu.
3. Vybrané zmínky přiřadíte tak, že v panelu **People** vyhledáte jméno a u
   správné osoby kliknete na **Assign to mentions**.

![Vybraná zmínka a její karta nad přepisem](../../images/user-manual/15-mention-card.png)

Jméno, které zatím nemá zmínku, označte výběrem jeho textu; výběr může pokračovat
na dalším řádku. Klikněte na **Create mention**; nová zmínka začíná jako
**Unassigned**. Pokud výběr zasahuje do jedné zmínky, tlačítko nabídne
**Change mention** pro opravu jejího rozsahu; přes více zmínek nabídne
**Merge mentions**. Vytváření zmínek vyžaduje oprávnění vkládání, slučování
správce.

Dále: [Podobné tváře a slučování](podobne-tvare-a-slucovani.md).
