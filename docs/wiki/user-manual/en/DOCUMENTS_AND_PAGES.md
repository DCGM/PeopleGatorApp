# Documents and pages

After you sign in, PeopleGator opens the **Documents** list: filters on the left,
search and sorting at the top and a table of documents below.

![Documents list with filters, search and the document table](../../images/user-manual/02-documents.png)

## Find a document

**Goal:** open a document by its name or identifier.

1. Click **Documents** in the top bar.
2. Type into **Search a document, person or archive UUID…**, for example
   `Portrait album`. The number of results appears at the end of the field and
   the best matches come first (**Sort: Relevance**).
3. Click the underlined **document name** or its first-page thumbnail.

**Result:** the page editor opens on the document's first page.

![Documents search for "Portrait album" with three ranked results](../../images/user-manual/04-document-search.png)

Each row shows the first page, name, **NDK** link to the library catalogue,
**Library**, **Pages**, **Linked entities** (people) and annotation counts.
Click a **Library** value to list only that library's documents.

Change the table to suit you:

- **Add column** (last header) adds a hidden field, for example verification or
  counts of verified faces. **Restore default columns** undoes your changes.
- Click a header label to **Move left**, **Move right** or **Remove column**.
- Click the arrows on a header's left edge to sort by that column; drag a header's
  top handle to reorder it.

The browser remembers your columns.

## Narrow the list with filters

**Goal:** show, for example, only documents from one library.

1. In the filter panel on the left, click **Libraries**.
2. Pick `preview-mzk` and click **Done**.

**Result:** the list shrinks, **Libraries (1)** shows the choice and a
**Library: preview-mzk** tag appears under **APPLIED FILTERS**.

![Libraries filter open with preview-mzk chosen and its tag under Applied filters](../../images/user-manual/05-library-filter.png)

| Filter group | Controls |
| --- | --- |
| **SOURCE** | **Libraries** |
| **REVIEW** | **Verification**: All, Verified or Not verified documents |
| **COUNTS** | Minimum and maximum numbers of **All annotations**, **Faces**, **Text mentions** or **People**; choose a link state and click **Apply** |
| **CREATED** / **MODIFIED** | Who created or last changed the data (user or API key) and between which dates |

- Click the **×** on a tag to remove that filter.
- **Clear all filters** removes every filter but keeps your search text.
- The **×** inside the search field clears only the text.

On a narrow screen the filters are hidden; click the sliders button next to the
search to open them.

## Work in the page editor

The page editor shows one scanned page with its faces and text.

![Page editor: transcription left, scan in the middle, page strip below, People panel right](../../images/user-manual/07-page-editor.png)

| Area | How to use it |
| --- | --- |
| **Transcription** (left) | The page text by line. Highlighted names are mentions; click one to select it. Choose **All**, **Annotated** or **Person** lines, and which link states to highlight. |
| **Scan** (middle) | Click a face box to select it. **−**/**+** zoom, the target button centres the page, **Names** shows or hides name labels, and the state buttons choose which faces to show. |
| **‹ ›** and **Verify** (above the scan) | Go to the previous or next page; confirm the whole page (see [Verifying and correcting](VERIFYING_AND_CORRECTING.md)). |
| **Page strip** (below the scan) | Thumbnails of the document's pages. Click one to open it. **Not verified only** hides verified pages and **With annotations** pages without faces or mentions; in a narrow strip these sit in the **Filters** menu. **Expand pages** shows all pages as a grid. |
| **Right panel** | **People** searches people to link, **Faces** and **Mentions** list this page's evidence, **Info** shows page details. |

The buttons at the edges of the toolbar hide or show the transcription and the
right panel. Keyboard: **↑**/**↓** moves between lines and **←**/**→** between faces.

**Info** shows whether the page is verified, its page number (editable with
**Save**), the counts of faces and mentions by link state and the **Latest changes**.

![Info tab with page verification, statistics and latest changes](../../images/user-manual/08-page-info.png)

Next: [Linking faces and mentions](LINKING_FACES_AND_MENTIONS.md).
