import type { CacheClient } from './cache.js';
import type { ListMeta, Todo, TodoRepository } from './types.js';

const LIST_KEY = 'todos:list:v1';

/**
 * Cache-aside wrapper around a todo repository.
 *
 * - list(): served from Redis when present, otherwise read from Postgres and cached for `ttlSeconds`.
 * - create/update/remove: write to Postgres, then invalidate the cached list.
 * - Fail-open: any Redis error is logged and the call falls through to Postgres.
 *   The TTL bounds how long a stale entry can survive a rare write/read race.
 */
export function createCachedTodoRepository(
  repo: TodoRepository,
  redis: CacheClient,
  { ttlSeconds = 60 }: { ttlSeconds?: number } = {},
): TodoRepository {
  async function safe<T>(operation: () => Promise<T>, fallback: T): Promise<T> {
    if (!redis.isReady) return fallback;
    try {
      return await operation();
    } catch (err) {
      console.warn('Redis command failed, bypassing cache:', (err as Error).message);
      return fallback;
    }
  }

  const invalidate = () => safe(() => redis.del(LIST_KEY), undefined);

  return {
    async list(meta: ListMeta = {}) {
      const cached = await safe(() => redis.get(LIST_KEY), null);
      if (typeof cached === 'string') {
        meta.cache = 'HIT';
        return JSON.parse(cached) as Todo[];
      }

      const rows = await repo.list();
      meta.cache = redis.isReady ? 'MISS' : 'BYPASS';
      await safe(() => redis.set(LIST_KEY, JSON.stringify(rows), { EX: ttlSeconds }), undefined);
      return rows;
    },

    async create(title) {
      const todo = await repo.create(title);
      await invalidate();
      return todo;
    },

    async update(id, patch) {
      const todo = await repo.update(id, patch);
      if (todo) await invalidate();
      return todo;
    },

    async remove(id) {
      const removed = await repo.remove(id);
      if (removed) await invalidate();
      return removed;
    },

    ping: () => repo.ping(),
  };
}
