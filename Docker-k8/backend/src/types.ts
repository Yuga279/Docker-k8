import type { TodoPatch } from './schemas.js';

export type { TodoPatch };

/** A todo as returned by the API. Timestamps are ISO-8601 strings. */
export interface Todo {
  id: string;
  title: string;
  completed: boolean;
  createdAt: string;
  updatedAt: string;
}

export type CacheStatus = 'HIT' | 'MISS' | 'BYPASS';

/** Optional out-parameter a repository fills in to report cache behaviour. */
export interface ListMeta {
  cache?: CacheStatus;
}

/** The contract every todo store implements: Postgres, cached and in-memory test fakes. */
export interface TodoRepository {
  list(meta?: ListMeta): Promise<Todo[]>;
  create(title: string): Promise<Todo>;
  update(id: string, patch: TodoPatch): Promise<Todo | null>;
  remove(id: string): Promise<boolean>;
  ping(): Promise<void>;
}
