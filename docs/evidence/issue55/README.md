# Issue #55 — User Manual captures

The User Manual screenshots in [`docs/wiki/images/user-manual/`](../../wiki/images/user-manual/)
and the mobile evidence in this folder were captured by
[`capture.cjs`](capture.cjs) from one walkthrough of the application.

| Item | Value |
| --- | --- |
| Application code | `main` at `e0a6b0d6` (the branch changes documentation only) |
| Build | Production frontend build (`npm run build`, `vite preview`), native API |
| Data | Fresh PostgreSQL 16/pgvector database and local storage; migrate, seed twice |
| Account | Development `test` / `test` with browse, annotate, ingest and admin scopes |
| Browser | Chromium (Playwright), device scale factor 1 |
| Desktop | 1440 × 900 CSS pixels, embedded in the manual (`03-top-bar` and `24-merge-selection` are crops) |
| Mobile | 390 × 844 CSS pixels, PR evidence only |

## Walkthrough

Read-only screens first, then edits in this order on the disposable database:

1. Sign-in page, Documents list, search for *Portrait album*, Libraries filter.
2. *Portrait album* page 1: page editor and Info tab.
3. Unassigned face → **Link to an existing profile** → *Ada Novak* → **Assign to face**
   (state Manual) → **Verify this link** (Verified).
4. Page 2: unassigned face → **Create and assign a new profile** *Marie Example* → **Save**.
5. Page 1: mention selected in the transcription; **Verify** page and its menu.
6. People search *Novak*; Ada Novak's Faces, Mentions, Details and Statistics tabs.
7. Two faces selected → **Verify selected (2)** → *2 faces verified.*
8. **Similar people**: *A. Novak* → **Merge into Ada Novak**; the moved face is Manual.
9. *Zora Cartographer* **Found faces** with **Assignment: Unassigned**, two faces →
   **Assign to Zora Cartographer**.
10. Mobile: Documents, its filter drawer, page editor, person and People list.

The script fails on page errors or horizontal overflow; none occurred.

Separately checked in the same instance without screenshots: reassigning a face,
**Unassign current profile**, assigning a mention to another person,
**Remove verification**, **Unassign selected** on a profile, verifying a mention
on **Mentions**, **Create mention** from selected text, **Delete detection** with its
confirmation, and the **Edit …** buttons on **Details**.

## Limitations

- Without an embedding service, Ada Novak's **Found faces** shows
  *Search failed. Check the modalities and model.* locally, so `24-merge-selection`
  is cropped to **Similar people**, and similar-face assignment uses Zora Cartographer.
- The manual points readers to the release at peoplegator.dev (guest browsing,
  checked read-only) without links to particular documents, which change there.
- Merging from the People list was not exercised; its labels come from the source.

## Reproduce

Start a fresh instance as in [Development setup](../../wiki/developer-manual/LOCAL_SETUP.md), then from
the repository root:

```sh
NODE_PATH=people-gator-app/node_modules node docs/evidence/issue55/capture.cjs http://localhost:5173
```
