# Wiki publishing

The [GitHub wiki](https://github.com/DCGM/PeopleGatorApp/wiki) is generated from
this repository. Change its pages here, through a pull request; edits made in the
wiki itself are overwritten by the next publication.

All documentation lives in `docs/wiki/`, one folder per manual:

| Path | Role |
| --- | --- |
| [`SIDEBAR.md`](../SIDEBAR.md) | Table of contents. Every Markdown file it links becomes a wiki page named after the link text, for example *Development setup* → `Development-setup`. |
| [`HOME.md`](../HOME.md) | Front page. |
| [`user-manual/`](../user-manual/) | User Manual overview pages and the English (`en/`) and Czech (`cs/`) chapters. Keep both languages equivalent. |
| [`developer-manual/`](./) | Developer Manual: setup, architecture, database, migrations, seeding, testing and this page |
| [`api-manual/`](../api-manual/) | API Manual: API overview, keys, filters, portraits and face crops |
| [`deploy-manual/`](../deploy-manual/) | Deploy Manual: deployment, setup, hosts, utility, backups, maintenance and monitoring |
| [`images/`](../images/) | Images used by wiki pages; copied into the wiki. |
| [`publish.py`](../publish.py) | Builds and checks the wiki. |

`CONTRIBUTING.md` stays at the repository root, where GitHub expects it, and is
published as the *Contributing* page. When the wiki is built, relative links to
other listed pages become wiki links, images are copied, and links to any other
file, such as source code, point to it on GitHub. Each generated page ends with
a link to its source.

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

1. Write the Markdown file in the folder of its manual.
2. Link it from `SIDEBAR.md` under its manual, and from that manual's overview page.
3. Use relative links to repository files; never link to wiki URLs from the source.
4. For User Manual changes, update both languages and capture desktop screenshots
   with [`../evidence/issue55/capture.cjs`](../../evidence/issue55/capture.cjs) or a
   similar script against seeded synthetic data.
