"""Small, synthetic preview scenarios. Stable keys are part of the seed identity."""

from dataclasses import asdict, dataclass
from datetime import date
from uuid import UUID, uuid5

NAMESPACE = UUID("3de5e244-1389-42bd-af9d-d99667987951")
MODEL = "preview-synthetic-8d-v1"
SECOND_MODEL = "preview-synthetic-4d-v1"
DISCOVERY_MODEL = "preview-discovery-8d-v1"
DISCOVERY_OTHER_MODEL = "preview-discovery-other-4d-v1"
# Registered without vectors so an administrator can unregister it (#215);
# the '/' matches real timm identifiers. Models with vectors return 409.
REMOVABLE_MODEL = "preview-removable/face-2d-v1"


def fixture_id(key: str) -> UUID:
    return uuid5(NAMESPACE, key)


def fixture_entity_id(key: str) -> UUID:
    """Client-chosen UUID for a person the seed creates through PUT."""
    return fixture_id("entity/" + key)


@dataclass(frozen=True)
class PersonDetails:
    """Structured person fields (#123); None means unknown.

    A date string may be ``YYYY`` or ``YYYY-MM``; its format sets the precision (#213).
    """

    first_name: str | None = None
    middle_names: str | None = None
    surname: str | None = None
    birth_date: date | str | None = None
    death_date: date | str | None = None

    def fields(self) -> dict[str, str | date | None]:
        return asdict(self)


@dataclass(frozen=True)
class Person:
    key: str
    name: str
    aliases: tuple[str, ...]
    description: str
    actor: str
    # Create through PUT at fixture_entity_id(key) instead of POST.
    put: bool = False
    details: PersonDetails | None = None


# Issue #123: full, partial and missing structured names and life dates. Display
# name, surname, birth and death orders all differ. Ada and Emil predate the
# fields; older previews receive theirs through a narrow additive upgrade.
LIFE_DATE_PEOPLE = ("ada", "emil", "life-full", "life-living", "life-surname", "life-first")


PAGINATION_ITEMS = 14

PEOPLE = (
    Person("strip-other-person", "Otto Page", (), "Synthetic other-person contrast confined to the bottom-strip scenario.", "reviewer"),
    Person("strip-person", "Nora Page", (), "Synthetic bottom-strip face and mention filtering example.", "reviewer"),
    *(Person(f"merge-{i}", f"Rina Merge {i}", (f"R. Merge {i}",),
             "Synthetic duplicate for first/last-selected merge practice.", "importer")
      for i in range(1, 4)),
    Person("actions", "Lina Actions", (), "Synthetic detection action practice.", "importer"),
    Person("count-subject", "Mira Counts", (), "Synthetic annotation count study subject.", "importer"),
    Person("review", "Lina Archivist", ("L. Archivist", "Lina of the reading room", "Lina Catalogue Editor"),
           "Archivist and catalogue editor reviewing portraits and correspondence across collections.", "importer"),
    Person("review-candidate", "Lina A.", (), "Possible duplicate of Lina Archivist.", "importer"),
    Person("table-tereza", "Tereza Columns", (), "Synthetic document table subject.", "importer"),
    Person("table-oskar", "Oskar Rows", (), "Synthetic document table reviewer subject.", "reviewer"),
    Person("provenance-review", "Irena Evidence", (),
           "Synthetic imported identity with separately edited annotations in two libraries.", "importer"),
    Person(
        "link-ada",
        "Ada Review",
        ("A. Review",),
        "Synthetic link review subject with automatic and verified evidence.",
        "importer",
    ),
    Person(
        "link-emil",
        "Emil Review",
        (),
        "Synthetic link review subject with manually assigned evidence.",
        "reviewer",
    ),
    Person(
        "ada",
        "Ada Novak",
        ("A. Novak",),
        "Synthetic archivist with faces and mentions across two documents.",
        "importer",
        details=PersonDetails("Ada", None, "Novak", date(1902, 4, 17), date(1979, 8, 30)),
    ),
    Person(
        "emil",
        "Emil Dvorak",
        ("E. Dvorak",),
        "Synthetic photographer linked through face detections only.",
        "reviewer",
        details=PersonDetails("Emil", None, "Dvorak", date(1898, 12, 5)),
    ),
    Person("life-full", "Karel Vrba", ("K. J. M. Vrba",),
           "Synthetic engraver with every name part and both life dates.", "reviewer",
           details=PersonDetails("Karel", "Jan Maria", "Vrba", date(1890, 3, 14), date(1962, 11, 2))),
    Person("life-living", "Alena Bartošová", (),
           "Synthetic living conservator: a birth date and no death date.", "reviewer",
           details=PersonDetails("Alena", None, "Bartošová", date(1948, 6, 1))),
    Person("life-surname", "Photographer Hrubý", (),
           "Synthetic studio photographer known only by surname and date of death.", "reviewer",
           details=PersonDetails(surname="Hrubý", death_date=date(1931, 5, 20))),
    Person("life-first", "Zdeněk of Kladno", (),
           "Synthetic miner known by first name, with both life dates.", "reviewer",
           details=PersonDetails(first_name="Zdeněk", birth_date=date(1875, 1, 9), death_date=date(1940, 9, 30))),
    Person(
        "nora",
        "Nora Svoboda",
        ("N. Svoboda",),
        "Synthetic researcher linked through OCR mentions only.",
        "ocr",
    ),
    Person(
        "viktor",
        "Viktor Marek",
        (),
        "Synthetic editor in a second library, with faces and mentions.",
        "reviewer",
    ),
    Person(
        "lenka",
        "Lenka Vesela",
        (),
        "Synthetic identity without evidence, ready for manual linking.",
        "reviewer",
    ),
    Person(
        "ada-candidate",
        "A. Novak",
        ("Ada N.",),
        "Synthetic duplicate candidate: similar vectors make it discoverable from Ada Novak.",
        "importer",
    ),
    # Issue #33: sortable evidence with exact recorded-text mention variants.
    Person(
        "sorting",
        "Marta Řádková",
        ("M. Řádková",),
        "Synthetic sorting subject with varied confidence, states and mention spellings.",
        "importer",
    ),
    Person("discovery", "Zora Cartographer", ("Saffron Navigator",),
           "Synthetic discovery reference with many faces and mixed embedding availability.", "importer"),
    Person("discovery-face", "Orion Portrait", (), "Appearance match for Zora.", "importer"),
    Person("discovery-name", "Zora Cartographer II", (), "Recorded-name match for Zora.", "importer"),
    Person("discovery-alias", "Saffron Navigator", (), "Recorded-alias match for Zora.", "importer"),
    # Issue #62: a searchable, linked scenario exceeding a 12-item list batch.
    *(Person(f"pagination-{i}", f"Pagination Person {i:02}", (),
             "Synthetic automatic pagination example.", "reviewer")
      for i in range(1, PAGINATION_ITEMS + 1)),
    # Issue #52: one person linked by the curator's key, and one whose own
    # record the curator edits after a reviewer linked her face.
    Person("shared-ivo", "Ivo Ledger", (),
           "Synthetic person linked by the preview curator's API key.", "curator"),
    Person("shared-hana", "Hana Ledger", (),
           "Synthetic person whose own record the curator edited after a reviewer's face link.", "reviewer"),
    # Issue #66: evidence written by a reviewer who was deactivated afterwards.
    Person("deactivated-olga", "Olga Expiry", (),
           "Synthetic person linked by a reviewer whose account is now inactive.", "former"),
    # Issue #137: direct document evidence is a member without matching any page.
    Person("sidebar-direct", "Dora Document", (),
           "Synthetic person linked only to the scan-sidebar document.", "reviewer"),
    # Issue #103: page, document and other people for the scan sidebar.
    Person("sidebar-hana", "Hana Sidebar", (),
           "Synthetic scan-sidebar person with faces and repeated mentions on one page.", "importer"),
    Person("sidebar-tomas", "Tomas Lettered", (),
           "Synthetic scan-sidebar person mentioned in text only.", "importer"),
    Person("sidebar-rosa", "Rosa Elsewhere", (),
           "Synthetic scan-sidebar person with one face on another page of the document.", "importer"),
    Person("sidebar-karel", "Karel Crowd", (),
           "Synthetic scan-sidebar person whose many faces span several pages.", "importer"),
    # Issue #173: created through PUT at a stable UUID (see fixture_entity_id).
    Person("put-replace", "Pia Replace", ("P. Replace",),
           "Synthetic person created by PUT; replace her to see evidence stay linked.", "reviewer",
           put=True),
    # Issue #176: repeated name mentions to select, reassign and create in bulk on a scan.
    Person("mention-edit-jan", "Jan Bulk", (),
           "Synthetic person whose name repeats on one scan in several link states.", "importer"),
    # Issue #213: life dates known only to the year and the month. New, so created
    # with them; no upgrade touches the earlier life-date people.
    Person("life-partial", "Bohumil Sláma", (),
           "Synthetic bookbinder known only by birth year and month of death.", "reviewer",
           details=PersonDetails(first_name="Bohumil", surname="Sláma", birth_date="1868", death_date="1921-07")),
)


@dataclass(frozen=True)
class Document:
    key: str
    library: str
    title: str
    identity_key: str | None = None
    registered: bool = True
    named: bool = True

    @property
    def document_id(self) -> UUID:
        return fixture_id("document/" + (self.identity_key or self.key))


DOCUMENTS = (
    Document("creation-user", "preview-creation", "Creation: reviewer registration"),
    Document("creation-key", "preview-creation", "Creation: API key registration"),
    Document("creation-legacy", "preview-creation", "Creation: legacy unknown"),
    Document("page-strip", "preview-page-strip", "Page strip review practice"),
    Document("page-strip-mirror", "preview-page-strip-mirror", "Page strip isolation mirror", "page-strip"),
    Document("search-merge", "preview-merge", "Search merge practice"),
    Document("detection-actions", "preview-mzk", "Detection action practice"),
    Document("count-faces", "preview-counts", "Count study: faces"),
    Document("count-mentions", "preview-counts", "Count study: mentions"),
    Document("count-empty", "preview-counts", "Count study: empty"),
    Document("count-tie", "preview-counts", "Count study: tied faces"),
    Document("review-a", "preview-review-a", "Review ledger"),
    Document("review-b", "preview-review-b", "Review ledger"),
    Document("review-c", "preview-review-a", "Reading room notes"),
    # #111: empty/missing-media navigation alongside existing wide/count/pagination rows.
    Document("table-nav-empty", "preview-table-navigation", "Navigation: no pages"),
    Document("table-nav-missing", "preview-table-navigation", "Navigation: missing preview"),
    # #93: additive contrasting content beside the unchanged pagination fixtures.
    Document("table-width-short", "preview-table-widths", "A"),
    Document("table-width-long", "preview-table-widths-long-archive-label",
             "Z — A deliberately long synthetic catalogue title for document column width review "
             "with uninterrupted ArchiveReference0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"),
    Document("table-ledger", "preview-table", "Document table ledger"),
    Document("table-mirror", "preview-table-mirror", "Document table mirror", "table-ledger"),
    Document("provenance-a", "preview-mzk", "Annotation review ledger"),
    Document("provenance-b", "preview-nlk", "Annotation review correspondence"),
    Document("focus", "preview-mzk", "Viewport focus practice"),
    Document("issue8-direct", "preview-nlk", "Direct annotation ledger"),
    Document("issue8-search", "preview-mzk", "Příběhy archivářů"),
    Document("issue8-mirror", "preview-nlk", "Search isolation mirror", "issue8-search"),
    Document("issue8-orphan", "preview-mzk", "Orphan source touch", registered=False),
    Document("faces-no-ocr", "preview-mzk", "Faces without OCR"),
    Document("link-states", "preview-mzk", "Link state review"),
    Document("album", "preview-mzk", "Portrait album"),
    Document("notes", "preview-nlk", "Research notes"),
    Document("letters", "preview-mzk", "Correspondence"),
    Document("grouped-album", "preview-mzk", "Named preview album"),
    Document(
        "grouped-mirror", "preview-nlk", "Album in another library", "grouped-album"
    ),
    Document("empty-document", "preview-mzk", "Document awaiting scans"),
    Document("legacy-document", "preview-mzk", "Legacy unnamed document", named=False),
    Document(
        "scan-only", "preview-mzk", "Unregistered scan collection", registered=False
    ),
    Document("issue10-media", "preview-mzk", "Media upload sandbox"),
    Document("page-gallery", "preview-mzk", "Page gallery navigation"),
    Document("page-scroll", "preview-page-scroll", "Page scrolling practice"),
    # Accent/case name variants and uneven page counts across two libraries (#33).
    Document("sorting-ledger", "preview-nlk", "Řádková ledger"),
    Document("sorting-notes", "preview-mzk", "radkova notes"),
    Document("discovery", "preview-mzk", "Entity discovery practice"),
    Document("discovery-global", "preview-nlk", "Discovery beyond the workspace"),
    # Shared filters (#52): the same archive ID in a second, unannotated library.
    Document("shared-ledger", "preview-mzk", "Shared filter ledger"),
    Document("shared-mirror", "preview-nlk", "Shared filter mirror", "shared-ledger"),
    Document("deactivated-ledger", "preview-mzk", "Deactivated reviewer ledger"),
    *(Document(f"pagination-{i}", "preview-pagination", f"Pagination ledger {i:02}")
      for i in range(1, PAGINATION_ITEMS + 1)),
    Document("reference-faces", "preview-nlk", "Reference appearances"),
    Document("alignment", "preview-mzk", "Face alignment recovery"),
    Document("teleprompter", "preview-mzk", "Teleprompter reading practice"),
    Document("scan-sidebar", "preview-mzk", "Scan sidebar practice"),
    # #149: page verification; documents derive their state from these pages.
    Document("verification-done", "preview-verification", "Verification: all pages verified"),
    Document("verification-partial", "preview-verification", "Verification: in progress"),
    # More verified pages than "all pages verified", but a smaller share.
    Document("verification-most", "preview-verification", "Verification: mostly done"),
    Document("put-replace", "preview-mzk", "Create or replace practice"),
    Document("mention-editing", "preview-mzk", "Mention editing practice"),
)


@dataclass(frozen=True)
class Face:
    key: str
    person: str | None
    slot: int
    group: int
    state: str = "automatic"
    embedded: bool = True
    box: tuple[int, int, int, int] | None = None
    confidence: float = 0.97
    models: tuple[str, ...] = (MODEL, SECOND_MODEL)
    coincident_keypoints: bool = False


@dataclass(frozen=True)
class Mention:
    key: str
    person: str
    text: str
    state: str | None = "automatic"
    y: int | None = None
    # Exact recorded text when it differs from the person's name; never normalized.
    recorded: str | None = None


@dataclass(frozen=True)
class Page:
    key: str
    document: str
    number: int
    faces: tuple[Face, ...] = ()
    mentions: tuple[Mention, ...] = ()
    has_layout: bool = True
    has_image: bool = True
    # Ordered OCR lines; when set, mentions resolve by name within them (#36).
    lines: tuple[str, ...] = ()

    @property
    def page_id(self) -> UUID:
        return fixture_id("page/" + self.key)


TELEPROMPTER_LINES = (
    "Reading room register, autumn volume.",
    "The weather was cold and the lamps were lit early.",
    "Ada Novak opened the reading room.",
    "She listed the boxes waiting on the long table.",
    "Box one held letters tied with a faded ribbon.",
    "Box two held receipts from the paper mill.",
    "Box three was empty apart from a pressed leaf.",
    "The clock in the hall ran ten minutes slow.",
    "A visitor asked about the old harbour maps.",
    "Viktor Marek brought the glass plates.",
    "Each plate was wrapped in soft grey paper.",
    "Two plates were cracked along one corner.",
    "The rest were sorted by street and year.",
    "Tea was served at four, as on every Tuesday.",
    "Rain began shortly after the tea was cleared.",
    "Ada Novak checked the plates against the ledger.",
    "Three entries had no matching plate.",
    "A note was added to search the attic shelves.",
    "The porter locked the side door at six.",
    "Nora Svoboda copied the index.",
    "His copy kept the original page numbers.",
    "Several names were spelled in two different ways.",
    "A pencil sketch of the harbour was found inside.",
    "It showed the crane that was removed long ago.",
    "Viktor Marek photographed the sketch for the album.",
    "The sketch was returned to its folder.",
    "Wind rattled the tall windows all evening.",
    "The fire in the stove was kept low.",
    "Ada Novak compared the index with the plates.",
    "The comparison took most of the next morning.",
    "Only one plate remained without a description.",
    "It showed a doorway with a carved stone lintel.",
    "The final entry of the day was written by Ada",
    "Novak before the room was closed.",
    "The keys were left with the porter as usual.",
    "Snow was expected before the end of the week.",
    "The register was placed back on its shelf.",
    "A reminder was pinned beside the door.",
    "Next session: continue with box four.",
    "End of the autumn register.",
)

# A wrapped line taller than a short phone text panel, with one original line ID.
TELEPROMPTER_WRAPPED_LINES = (
    "The reading room register records the boxes, letters, glass plates and harbour maps. "
    "This deliberately long OCR line keeps its original identity while the narrow text panel "
    "wraps it across several rows. Read every row with Page Down, then return with Page Up.",
    "Ada Novak checked the final entry.",
    "The register was returned to its shelf.",
)

SIDEBAR_CROWD_PAGES = 3
SIDEBAR_LONG_TOKEN = "ParishLedgerBaptismMarginNoteGodparentsCeremony1888"
SIDEBAR_LONG_CONTEXT = (
    "Hana Sidebar signed the margin of the parish ledger next to the\n"
    "baptism entry for her niece, adding a note about the godparents\n"
    "and the date of the ceremony, filed under the reference\n"
    + SIDEBAR_LONG_TOKEN
)
# Retained previews stored scan-sidebar-1's media before the long mention (#121).
SIDEBAR_LEGACY_MENTIONS = 4
SIDEBAR_CROWD_FACES = 12
SIDEBAR_REPEATED_MENTIONS = 7


def _sidebar_crowd_face(page: int, index: int) -> Face:
    """Two rows of six small faces above the text; every fourth stays unassigned."""
    person = (None if index % 4 == 3 else
              "sidebar-rosa" if (page, index) == (2, 0) else "sidebar-karel")
    return Face(f"sidebar-crowd-{page}-{index}", person, index, 1,
                ("automatic", "manual", "verified")[index % 3], embedded=False,
                box=(50 + index % 6 * 120, 190 + index // 6 * 160, 110, 140))


PAGE_STRIP_PAGES = (
    # #131: independent unassigned-face highlights and person matches by either
    # face or mention; >12 matches exercise filtered cursor pagination.
    Page("page-strip-1", "page-strip", 1, (Face("strip-unassigned", None, 0, 0, embedded=False),)),
    Page("page-strip-2", "page-strip", 2, (Face("strip-assigned", "strip-person", 0, 0, embedded=False),)),
    Page("page-strip-3", "page-strip", 3, mentions=(Mention("strip-mentioned", "strip-person", "Nora Page signed the register."),)),
    Page("page-strip-4", "page-strip", 4,
         (Face("strip-mixed-assigned", "strip-person", 0, 0, embedded=False),
          Face("strip-mixed-unassigned", None, 1, 0, embedded=False))),
    Page("page-strip-5", "page-strip", 5, (Face("strip-other", "strip-other-person", 0, 0, embedded=False),)),
    Page("page-strip-6", "page-strip", 6),
    *(Page(f"page-strip-{i}", "page-strip", i, mentions=(
        Mention(f"strip-more-{i}", "strip-person", f"Nora Page reviewed entry {i}."),)) for i in range(7, 19)),
    Page("page-strip-mirror-1", "page-strip-mirror", 1,
         (Face("strip-mirror", "strip-person", 0, 0, embedded=False),)),
)


# Issue #103: one page with face and text-only people, two of Hana's faces, an
# unassigned face and a repeated phrase that includes an unlinked occurrence,
# beside further pages whose faces and occurrences exceed one sidebar batch.
SIDEBAR_PAGES = (
    Page("scan-sidebar-1", "scan-sidebar", 1, (
        Face("sidebar-hana-left", "sidebar-hana", 0, 2),
        Face("sidebar-unassigned", None, 1, 2),
        Face("sidebar-hana-right", "sidebar-hana", 2, 2, "manual"),
    ), (
        Mention("sidebar-hana-opened", "sidebar-hana", "Hana Sidebar opened the ledger."),
        Mention("sidebar-hana-signed", "sidebar-hana", "Hana Sidebar signed the margin.", "verified"),
        Mention("sidebar-hana-unlinked", "sidebar-hana", "Hana Sidebar appears in a caption.", None),
        Mention("sidebar-tomas", "sidebar-tomas", "Tomas Lettered wrote the heading."),
        # Issue #121: long context with an unbroken token wraps in the Mentions tab.
        Mention("sidebar-hana-long", "sidebar-hana", SIDEBAR_LONG_CONTEXT),
    )),
    *(Page(f"scan-sidebar-{page}", "scan-sidebar", page,
           tuple(_sidebar_crowd_face(page, index) for index in range(SIDEBAR_CROWD_FACES)),
           tuple(Mention(f"sidebar-hana-{page}-{index}", "sidebar-hana",
                         f"Hana Sidebar filed entry {page}.{index + 1}.",
                         ("automatic", "manual", "verified")[index % 3])
                 for index in range(SIDEBAR_REPEATED_MENTIONS)))
      for page in range(2, SIDEBAR_CROWD_PAGES + 2)),
)
MENTION_EDITING_LINES = (
    "Jan Bulk opened the parish register.",
    "Jan Bulk noted the bell repairs.",
    "Jan Bulk signed the closing entry.",
    "Marta Plain witnessed the closing entry.",
    "J. Bulk filed the register away.",
)
PAGE_GALLERY_PAGES = 14
PAGE_GALLERY_MISSING_MEDIA = 9
PAGE_SCROLL_PAGES = 30

PAGES = (
    *(Page(f"search-merge-{i}", "search-merge", i,
           (Face(f"search-merge-{i}", f"merge-{i}", 0, 0, embedded=False),),
           (Mention(f"search-merge-{i}", f"merge-{i}", f"Rina Merge {i} signed this register."),))
      for i in range(1, 4)),
    Page("detection-actions-1", "detection-actions", 1, (
        Face("actions-linked", "actions", 0, 0, embedded=False),
        Face("actions-false-positive", None, 1, 0, embedded=False),
    )),
    # Issue #80: >two rows of faces and >one page of exact-text occurrences.
    *(Page(f"review-{i}", ("review-a", "review-b", "review-c")[i // 3], i % 3 + 1,
           tuple(Face(f"review-face-{i}-{j}", "review", j, 6,
                      ("automatic", "manual", "verified")[(i + j) % 3],
                      models=(MODEL, DISCOVERY_MODEL)) for j in range(2)),
           tuple(Mention(f"review-mention-{i}-{j}", "review",
                         f"Lina Archivist reviewed entry {i * 3 + j + 1} in the catalogue.",
                         ("automatic", "manual", "verified")[(i + j) % 3]) for j in range(3)))
      for i in range(9)),
    # Additive overflow pages: enough linked portraits for six desktop rows.
    *(Page(f"review-overflow-{i}", "review-c", i + 4,
           tuple(Face(f"review-overflow-face-{i}-{j}", "review", j, 6,
                      ("automatic", "manual", "verified")[(i + j) % 3],
                      models=(MODEL, DISCOVERY_MODEL)) for j in range(2)))
      for i in range(12)),
    Page("review-candidates", "review-b", 4,
         (Face("review-unassigned", None, 0, 6, models=(MODEL, DISCOVERY_MODEL)),
          Face("review-candidate", "review-candidate", 1, 6, models=(MODEL, DISCOVERY_MODEL)))),
    Page("count-faces-1", "count-faces", 1,
         tuple(Face(f"count-face-{i}", "count-subject" if state else None, i, 2, state or "automatic",
                    box=(70 + (i % 2) * 250, 220 + (i // 2) * 280, 160, 190))
               for i, state in enumerate(("automatic", "manual", "verified", None)))),
    Page("count-faces-2", "count-faces", 2,
         (Face("count-face-extra", "count-subject", 0, 3, "manual"),)),
    Page("count-tie-1", "count-tie", 1,
         tuple(Face(f"count-tie-face-{i}", "count-subject" if state else None, i, 2, state or "automatic",
                    box=(70 + (i % 2) * 250, 220 + (i // 2) * 280, 160, 190))
               for i, state in enumerate(("automatic", "manual", "verified", None)))),
    Page("count-mentions-1", "count-mentions", 1, (),
         tuple(Mention(f"count-mention-{i}", "count-subject", f"Mira Counts counted reference {i}.", state)
               for i, state in enumerate(("automatic", "manual", "verified", None)))),
    Page("count-empty-1", "count-empty", 1),
    Page("table-nav-missing-1", "table-nav-missing", 1, has_image=False),
    Page("table-width-long-1", "table-width-long", 1,
         mentions=(Mention("table-width-long-mention", "ada", "Ada Novak reviewed the wide catalogue."),)),
    Page("table-1", "table-ledger", 1,
         (Face("table-auto", "table-tereza", 0, 2), Face("table-manual", "table-oskar", 1, 3, "manual")),
         (Mention("table-auto-mention", "table-tereza", "Tereza Columns indexed the document table."),
          Mention("table-manual-mention", "table-oskar", "Oskar Rows curated the table.", "manual"))),
    Page("table-2", "table-ledger", 2,
         (Face("table-verified", "table-tereza", 0, 2, "verified"), Face("table-unassigned", None, 1, 3)),
         (Mention("table-verified-mention", "table-tereza", "Tereza Columns verified this table.", "verified"),
          Mention("table-unassigned-mention", "table-oskar", "Oskar Rows awaits table assignment.", None))),
    Page("provenance-a-1", "provenance-a", 1,
        (Face("provenance-auto", "provenance-review", 0, 1),
         Face("provenance-authority", "provenance-review", 1, 1, "verified")),
        (Mention("provenance-mention-auto", "provenance-review", "Irena Evidence imported this catalogue."),)),
    Page("provenance-b-1", "provenance-b", 1,
        (Face("provenance-manual", "provenance-review", 0, 1, "manual"),
         Face("provenance-unknown", "provenance-review", 1, 1)),
        (Mention("provenance-mention-verified", "provenance-review", "Irena Evidence verified this correspondence.", "verified"),)),
    Page("focus-1", "focus", 1,
        (Face("focus-upper", "ada", 0, 0, box=(70, 220, 160, 190)),
         Face("focus-lower", "ada", 1, 0, box=(560, 760, 160, 190)),
         Face("focus-tiny", None, 2, 2, box=(700, 260, 16, 19))),
        (Mention("focus-name-upper", "ada", "Ada Novak catalogued this portrait.", y=460),
         Mention("focus-name-lower", "ada", "Ada Novak returned to review the collection.", y=1000))),
    Page("issue8-untouched", "issue8-search", 1),
    *(Page(f"issue8-search-{i}", "issue8-search", i,
        (Face(f"issue8-face-{i}", "ada", 0, 0, "verified" if i == 6 else "automatic", embedded=False),),
        (Mention(f"issue8-mention-{i}", "nora", "Nora Svoboda indexed these archivist stories."),)
        if i == 5 else ()) for i in range(2, 7)),
    Page("issue8-mirror-1", "issue8-mirror", 1),
    Page("issue8-orphan-1", "issue8-orphan", 1,
        (Face("issue8-orphan-face", None, 0, 2, embedded=False),)),
    Page(
        "faces-no-ocr-1", "faces-no-ocr", 1,
        (Face("no-ocr-left", None, 0, 2), Face("no-ocr-right", None, 1, 3)),
        has_layout=False,
    ),
    Page(
        "links-1",
        "link-states",
        1,
        (
            Face("links-auto", "link-ada", 0, 2),
            Face("links-manual", "link-emil", 1, 3, "manual"),
        ),
        (
            Mention(
                "links-auto-mention", "link-ada", "Ada Review supplied the catalogue."
            ),
            Mention(
                "links-manual-mention",
                "link-emil",
                "Emil Review arranged the portraits.",
                "manual",
            ),
        ),
    ),
    Page(
        "links-2",
        "link-states",
        2,
        (
            Face("links-verified", "link-ada", 0, 2, "verified"),
            Face("links-unassigned", None, 1, 3),
        ),
        (
            Mention(
                "links-verified-mention",
                "link-ada",
                "Ada\nReview checked the catalogue.",
                "verified",
            ),
            Mention(
                "links-unassigned-mention",
                "link-emil",
                "Emil Review awaits identification.",
                None,
            ),
        ),
    ),
    Page(
        "album-1",
        "album",
        1,
        (
            Face("ada-portrait", "ada", 0, 0),
            Face("emil-portrait", "emil", 1, 1),
            Face("unassigned-ada", None, 2, 0),
        ),
        (
            Mention(
                "ada-caption",
                "ada",
                "Ada Novak catalogued the portraits with Emil Dvorak.",
            ),
        ),
    ),
    Page(
        "album-2",
        "album",
        2,
        (
            Face("ada-second", "ada", 0, 0),
            Face("ada-candidate", "ada-candidate", 1, 0),
            Face("unassigned-other", None, 2, 3),
        ),
    ),
    Page(
        "notes-1",
        "notes",
        1,
        (Face("viktor-portrait", "viktor", 0, 2),),
        (
            Mention(
                "nora-notes",
                "nora",
                "Nora Svoboda discussed the archive with Viktor Marek.",
            ),
            Mention(
                "viktor-notes", "viktor", "Viktor Marek edited these research notes."
            ),
        ),
    ),
    Page(
        "notes-2",
        "notes",
        2,
        (Face("emil-second", "emil", 0, 1),),
        (
            Mention(
                "ada-notes", "ada", "Ada Novak supplied photographs for Nora Svoboda."
            ),
            Mention(
                "nora-second", "nora", "Nora Svoboda prepared the final catalogue."
            ),
        ),
    ),
    Page(
        "letters-1",
        "letters",
        1,
        mentions=(
            Mention(
                "nora-letter",
                "nora",
                "Nora Svoboda wrote to Ada Novak about the collection.",
            ),
        ),
    ),
    Page("letters-2", "letters", 2),
    Page("grouped-album-1", "grouped-album", 1),
    Page("grouped-album-2", "grouped-album", 2),
    Page("grouped-mirror-1", "grouped-mirror", 1),
    Page("legacy-document-1", "legacy-document", 1),
    Page("scan-only-1", "scan-only", 1),
    # Evidence-free pages for replacing scans/layouts without invalidating boxes.
    Page("media-upload-1", "issue10-media", 1),
    Page("media-upload-2", "issue10-media", 2),
    # Evidence-free pages for scan-workspace page navigation: more pages than one
    # frontend gallery batch (12), and one registered page without stored media.
    *(Page(f"page-gallery-{i}", "page-gallery", i,
           has_layout=i != PAGE_GALLERY_MISSING_MEDIA,
           has_image=i != PAGE_GALLERY_MISSING_MEDIA)
      for i in range(1, PAGE_GALLERY_PAGES + 1)),
    # Overflow the expanded grid with the desktop panels open.
    *(Page(f"page-scroll-{i}", "page-scroll", i, has_layout=False)
      for i in range(1, PAGE_SCROLL_PAGES + 1)),
    # Sorting scenario (#33): three ledger pages (one evidence-free) and one note.
    Page("sorting-ledger-1", "sorting-ledger", 1,
         (Face("sorting-manual", "sorting", 0, 4, "manual", confidence=0.62),
          Face("sorting-automatic", "sorting", 1, 4, confidence=0.88)),
         (Mention("sorting-exact-1", "sorting", "Marta Řádková opened the ledger.", "manual"),
          Mention("sorting-initial", "sorting", "M. Řádková signed the first entry.", recorded="M. Řádková"))),
    Page("sorting-ledger-2", "sorting-ledger", 2,
         (Face("sorting-verified", "sorting", 0, 4, "verified", confidence=0.75),
          Face("sorting-similar", None, 1, 4, confidence=0.91)),
         (Mention("sorting-upper", "sorting", "MARTA ŘÁDKOVÁ appears in the heading.", recorded="MARTA ŘÁDKOVÁ"),
          Mention("sorting-exact-2", "sorting", "Marta Řádková closed the ledger."))),
    Page("sorting-ledger-3", "sorting-ledger", 3),
    Page("sorting-notes-1", "sorting-notes", 1,
         mentions=(Mention("sorting-unaccented", "sorting", "Marta Radkova copied these notes.", recorded="Marta Radkova"),
                   Mention("sorting-exact-3", "sorting", "Marta Řádková reviewed the copy."))),
    *(Page(f"discovery-{i + 1}", "discovery", i + 1,
        tuple(Face(f"discovery-reference-{i * 2 + j}", "discovery", j, 0,
                   models=(DISCOVERY_MODEL,)) for j in range(2))) for i in range(6)),
    Page("discovery-7", "discovery", 7, (
        Face("discovery-missing", "discovery", 0, 0, embedded=False),
        Face("discovery-other-model", "discovery", 1, 0, models=(DISCOVERY_OTHER_MODEL,)),
    )),
    Page("discovery-8", "discovery", 8, (
        # #134: formerly zero vectors; the API and database now refuse them.
        Face("discovery-zero-reference", "discovery", 0, 0, embedded=False),
        Face("discovery-face-match", "discovery-face", 1, 0, models=(DISCOVERY_MODEL,)),
    )),
    Page("discovery-9", "discovery", 9, (
        Face("discovery-zero-candidate", "discovery-face", 0, 0, embedded=False),
        Face("discovery-name-match", "discovery-name", 1, 1, models=(DISCOVERY_MODEL,)),
    )),
    Page("discovery-10", "discovery", 10, (
        Face("discovery-alias-match", "discovery-alias", 0, 2, models=(DISCOVERY_MODEL,)),
        Face("discovery-unassigned", None, 1, 0, models=(DISCOVERY_MODEL,)),
    )),
    # Global discovery (#67): matching faces outside the reference library/document/page.
    Page("discovery-global-1", "discovery-global", 1, (
        Face("discovery-global-assigned", "discovery-face", 0, 0, models=(DISCOVERY_MODEL,)),
        Face("discovery-global-unassigned", None, 1, 0, models=(DISCOVERY_MODEL,)),
    )),
    # Shared filters (#52): the reviewer's face precedes the curator's mention,
    # so the document's latest change is the curator's.
    Page("shared-ledger-1", "shared-ledger", 1,
         (Face("shared-hana-face", "shared-hana", 0, 5, embedded=False),)),
    Page("shared-ledger-2", "shared-ledger", 2,
         mentions=(Mention("shared-ivo-mention", "shared-ivo", "Ivo Ledger recorded the shared filter ledger."),)),
    Page("shared-mirror-1", "shared-mirror", 1),
    Page("deactivated-ledger-1", "deactivated-ledger", 1,
         mentions=(Mention("deactivated-olga-mention", "deactivated-olga",
                           "Olga Expiry signed the deactivated reviewer ledger."),)),
    *(Page(f"pagination-{i}", f"pagination-{i}", 1,
           mentions=(Mention(f"pagination-{i}", f"pagination-{i}",
                             f"Pagination Person {i:02} recorded this ledger."),))
      for i in range(1, PAGINATION_ITEMS + 1)),
    # #41: independent cross-library appearances and a mention-only candidate.
    Page("reference-faces-1", "reference-faces", 1, (
        Face("reference-ada-manual", "ada", 0, 0, "manual", embedded=False),
        Face("reference-ada-automatic", "ada", 1, 0, embedded=False),
        Face("reference-emil", "emil", 2, 1, "manual", embedded=False),
    ), (Mention("reference-nora", "nora", "Nora Svoboda compared the reference appearances."),)),
    # Issue #64: stored, finite geometry that cannot be aligned, beside a valid
    # control. Independent keys keep existing media, reviews and timestamps intact.
    Page("alignment-1", "alignment", 1, (
        Face("alignment-coincident", None, 0, 2, embedded=False, coincident_keypoints=True),
        Face("alignment-valid", None, 1, 3, embedded=False),
    )),
    # Issue #36: a long page with sparse, repeated and multiline mentions
    # between unannotated passages, for focus modes, context and the minimap.
    Page("teleprompter-1", "teleprompter", 1,
         (Face("teleprompter-ada", "ada", 0, 0, embedded=False, box=(600, 200, 150, 175)),),
         (Mention("teleprompter-ada", "ada", "Ada Novak opened the reading room."),
          Mention("teleprompter-viktor", "viktor", "Viktor Marek brought the glass plates.", "verified"),
          Mention("teleprompter-nora", "nora", "Nora Svoboda copied the index.", "manual"),
          # #176: spans follow each record's own line (its context), so every
          # repeat has its own record; reruns add them beside earlier records.
          Mention("teleprompter-ada-16", "ada", "Ada Novak checked the plates against the ledger."),
          Mention("teleprompter-ada-29", "ada", "Ada Novak compared the index with the plates."),
          Mention("teleprompter-ada-33", "ada",
                  "The final entry of the day was written by Ada\nNovak before the room was closed."),
          Mention("teleprompter-viktor-25", "viktor",
                  "Viktor Marek photographed the sketch for the album.", "verified")),
         lines=TELEPROMPTER_LINES),
    Page("teleprompter-wrap-2", "teleprompter", 2, (),
         (Mention("teleprompter-wrap-ada", "ada", "Ada Novak checked the final entry."),),
         lines=TELEPROMPTER_WRAPPED_LINES),
    *PAGE_STRIP_PAGES,
    *SIDEBAR_PAGES,
    Page("creation-user-1", "creation-user", 1),
    Page("creation-key-1", "creation-key", 1),
    Page("creation-legacy-1", "creation-legacy", 1),
    # #149: a verified page may still hold unverified evidence (an unassigned face).
    Page("verification-done-1", "verification-done", 1,
         (Face("verification-unassigned", None, 0, 0, embedded=False),)),
    Page("verification-done-2", "verification-done", 2),
    *(Page(f"verification-partial-{i}", "verification-partial", i) for i in range(1, 4)),
    *(Page(f"verification-most-{i}", "verification-most", i) for i in range(1, 5)),
    # #173: evidence that stays linked when the person is replaced through PUT.
    Page("put-replace-1", "put-replace", 1,
         (Face("put-replace-face", "put-replace", 0, 0, embedded=False),),
         (Mention("put-replace-mention", "put-replace", "Pia Replace signed the register."),)),
    # #176: one name in verified, automatic and unlinked mentions, a reassigned
    # look-alike, and "Marta Plain" left as plain text for Create mention.
    Page("mention-editing-1", "mention-editing", 1, (),
         (Mention("mention-edit-verified", "mention-edit-jan", MENTION_EDITING_LINES[0], "verified"),
          Mention("mention-edit-automatic", "mention-edit-jan", MENTION_EDITING_LINES[1]),
          Mention("mention-edit-unlinked", "mention-edit-jan", MENTION_EDITING_LINES[2], None),
          Mention("mention-edit-manual", "mention-edit-jan", MENTION_EDITING_LINES[4], "manual",
                  recorded="J. Bulk")),
         lines=MENTION_EDITING_LINES),
)

# Pages the seed verifies once as the reviewer; reruns keep later review edits.
VERIFIED_PAGES = (
    "verification-done-1", "verification-done-2", "verification-partial-1",
    "verification-most-1", "verification-most-2", "verification-most-3",
)

ISSUE8_IMAGE_URL = "https://preview.invalid/issue8/portrait.png"

ISSUE8_IMAGE_PAGE = Page("issue8-image", "issue8-direct", 1, (Face("issue8-image-face", None, 0, 2, embedded=False),), has_layout=False)


# #114: reuse stable, linked local-media fixtures for independent breadcrumb
# metadata states. These entry points add no records and preserve review edits.
BREADCRUMB_PAGES = {
    "named": "page-gallery-1",
    "missing-number": "page-gallery-9",
    "unnamed": "legacy-document-1",
    "unregistered": "scan-only-1",
    "long-name": "table-width-long-1",
}
# A named person whose profile breadcrumb shows the name instead of the UUID.
BREADCRUMB_PERSON = "ada"
