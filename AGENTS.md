# Implementation workflow

Read [CONTRIBUTING.md](CONTRIBUTING.md) for the `main`-based contribution workflow,
the [Developer Manual](docs/wiki/developer-manual/DEVELOPER_MANUAL.md) for the architecture,
[code map](docs/wiki/developer-manual/CODE_MAP.md) and
[steps for adding a feature](docs/wiki/developer-manual/ADDING_A_FEATURE.md), and
[Local setup](docs/wiki/developer-manual/LOCAL_SETUP.md) and
[Testing](docs/wiki/developer-manual/TESTING.md) for local development and test stores.
Do all work in a dedicated Git worktree, as described in [Worktrees](#worktrees).

All future implementation jobs must follow this GitHub workflow:

**GitHub issue → issue branch → commits for functional units → pull request.**

1. Start from a GitHub issue. Read its full description and acceptance criteria
   before implementing. Reuse the relevant existing issue; if none exists, create
   one describing the problem, intended behavior and scope, then work against it.
2. Create or reuse a dedicated branch for that issue, with the issue number in
   its name (for example, `issue2` or `issue/2-description`). Base new branches on
   the intended PR target. Check the branch out in its own new worktree before
   making any change, and do all further work there. Keep implementation work
   off the default branch.
3. Commit as each coherent functional unit is complete and appropriately
   verified. Make partial implementation commits reviewable and working; do not
   wait until the entire issue is finished to commit everything together. Scope
   each commit to its functionality and use a clear message explaining the change.
4. Push the issue branch and create or update its pull request. Link the GitHub
   issue, describe the resulting behavior, and record relevant validation and
   material limitations. Use the [default PR template](.github/pull_request_template.md)
   and current [PR guidance](CONTRIBUTING.md#writing-a-pull-request), starting with
   **Solution TL;DR** and including desktop/mobile screenshots for each major
   frontend change as required there. Keep the PR description and evidence
   current as the implementation changes. Use a draft PR when work is still
   incomplete, including when required screenshot evidence is blocked.
5. Address review and CI findings with further focused commits on the same issue
   branch. Finish through the pull request workflow; merge only when the user has
   authorized merging. Do not include unrelated work in the commits or PR.
6. After the PR merges, clean up its worktree and local branch as described in
   [Worktrees](#worktrees).

# Worktrees

The original `PeopleGatorApp/` checkout is locked to `main`: it always has the
`main` branch checked out at the latest `origin/main`. Agents only update it
with `git pull --ff-only` and run `git worktree` commands from it. Never switch
branches, edit, build, install, test, run servers or commit there. If it is not
clean on `main`, or cannot fast-forward, stop and tell the user instead of
fixing it.

Agents work exclusively in `../PeopleGatorApp-worktrees/` (relative to the main
checkout), with each worktree in its own folder there. Do not create worktrees
anywhere else.

- **Implementation:** one folder per issue, named `issue<N>-<slug>`.

  ```bash
  git fetch origin
  # New branch from main:
  git worktree add -b issue/<N>-<slug> ../PeopleGatorApp-worktrees/issue<N>-<slug> origin/main
  # Existing branch:
  git worktree add ../PeopleGatorApp-worktrees/issue<N>-<slug> issue/<N>-<slug>
  ```

- **Review:** reviewers also create a fresh worktree, named `review-pr<N>`.
  Use a detached checkout for read-only review; check out the PR branch instead
  when pushing review fixes.

  ```bash
  git fetch origin pull/<N>/head
  git worktree add --detach ../PeopleGatorApp-worktrees/review-pr<N> FETCH_HEAD
  ```

- Run installs, tests, seeds and dev servers from inside the worktree. Never
  touch another agent's worktree.
- **Cleanup after merge:** confirm the PR is merged
  (`gh pr view <N> --json state`) and that the worktree has no uncommitted or
  unpushed work. Stop its dev servers and containers and drop disposable
  databases created for it, then update the main checkout and remove the
  worktree and local branch:

  ```bash
  git pull --ff-only   # in the main checkout, on main
  git worktree remove ../PeopleGatorApp-worktrees/<folder>
  git branch -d <branch>
  git worktree prune
  ```

  Remove review worktrees once the review is finished or the PR is merged or
  closed. If a worktree holds unpushed work, ask the user before removing it.

# Keeping pull-request previews representative

The preview seed is part of the application's maintained interface. Whenever you
add or change user-visible behavior, API schemas, persistence contracts, source
relationships, vectors, media formats, authentication attribution, or filters:

1. Update `people-gator-api/src/people_gator_api/seeding/` in the same change.
   Keep existing examples compatible and add a small, usable scenario for new
   functionality. Include the linked records and local media it needs; a schema
   default alone does not demonstrate a feature.
2. Keep all seed database reads/writes behind `persistence.contracts.Database`
   and its repositories. Use validated API request schemas and real actor
   contexts. Use the `Filesystem` contract and canonical media-key helpers for
   files. Do not seed through raw SQL, ORM models, or backend client shortcuts.
3. Preserve stable fixture keys, source UUID identities, and checkpoint IDs.
   Preview redeployments retain their database and storage. Reruns must add
   missing examples without duplicating records, undoing review edits, resetting
   evidence assignments, or changing last-processed timestamps unnecessarily.
   When a feature needs an upgrade to existing seed records, implement an explicit,
   narrowly scoped additive upgrade rather than resetting the preview database.
4. Keep fixtures synthetic, deterministic and self-contained. Do not copy real
   user data, add usable credentials, download external images, or require an
   embedding/OCR service. Register named models before inserting finite vectors
   of the matching dimension. Keep faces/keypoints and OCR polygons inside the
   stored page image, and ensure seeded links resolve in the application.
5. Extend `tests/services/persistence/test_preview_seed.py` with meaningful
   coverage for the new scenario. Check the feature through repository queries
   or media services, not just record counts. Retain rerun/edit-preservation and
   interrupted-checkpoint recovery coverage. Run the seed twice against an
   isolated, migrated PostgreSQL database and disposable local storage.
6. Update `docs/wiki/developer-manual/SEED_SCENARIOS.md` with the coverage and a way
   to explore it. Preserve PR deployment order: storage initialization, schema
   migration, seed, then backend/frontend startup. Seed failure must prevent the
   candidate deployment from being marked successful.

The CI workflow (`.github/workflows/ci.yml`) smoke-tests the real
migration/seed CLI twice in a separate `ci_seed` database and runs the seed
integration tests with `PEOPLE_GATOR_SCHEMA_TEST_URL`. Its deploy jobs run
`deploy/people-gator-deploy` from the checked-out commit (a PR deploys with its
own branch's deploy code; staging uses `main`, releases the tag) configured by
a short list of repository variables and secrets per environment (`PREVIEW_*`,
`STAGING_*`, `PRODUCTION_*`), as described in `docs/wiki/deploy-manual/GITHUB_SETUP.md`. Keep that
list to the database, storage, telemetry and users; prefer a convention over a
new setting. The shared PostgreSQL/Traefik stack is operator-run (`deploy/infrastructure`); the utility only checks it. Deployment lifecycle,
workflow and runner-guard tests live in `deploy/people-gator-deploy/tests/`;
update them with any change to the workflow's deploy steps, the configuration
schema or the runner guard. Keep credentials in GitHub Environment secrets
and host state directories, never in Git.

# Search and filter panels throughout the application

These rules apply everywhere in the application that provides search or filters,
including documents, scans, entities and annotation/discovery controls. Apply
these rules to new panels and changes to existing panels while retaining each
screen's filter semantics.

- Use 100% of the parent element's available width. Arrange controls in natural
  DOM order, left to right, using `display: flex`, `flex-direction: row` and
  `flex-wrap: wrap`. Use flexbox, not CSS floats, and include gaps in width
  calculations to avoid horizontal overflow.
- Search is always the first control, before filters and actions. A filters-only
  panel must not invent a nonfunctional search field.
- Search and every filter participate in one wrapping flex container. At `sm`
  (640px and wider, including `lg`), the search item reserves the first two thirds
  of the first line. Include the following gap in that reserved width. These
  proportions refer to the parent panel, not the viewport, and apply only to
  the search item on the first line. Subsequent filter rows use the full panel
  width; never confine filters to a separate narrow column or wrapping region.
- Filter boxes fit their content, with no fixed minimum widths, growing flex
  items or equal-width columns. Cap them at the available parent width to avoid
  overflow. Use no external labels on panel selectors: every selector identifies
  its filter inside the control, including dates, and retains an accessible name.
- When filters do not fit, collapse them behind one sliders icon button and keep
  search available beside it. Use the pattern the screen already has:
  - List screens (Documents, People): the filter sidebar becomes a `Sheet`
    drawer below 1024px.
  - Shared `SearchFilterPanel` panels: below 640px a `Collapsible` expands the
    filters below the search row across the full panel width.
  - Compact headers with a few on/off filters, such as the page strip: inline
    `Toggle`s when the header is wide enough for one line, otherwise a
    `DropdownMenu` of checkbox items. Switch on the header's own width with a
    container query, not the viewport, and show the active count on the button.

  The button needs an accessible name, an expanded state and keyboard operation.
  Collapsing preserves search and all selected values.
- Give each on/off filter option an icon, the same one inline and in the menu.
- Use standard shadcn-vue setting controls: Input/InputGroup, Select,
  Popover/Command or Combobox for multi-select, Calendar, Button, Toggle,
  DropdownMenu, Sheet and Collapsible.
  Use standard variants and sizes; panel combobox triggers share the default
  control height. Use comboboxes for assignment and unassigned-face choices too.
  Show the result count as the last element in the search InputGroup, after the
  clear-search button. Only layout changes are allowed: width,
  flex basis/grow/shrink, wrapping, spacing, alignment and responsive placement.
  Do not override colors, backgrounds, borders, rounding, shadows, typography,
  or hover/focus/disabled states, or modify `src/components/ui/` for these panels.
  Shared filter controls must follow these same restrictions.
- Display active filters as standard outline Badge tags rendered as `<small>`
  in a separate wrapping area below the panel, outside its container/card and before results. Each tag names
  its filter type and value and has an accessible circular X removal button
  (`rounded-full` on the standard ghost icon button), including
  removal of individual multi-select values. Removal updates the setting
  control, URL and results immediately. A standard clear-all button preserves
  search text; clearing search is a separate action. Tags stay accessible when
  mobile settings are collapsed and never overflow the parent. Hide the entire
  area when no filters are active.
- Keep keyboard navigation, standard focus states, and light/dark themes usable.

# Keep UI simple

Use short, familiar labels. Avoid verbose explanations, redundant status text and
instructions that repeat obvious controls. Add helper text only when needed for
a decision or error recovery, and keep it to one short sentence.

# Documentation wiki

All documentation lives in `docs/wiki/`, one folder per manual (`user-manual/`,
`developer-manual/`, `api-manual/`, `deploy-manual/`), and is published as the
GitHub wiki; never edit the wiki directly. Put a new guide in its manual's
folder and list it in `docs/wiki/SIDEBAR.md` and on that manual's overview page. When user-visible behavior changes, update the English and Czech User
Manual pages together, with desktop screenshots of synthetic data, and run
`python3 docs/wiki/publish.py check`. See [docs/wiki/developer-manual/WIKI_PUBLISHING.md](docs/wiki/developer-manual/WIKI_PUBLISHING.md).
