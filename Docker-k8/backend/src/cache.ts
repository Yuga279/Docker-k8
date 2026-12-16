import { createClient } from 'redis';

/** The subset of a Redis client the cache layer needs (lets tests pass a fake). */
export interface CacheClient {
  readonly isReady: boolean;
  get(key: string): Promise<string | null | {}>;
  set(key: string, value: string, options: { EX: number }): Promise<unknown>;
  del(key: string): Promise<unknown>;
}

/**
 * Creates a Redis client that never blocks the app: commands fail fast while
 * disconnected (no offline queue) and the client keeps reconnecting in the
 * background. Connection is started but not awaited, so the API can boot
 * even when Redis is down.
 */
// Return type is inferred: node-redis's generic client types don't widen cleanly.
export function createRedisClient(url: string) {
  const client = createClient({
    url,
    disableOfflineQueue: true,
    socket: {
      connectTimeout: 2_000,
      reconnectStrategy: (retries) => Math.min(retries * 200, 5_000),
    },
  });

  let lastError = '';
  client.on('error', (err: Error) => {
    // Log each distinct error once instead of on every reconnect attempt.
    if (err.message !== lastError) console.warn('Redis error:', err.message);
    lastError = err.message;
  });
  client.on('ready', () => {
    lastError = '';
    console.log('Redis connected');
  });

  client.connect().catch(() => {}); // failures surface via the 'error' event
  return client;
}
