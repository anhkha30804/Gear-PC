# GearPC Web

The storefront and staff workspace of GearPC, a PC hardware shop. Built with Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS 4, TanStack Query and next-intl.

## What is in it

| Area | Features |
|---|---|
| Storefront | Browsing, search and filters, product pages with variants, reviews, cart |
| PC builder | Part by part selection, live prices, compatibility check, save and share |
| Account | Sign-up with OTP, sign-in (including Google), password recovery, profile, addresses |
| Checkout and orders | Discount codes, VNPAY payment, order history, cancellation, reviews |
| AI assistant | Chat, consultation, comparison and product evaluation (off by default) |
| Employee | Orders, invoices, catalog, discounts, suppliers, payments, customers, reviews |
| Admin | Dashboard, sales reports, employee accounts, search index |

Pages exist in Vietnamese (`/vi`) and English (`/en`). All data comes from live APIs; there is no runtime mock data.

## Architecture

The browser only talks to this application. Its route handlers act as a backend for frontend (BFF):

```mermaid
flowchart LR
    browser[Browser] -- "/api/backend/*" --> bff["Next.js route handlers"]
    browser -- "/api/ai/*" --> bff
    bff --> gw["API Gateway :8080"]
    gw --> services[Java services]
    gw -- "/ai-service/**" --> agent[AI agent]
```

The route handlers:

- keep access and refresh tokens in HttpOnly cookies, out of reach of page scripts;
- refresh an expired access token and retry once;
- preserve the `{data, message, errors}` response envelope, where `message` is a fixed key and details stay in `errors`;
- pass the assistant's server-sent events through as they arrive.

Protected pages rely on the backend's role checks. A missing or expired session leads to sign-in; a signed-in user without the role sees a forbidden page.

## Getting started

Requirements: Node.js 22 and the backend on `http://localhost:8080` (see the [backend README](../server/README.md)).

```powershell
corepack enable
```

```powershell
yarn install
```

```powershell
yarn dev
```

Open `http://localhost:3000/vi`.

## Configuration

Copy `.env.example` to `.env.local` only to override a default.

| Variable | Default | Purpose |
|---|---|---|
| `BACKEND_API_URL` | `http://localhost:8080` | API gateway |
| `AI_API_URL` | `http://localhost:8080/ai-service/api/v1` | AI agent, behind the gateway |
| `NEXT_PUBLIC_AI_ENABLED` | off | Turns the AI features on |
| `NEXT_PUBLIC_APP_URL` | `http://localhost:3000` | Public address of this application |
| `GOOGLE_CLIENT_ID` | empty | Shows Google sign-in; set the same value in the backend |

### AI features

With the switch off, the assistant, the "Ask AI" buttons and product comparison are hidden, `/assistant` redirects to the home page and `/api/ai/*` answers 503. To turn them on:

```powershell
$env:NEXT_PUBLIC_AI_ENABLED='true'; yarn dev
```

The value is read at build time, so set it before `yarn build` too. The switch is in `src/lib/config/features.ts`. The same file keeps the PC builder's ready-made builds and auto-optimize off, as no service provides them yet. The compatibility check comes from the catalog service and does not depend on the AI.

### Google sign-in

Create a Google Identity Services web client. The web app reads `GOOGLE_CLIENT_ID` at runtime through `/api/config`. The backend verifies the ID token and links it to an existing account, so a customer registers once to provide a phone number and address.

## Project layout

```text
src/
  app/          routes, including the BFF handlers in app/api
  features/     one folder per domain: catalog, cart, orders, assistant, admin, ...
  components/   shared layout and UI components
  lib/          API client, configuration, domain enums, BFF proxy
  i18n/         Vietnamese and English messages
e2e/            Playwright layout tests
```

### Contracts

Each domain keeps its request validation and response models together:

```text
src/features/<domain>/contracts/
  requests.ts    Zod schemas and request types
  dto.ts         transport types from the generated OpenAPI schemas
  responses.ts   response models owned by the frontend
```

Generated types stop at `dto.ts`. API adapters map them to the models the UI uses, so regenerating them cannot silently change the interface. Shared request types and the response envelope live in `src/lib/api/contracts/`.

## API types

OpenAPI snapshots are committed in `src/lib/api/openapi/`, and the types generated from them in `src/lib/api/generated/`. Do not edit the generated files. With the backend and the AI running:

```powershell
yarn api:sync
```

```powershell
yarn api:check
```

## Testing

| Command | What it checks |
|---|---|
| `yarn lint` | ESLint |
| `yarn next typegen` then `yarn typecheck` | TypeScript |
| `yarn api:check` | Generated types match the snapshots |
| `yarn test:run` | Vitest unit and component tests |
| `yarn test:e2e` | Playwright layout tests of the assistant, with a stubbed API |
| `yarn build` | Production build |

Before the first `yarn test:e2e`, run `yarn playwright install chromium`.

## Deployment

`Dockerfile` builds a standalone image that serves port 3000 as a non-root user. Backend addresses and the Google client ID are read at runtime; `NEXT_PUBLIC_*` values are fixed when the image is built.

The workflow `.github/workflows/client.yml` runs the checks above and publishes `web-frontend` to GHCR from `main` and `release/vX.Y.Z` branches. It is currently disabled on GitHub.
