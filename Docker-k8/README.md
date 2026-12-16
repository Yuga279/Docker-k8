# Todo App — React + Node.js + Neon Postgres (TypeScript)

```
backend/    Express 5 REST API in TypeScript (pg, zod, helmet, redis), SQL migrations, tests
frontend/   React 19 + Vite SPA in TypeScript, served by nginx in production
k8s/        Kubernetes manifests (Kustomize)
docker-compose.yml
```

Requires **Node 20.6+** (`nvm use 22`).

## 1. Database (Neon)

1. Create a project at <https://console.neon.tech>.
2. Copy the **pooled** connection string (host contains `-pooler`).
3. `cp backend/.env.example backend/.env` and set `DATABASE_URL`.
4. Run migrations:

```bash
cd backend
npm install
npm run migrate
```

## 2. Run locally

```bash
# terminal 1
cd backend && npm run dev        # http://localhost:4000

# terminal 2
cd frontend && npm install && npm run dev   # http://localhost:5173 (proxies /api)
```

## 3. Run with Docker

```bash
docker compose up --build        # http://localhost:8080
```

Requires Docker Desktop and `backend/.env` (with `DATABASE_URL`).

Startup order: `migrate` applies pending migrations and exits → `backend` starts and
must pass `/readyz` (DB reachable) → `frontend` (nginx) starts on port 8080.
nginx serves the SPA and proxies `/api` to the backend, so no CORS config is needed.

Useful commands:

```bash
docker compose logs -f backend   # follow API logs
docker compose down              # stop everything
```

## Local Postgres instead of Neon

Neon is the default. To work fully offline, [docker-compose.localdb.yml](docker-compose.localdb.yml)
adds a `postgres:18-alpine` container (user/password/db `todo`, data in the `pgdata` volume,
published on `127.0.0.1:5432`) and points the app at it.

**Whole stack in Docker on local Postgres:**

```bash
docker compose -f docker-compose.yml -f docker-compose.localdb.yml up --build -d
docker compose -f docker-compose.yml -f docker-compose.localdb.yml down      # keep data
docker compose -f docker-compose.yml -f docker-compose.localdb.yml down -v   # also wipe data
```

**API on your machine (`npm run dev`) with only Postgres in Docker:**

```bash
cd backend
npm run db:local        # start just the Postgres container
npm run migrate:local   # create tables
npm run dev:local       # API on :4000 using backend/.env.localdb
```

Inspect the data: `docker compose -f docker-compose.yml -f docker-compose.localdb.yml exec postgres psql -U todo -d todo`
(or connect any SQL client to `localhost:5432`, user/password `todo`).

Back to Neon: run plain `docker compose up -d` / `npm run dev` again; nothing else changes.

## 4. Run on Kubernetes

Manifests are applied with Kustomize (built into `kubectl`):

```
k8s/base/               the app, using Neon            → kubectl apply -k k8s/base
k8s/overlays/localdb/   base + in-cluster Postgres     → kubectl apply -k k8s/overlays/localdb
```

```
namespace "todo"
├─ backend   Deployment (2 replicas) + Service + PDB
│            initContainer runs migrations (retries ~60s while the DB starts);
│            probes: /healthz (liveness), /readyz (readiness)
├─ frontend  Deployment (2 replicas, nginx) + Service + PDB
├─ redis     Deployment + Service, password-protected (requirepass)
├─ postgres  StatefulSet + 1Gi PVC + headless Service      (localdb overlay only)
├─ Ingress   todo.local → frontend (nginx proxies /api → backend)
└─ Secret    todo-db: DATABASE_URL, REDIS_PASSWORD (+ POSTGRES_PASSWORD in localdb)
```

**Local cluster (Docker Desktop Kubernetes):**

```bash
# 1. Build images (Docker Desktop's cluster sees local images)
docker compose build backend frontend          # tags todo-backend/todo-frontend:1.0.0

# 2. Secrets (gitignored)
cp k8s/base/secrets.env.example k8s/base/secrets.env              # DATABASE_URL + REDIS_PASSWORD
cp k8s/overlays/localdb/localdb.env.example k8s/overlays/localdb/localdb.env   # localdb only

# 3. Deploy ONE of:
kubectl apply -k k8s/base                      # app on Neon
kubectl apply -k k8s/overlays/localdb          # app on in-cluster Postgres
kubectl -n todo rollout status deploy/backend

# 4. Open it
kubectl -n todo port-forward svc/frontend 8090:80   # → http://localhost:8090
```

For `http://todo.local` instead, install an Ingress controller once
(`kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/main/deploy/static/provider/cloud/deploy.yaml`)
and add `127.0.0.1 todo.local` to `C:\Windows\System32\drivers\etc\hosts`.

**Reach Redis / Postgres from your machine** (the cluster equivalent of the ports Compose publishes):

```bash
kubectl -n todo port-forward svc/redis 6380:6379        # redis-cli -p 6380, user "default" + REDIS_PASSWORD
kubectl -n todo port-forward svc/postgres 5433:5432     # localdb: psql -h localhost -p 5433 -U todo todo
kubectl -n todo exec postgres-0 -- psql -U todo -d todo # or open psql inside the pod
```

Add `127.0.0.1 todo.local` to your hosts file (`C:\Windows\System32\drivers\etc\hosts`) and open
<http://todo.local>. Without an Ingress controller: `kubectl -n todo port-forward svc/frontend 8080:80`.

For **minikube** run `minikube image load todo-backend:1.0.0 todo-frontend:1.0.0` after building;
for **kind** use `kind load docker-image ...`.

**Real cluster:** push the images to a registry, point the `images:` block in
`k8s/base/kustomization.yaml` at them (`kustomize edit set image ...`), and enable the TLS block in
`k8s/base/ingress.yaml`. For production data prefer Neon (or another managed Postgres) over the
single-replica `localdb` StatefulSet, which has no backups or failover.

Useful commands:

```bash
kubectl -n todo get pods
kubectl -n todo logs deploy/backend -c migrate   # migration output
kubectl -n todo logs -f deploy/backend
kubectl delete -k k8s/overlays/localdb          # remove everything (or -k k8s/base)
kubectl -n todo delete pvc -l app=postgres       # also delete Postgres data (localdb)
```

## Redis caching

`GET /api/todos` uses cache-aside through Redis ([cachedTodoRepository.ts](backend/src/cachedTodoRepository.ts)):

- Cache hit → served from Redis; miss → read from Postgres and cached for `CACHE_TTL_SECONDS` (default 60).
- Create / update / delete invalidate the cached list.
- Fail-open: if Redis is down the API logs a warning and reads Postgres directly.
- Every list response carries `X-Cache: HIT | MISS | BYPASS` (see browser dev tools → Network).
- Caching is off when `REDIS_URL` is unset (the default for `npm run dev`).

Docker Compose and Kubernetes both run Redis (`redis:8-alpine`, no persistence, 64 MB LRU) and set
`REDIS_URL=redis://redis:6379`.

**Redis requires a password** (`requirepass`), read from `REDIS_PASSWORD`:

| Where           | Set it in                                   |
| --------------- | ------------------------------------------- |
| Docker Compose  | `Docker-k8/.env` (gitignored; copy `.env.example`). Compose refuses to start without it. |
| `npm run dev:local` | Same `Docker-k8/.env`, loaded automatically |
| Kubernetes      | `k8s/base/secrets.env` → `todo-db` Secret   |

Watch it work (redis-cli reads the password from `REDISCLI_AUTH`):

```bash
docker compose exec redis sh -c 'REDISCLI_AUTH="$REDIS_PASSWORD" redis-cli monitor'          # Docker
kubectl -n todo exec deploy/redis -- sh -c 'REDISCLI_AUTH="$REDIS_PASSWORD" redis-cli monitor'  # Kubernetes
```

To change the password: edit `.env`, then `docker compose up -d` (recreates Redis and the backend).

## API

| Method | Path              | Body                                 |
| ------ | ----------------- | ------------------------------------ |
| GET    | `/api/todos`      | –                                    |
| POST   | `/api/todos`      | `{ "title": "..." }`                 |
| PATCH  | `/api/todos/:id`  | `{ "title"?: "...", "completed"?: bool }` |
| DELETE | `/api/todos/:id`  | –                                    |
| GET    | `/healthz`        | liveness                             |
| GET    | `/readyz`         | readiness (checks DB)                |

## Scripts

| Where     | Command             | What it does                                         |
| --------- | ------------------- | ---------------------------------------------------- |
| backend   | `npm run dev`       | Run `src/server.ts` with `tsx`, restart on change    |
| backend   | `npm test`          | Run tests (`node:test` + `tsx`, no DB needed)        |
| backend   | `npm run typecheck` | Type-check `src` and `test`                          |
| backend   | `npm run build`     | Compile to `dist/` (what Docker/K8s run)             |
| backend   | `npm run migrate`   | Apply migrations using `.env`                        |
| frontend  | `npm run dev`       | Vite dev server                                      |
| frontend  | `npm run build`     | Type-check, then bundle to `dist/`                   |

Shared contract: `Todo` and `TodoRepository` live in [backend/src/types.ts](backend/src/types.ts);
request types are inferred from the zod schemas in [backend/src/schemas.ts](backend/src/schemas.ts).
The frontend mirrors `Todo` in [frontend/src/types.ts](frontend/src/types.ts).

## Production notes

- Input validated with zod; all SQL parameterized; body size capped at 10 kB.
- `helmet` security headers; CORS limited to `CORS_ORIGIN`.
- Graceful shutdown on `SIGTERM` (drains HTTP, closes the DB pool).
- Containers run as non-root; health check built into the backend image.
- Migrations are tracked in `schema_migrations` and guarded by an advisory lock.
