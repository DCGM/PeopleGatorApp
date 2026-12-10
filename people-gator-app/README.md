# People Gator browser app

Vue 3/TypeScript application for browsing registered documents, annotating
their pages, searching people and editing person identities and evidence. Vite
builds the app; Vue Router, TanStack Vue Query and Table, Tailwind CSS 4 and
shadcn-vue/Reka UI provide its screen, server-state and interaction layers.

## Development

Use Node `^22.18.0 || >=24.12.0` (CI uses Node 24), then from this directory:

```sh
npm ci --prefer-offline --no-audit --no-fund
```

Start the API/database following [Development](../docs/wiki/developer-manual/LOCAL_SETUP.md) and set
`.env.local` as shown there. `VITE_API_BASE_URL=http://localhost:8000` is required
for the native local workflow; without it the client falls back to a remote
development server. The app reads `/api/v1/app-config` at startup: when the API
sets a public login (Development uses `test` / `test`), it signs in as that
account by itself; otherwise it shows the login page. Browser `VITE_*` values
are public build inputs; never put credentials in them.

```sh
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
npm run build
npm run test:unit -- --run
```

`build` performs type checking and compilation. `npm run type-check` and
`npm run build-only` run those checks separately. Lint and formatting commands
auto-write files; inspect their changes before committing.

## Code map

- `src/router/` and `src/views/`: Documents list, page editor, People search,
  person profile and login; `/scans` only redirects old links. `router/auth.ts`
  sends visitors without a session to the login page.
- `src/query/`: generated-client integration, auth, cache keys and mutations;
  `src/app-config.ts` loads the public login.
- `src/viewmodels/`: filter/URL state, assignment and screen presentation logic.
- `src/components/custom/`, `src/components/ui/`: screen components and shared
  shadcn-vue primitives.
- `src/client/`: generated OpenAPI SDK; regenerate from the local API schema
  using [these instructions](../docs/wiki/developer-manual/ADDING_A_FEATURE.md#6-regenerate-the-browser-apps-api-client).
- `src/__tests__/`: Vitest query, viewmodel and component checks.

Read [Architecture](../docs/wiki/developer-manual/ARCHITECTURE.md),
[Search filters](../docs/wiki/api-manual/SEARCH_FILTERS.md), [Contributing](../CONTRIBUTING.md) and
[AGENTS.md](../AGENTS.md) before changes. Production Docker builds require
`--build-arg VITE_API_BASE_URL=/` for a same-origin reverse proxy; see
[Deployment](../docs/wiki/deploy-manual/SELF_HOSTED.md#production-images-without-compose).
