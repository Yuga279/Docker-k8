import express, { type ErrorRequestHandler, type Express } from 'express';
import helmet from 'helmet';
import cors from 'cors';
import { z } from 'zod';
import { createTodoSchema, idSchema, updateTodoSchema } from './schemas.js';
import type { ListMeta, TodoRepository } from './types.js';

export interface AppOptions {
  todos: TodoRepository;
  corsOrigin?: string[];
}

/** Errors raised by express.json() carry a `type` such as 'entity.parse.failed'. */
function bodyParserErrorType(err: unknown): string | undefined {
  return typeof err === 'object' && err !== null && 'type' in err && typeof err.type === 'string'
    ? err.type
    : undefined;
}

/**
 * Builds the Express app. The repository is injected so the app can be
 * tested without a database.
 */
export function createApp({ todos, corsOrigin = [] }: AppOptions): Express {
  const app = express();

  app.use(helmet());
  app.use(cors({ origin: corsOrigin }));
  app.use(express.json({ limit: '10kb' }));

  // Liveness: process is up. Readiness: database is reachable.
  app.get('/healthz', (_req, res) => {
    res.json({ status: 'ok' });
  });
  app.get('/readyz', async (_req, res) => {
    try {
      await todos.ping();
      res.json({ status: 'ok' });
    } catch {
      res.status(503).json({ status: 'unavailable' });
    }
  });

  const router = express.Router();

  router.get('/', async (_req, res) => {
    const meta: ListMeta = {};
    const list = await todos.list(meta);
    if (meta.cache) res.set('X-Cache', meta.cache);
    res.json(list);
  });

  router.post('/', async (req, res) => {
    const { title } = createTodoSchema.parse(req.body);
    res.status(201).json(await todos.create(title));
  });

  router.patch('/:id', async (req, res) => {
    const id = idSchema.parse(req.params.id);
    const todo = await todos.update(id, updateTodoSchema.parse(req.body));
    if (!todo) {
      res.status(404).json({ error: 'Todo not found' });
      return;
    }
    res.json(todo);
  });

  router.delete('/:id', async (req, res) => {
    const id = idSchema.parse(req.params.id);
    if (!(await todos.remove(id))) {
      res.status(404).json({ error: 'Todo not found' });
      return;
    }
    res.status(204).end();
  });

  app.use('/api/todos', router);

  app.use((_req, res) => {
    res.status(404).json({ error: 'Not found' });
  });

  // Express 5 forwards rejected promises from async handlers here.
  const errorHandler: ErrorRequestHandler = (err, _req, res, _next) => {
    if (err instanceof z.ZodError) {
      res.status(400).json({
        error: 'Validation failed',
        details: err.issues.map((i) => ({ path: i.path.map(String).join('.'), message: i.message })),
      });
      return;
    }
    const type = bodyParserErrorType(err);
    if (type === 'entity.parse.failed') {
      res.status(400).json({ error: 'Invalid JSON body' });
      return;
    }
    if (type === 'entity.too.large') {
      res.status(413).json({ error: 'Request body too large' });
      return;
    }

    console.error(err);
    res.status(500).json({ error: 'Internal server error' });
  };
  app.use(errorHandler);

  return app;
}
