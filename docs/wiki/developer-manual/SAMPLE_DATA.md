# Sample data

PeopleGatorApp ships synthetic sample data ("the seed"): made-up people,
documents, scanned pages, faces and text mentions. It fills local instances and
every PR preview, so a reviewer can try a feature without real archive data.

## Load it

From `people-gator-api/`, after `migrate`:

```sh
uv run --locked python -m people_gator_api.cli.seed
```

It prints links to the most useful examples. Running it again adds only what is
missing; edits made by reviewers are kept.

## Where it lives

| File | Contains |
| --- | --- |
| `seeding/fixtures.py` | The data: people, documents, pages, faces, mentions, with stable keys |
| `seeding/media.py` | Generated page images and layouts |
| `seeding/preview.py` | Loads everything through the normal repositories |
| `tests/services/persistence/test_preview_seed.py` | Checks the seed, including running it twice |
| [Sample data scenarios](SEED_SCENARIOS.md) | What each example demonstrates and how to open it |

## Adding an example for your feature

Every visible feature needs an example in the seed (see `AGENTS.md`):

1. Add a small scenario with a new stable key in `fixtures.py`, using only
   synthetic names and generated images.
2. Load it through the repositories and API schemas in `preview.py`, never with
   raw SQL.
3. Make it safe to run again: it must not duplicate records or undo reviewers'
   edits on an existing preview. To change existing seed records, write a small,
   explicit upgrade step.
4. Test it in `test_preview_seed.py` and run the seed twice locally.
5. Describe it in [Sample data scenarios](SEED_SCENARIOS.md).

## Starting fresh

The seed remembers what it created in `peoplegator_api/preview-seed.json` in
storage. To start over, remove both the database and the storage folder
([Getting started](LOCAL_SETUP.md#start-again-from-scratch)).
