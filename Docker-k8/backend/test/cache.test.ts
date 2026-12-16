import { test } from 'node:test';
import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';
import request from 'supertest';
import { createApp } from '../src/app.js';
import { createCachedTodoRepository } from '../src/cachedTodoRepository.js';
import type { CacheClient } from '../src/cache.js';
import type { Todo, TodoRepository } from '../src/types.js';

interface FakeRedis extends CacheClient {
  isReady: boolean;
}

function createFakeRedis(): FakeRedis {
  const store = new Map<string, string>();
  return {
    isReady: true,
    async get(key) {
      return store.get(key) ?? null;
    },
    async set(key, value) {
      store.set(key, value);
    },
    async del(key) {
      store.delete(key);
    },
  };
}

type CountingRepo = TodoRepository & { listCalls: number };

function createCountingRepo(): CountingRepo {
  const todos: Todo[] = [];
  const repo: CountingRepo = {
    listCalls: 0,
    async list() {
      repo.listCalls += 1;
      return [...todos];
    },
    async create(title) {
      const now = new Date().toISOString();
      const todo: Todo = { id: randomUUID(), title, completed: false, createdAt: now, updatedAt: now };
      todos.unshift(todo);
      return todo;
    },
    async update(id, patch) {
      const todo = todos.find((t) => t.id === id);
      return todo ? Object.assign(todo, patch) : null;
    },
    async remove(id) {
      const i = todos.findIndex((t) => t.id === id);
      if (i === -1) return false;
      todos.splice(i, 1);
      return true;
    },
    async ping() {},
  };
  return repo;
}

function setup(redis: CacheClient = createFakeRedis()) {
  const repo = createCountingRepo();
  const app = createApp({ todos: createCachedTodoRepository(repo, redis) });
  return { app, repo };
}

test('second list is served from cache', async () => {
  const { app, repo } = setup();
  await request(app).get('/api/todos').expect('X-Cache', 'MISS');
  await request(app).get('/api/todos').expect('X-Cache', 'HIT');
  assert.equal(repo.listCalls, 1);
});

test('create, update and delete invalidate the cached list', async () => {
  const { app, repo } = setup();
  await request(app).get('/api/todos'); // warm cache

  const { body: todo } = await request(app).post('/api/todos').send({ title: 'a' }).expect(201);
  let res = await request(app).get('/api/todos').expect('X-Cache', 'MISS');
  assert.equal(res.body.length, 1);

  await request(app).patch(`/api/todos/${todo.id}`).send({ completed: true }).expect(200);
  res = await request(app).get('/api/todos').expect('X-Cache', 'MISS');
  assert.equal(res.body[0].completed, true);

  await request(app).delete(`/api/todos/${todo.id}`).expect(204);
  res = await request(app).get('/api/todos').expect('X-Cache', 'MISS');
  assert.equal(res.body.length, 0);

  assert.equal(repo.listCalls, 4);
});

test('falls back to the database when Redis is disconnected', async () => {
  const redis = createFakeRedis();
  redis.isReady = false;
  const { app, repo } = setup(redis);
  await request(app).get('/api/todos').expect(200).expect('X-Cache', 'BYPASS');
  await request(app).post('/api/todos').send({ title: 'still works' }).expect(201);
  assert.equal(repo.listCalls, 1);
});

test('falls back to the database when Redis commands throw', async () => {
  const boom = async (): Promise<never> => {
    throw new Error('connection reset');
  };
  const redis: CacheClient = { isReady: true, get: boom, set: boom, del: boom };
  const { app } = setup(redis);
  await request(app).get('/api/todos').expect(200);
  await request(app).post('/api/todos').send({ title: 'still works' }).expect(201);
});
