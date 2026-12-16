function required(name: string): string {
  const value = process.env[name];
  if (!value) throw new Error(`Missing required environment variable: ${name}`);
  return value;
}

export const config = Object.freeze({
  port: Number(process.env.PORT ?? 4000),
  databaseUrl: required('DATABASE_URL'),
  corsOrigin: (process.env.CORS_ORIGIN ?? 'http://localhost:5173')
    .split(',')
    .map((origin) => origin.trim())
    .filter(Boolean),
  nodeEnv: process.env.NODE_ENV ?? 'development',
  // Optional: caching is disabled when REDIS_URL is not set.
  redisUrl: process.env.REDIS_URL || null,
  redisPassword: process.env.REDIS_PASSWORD || undefined,
  cacheTtlSeconds: Number(process.env.CACHE_TTL_SECONDS ?? 60),
});
