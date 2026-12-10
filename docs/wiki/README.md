# Wiki publishing

The [GitHub wiki](https://github.com/DCGM/PeopleGatorApp/wiki) is generated from
this repository. Change its pages here, through a pull request; edits made in the
wiki itself are overwritten by the next publication.

| File | Role |
| --- | --- |
| [`_Sidebar.md`](_Sidebar.md) | Table of contents. Every Markdown file it links becomes a wiki page named after the link text, for example *Development setup* → `Development-setup`. |
| [`Home.md`](Home.md) | Front page. |
| `*-Manual.md`, [`Uzivatelska-prirucka.md`](Uzivatelska-prirucka.md) | Manual overview pages. |
| [`user-manual/en/`](user-manual/en/), [`user-manual/cs/`](user-manual/cs/) | English and Czech User Manual chapters. Keep both languages equivalent. |
| [`images/`](images/) | Images used by wiki pages; copied into the wiki. |
| [`publish.py`](publish.py) | Builds and checks the wiki. |

Pages elsewhere in the repository (for example [`../DEVELOPMENT.md`](../DEVELOPMENT.md))
stay where they are and keep working in the repository. When the wiki is built,
relative links to other listed pages become wiki links, images in this directory
are copied, and links to any other file point to it on GitHub. Each generated
page ends with a link to its source.

## Check and preview

From the repository root:

```sh
python3 docs/wiki/publish.py check          # broken files or anchors fail
python3 docs/wiki/publish.py build /tmp/wiki
python3 -m unittest discover -s docs/wiki
```

`check` runs in CI for every pull request. After a push to `main`, CI publishes
the build to the wiki. The wiki must exist first: an administrator creates any
first page once in the repository's **Wiki** tab.

## Adding a page

1. Write the Markdown file, here or next to the code it describes.
2. Link it from `_Sidebar.md` under its manual, and from that manual's overview page.
3. Use relative links to repository files; never link to wiki URLs from the source.
4. For User Manual changes, update both languages and capture desktop screenshots
   with [`../evidence/issue55/capture.cjs`](../evidence/issue55/capture.cjs) or a
   similar script against seeded synthetic data.
