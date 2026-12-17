// k6 load test for the todo API (k6 v0.57+ runs .ts files directly).
//
//   kubectl -n todo port-forward svc/frontend 8090:80
//   k6 run k8s/Test/loadtest.ts
//   k6 run -e BASE_URL=http://todo.local k8s/Test/loadtest.ts   # via the Ingress
//   k6 run -e PROFILE=scaledown k8s/Test/loadtest.ts              # watch pods scale out, then back in
//
// Requests go through the frontend's nginx, which forwards /api/ to the backend.
// Do not target /healthz here: nginx does not forward it, so it would return the
// SPA's index.html with a 200 and never touch the backend.
import http from 'k6/http';
import { check, group, sleep } from 'k6';
import type { Options } from 'k6/options';

const BASE_URL = (__ENV.BASE_URL || 'http://localhost:8090').replace(/\/+$/, '');
const API = `${BASE_URL}/api/todos`;
const JSON_HEADERS = { headers: { 'Content-Type': 'application/json' } };

// PROFILE=peak (default): ramp to 200 users and stop, about 4 minutes.
// PROFILE=scaledown: same ramp, then step down to light load and hold it, so the
// HPA scales the backend back in while traffic continues. The HPA waits 5 minutes
// of low CPU before removing pods, so the light-load stage runs longer than that.
const PROFILES: Record<string, Options['stages']> = {
  peak: [
    { duration: '30s', target: 20 },
    { duration: '60s', target: 50 },
    { duration: '60s', target: 100 },
    { duration: '60s', target: 200 },
    { duration: '30s', target: 0 },
  ],
  scaledown: [
    { duration: '30s', target: 50 },
    { duration: '60s', target: 200 },
    { duration: '120s', target: 200 }, // hold the peak: scale out
    { duration: '30s', target: 50 },
    { duration: '120s', target: 50 }, // medium load
    { duration: '30s', target: 10 },
    { duration: '420s', target: 10 }, // light load: scale back in
    { duration: '15s', target: 0 },
  ],
};

const PROFILE = __ENV.PROFILE || 'peak';
if (!PROFILES[PROFILE]) {
  throw new Error(`Unknown PROFILE "${PROFILE}"; use one of: ${Object.keys(PROFILES).join(', ')}`);
}

export const options: Options = {
  stages: PROFILES[PROFILE],
  thresholds: {
    http_req_failed: ['rate<0.01'], // under 1% errors
    http_req_duration: ['p(95)<500'], // 95% of requests under 500 ms
    checks: ['rate>0.99'],
  },
};

// Fail fast if the app is not reachable, instead of running 4 minutes of errors.
export function setup(): void {
  const res = http.get(API);
  if (res.status !== 200) {
    throw new Error(`GET ${API} returned ${res.status}; is the port-forward running?`);
  }
}

export default function (): void {
  // Mostly reads (served from the Redis cache), like real traffic.
  group('list todos', () => {
    const res = http.get(API, { tags: { name: 'GET /api/todos' } });
    check(res, {
      'list: status 200': (r) => r.status === 200,
      'list: body is an array': (r) => Array.isArray(r.json()),
    });
  });

  // 1 in 5 iterations also writes: create, complete, delete. Writes hit Postgres
  // and invalidate the cache; deleting keeps the table from growing.
  if (Math.random() < 0.2) {
    group('create, update, delete todo', () => {
      const created = http.post(
        API,
        JSON.stringify({ title: `load test ${__VU}-${__ITER}` }),
        { ...JSON_HEADERS, tags: { name: 'POST /api/todos' } },
      );
      const ok = check(created, { 'create: status 201': (r) => r.status === 201 });
      if (!ok) return;

      const id = created.json('id') as string;
      const updated = http.patch(
        `${API}/${id}`,
        JSON.stringify({ completed: true }),
        { ...JSON_HEADERS, tags: { name: 'PATCH /api/todos/:id' } },
      );
      check(updated, { 'update: status 200': (r) => r.status === 200 });

      const deleted = http.del(`${API}/${id}`, null, { tags: { name: 'DELETE /api/todos/:id' } });
      check(deleted, { 'delete: status 204': (r) => r.status === 204 });
    });
  }

  sleep(1);
}
