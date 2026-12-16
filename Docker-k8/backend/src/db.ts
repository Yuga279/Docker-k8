import pg from 'pg';

export function createPool(connectionString: string): pg.Pool {
  const pool = new pg.Pool({
    connectionString,
    max: 10,
    idleTimeoutMillis: 30_000,
    connectionTimeoutMillis: 10_000,
  });

  // Neon closes idle connections; log instead of crashing the process.
  pool.on('error', (err) => console.error('Idle database client error:', err.message));

  return pool;
}
