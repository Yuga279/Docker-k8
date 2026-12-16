import { config } from './config.js';
import { createPool } from './db.js';
import { createRedisClient } from './cache.js';
import { createTodoRepository } from './todoRepository.js';
import { createCachedTodoRepository } from './cachedTodoRepository.js';
import { createApp } from './app.js';
import type { TodoRepository } from './types.js';

const pool = createPool(config.databaseUrl);
const redis = config.redisUrl ? createRedisClient(config.redisUrl, config.redisPassword) : null;

let todos: TodoRepository = createTodoRepository(pool);
if (redis) {
  todos = createCachedTodoRepository(todos, redis, { ttlSeconds: config.cacheTtlSeconds });
} else {
  console.log('REDIS_URL not set: caching disabled');
}

const app = createApp({ todos, corsOrigin: config.corsOrigin });

const server = app.listen(config.port, () => {
  console.log(`API listening on port ${config.port} (${config.nodeEnv})`);
});

function shutdown(signal: NodeJS.Signals): void {
  console.log(`${signal} received, shutting down gracefully`);
  server.close(async () => {
    await Promise.allSettled([pool.end(), redis?.isOpen ? redis.close() : undefined]);
    process.exit(0);
  });
  // Force exit if connections don't drain in time.
  setTimeout(() => process.exit(1), 10_000).unref();
}

process.on('SIGTERM', () => shutdown('SIGTERM'));
process.on('SIGINT', () => shutdown('SIGINT'));
