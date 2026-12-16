import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';
import request from 'supertest';
import type { Express } from 'express';
import { createApp } from '../src/app.js';
import type { Todo, TodoRepository } from '../src/types.js';

function createMemoryRepository(): TodoRepository {
  const store = new Map<string, Todo>();
  return {
    async list() {
      return [...store.values()].reverse();
    },
    async create(title) {
      const now = new Date().toISOString();
      const todo: Todo = { id: randomUUID(), title, completed: false, createdAt: now, updatedAt: now };
      store.set(todo.id, todo);
      return todo;
    },
    async update(id, patch) {
      const todo = store.get(id);
      if (!todo) return null;
      Object.assign(todo, patch, { updatedAt: new Date().toISOString() });
      return todo;
    },
    async remove(id) {
      return store.delete(id);
    },
    async ping() {},
  };
}

let app: Express;
beforeEach(() => {
  app = createApp({ todos: createMemoryRepository() });
});

test('health endpoints respond', async () => {
  await request(app).get('/healthz').expect(200, { status: 'ok' });
  await request(app).get('/readyz').expect(200, { status: 'ok' });
});

test('readyz returns 503 when the database is down', async () => {
  const todos: TodoRepository = {
    ...createMemoryRepository(),
    ping: async () => {
      throw new Error('down');
    },
  };
  await request(createApp({ todos })).get('/readyz').expect(503);
});

test('creates, lists, updates and deletes a todo', async () => {
  const created = await request(app).post('/api/todos').send({ title: '  Buy milk  ' }).expect(201);
  assert.equal(created.body.title, 'Buy milk');
  assert.equal(created.body.completed, false);

  const list = await request(app).get('/api/todos').expect(200);
  assert.equal(list.body.length, 1);

  const updated = await request(app)
    .patch(`/api/todos/${created.body.id}`)
    .send({ completed: true })
    .expect(200);
  assert.equal(updated.body.completed, true);

  await request(app).delete(`/api/todos/${created.body.id}`).expect(204);
  await request(app).delete(`/api/todos/${created.body.id}`).expect(404);
});

test('rejects invalid input', async () => {
  await request(app).post('/api/todos').send({ title: '   ' }).expect(400);
  await request(app).post('/api/todos').send({ title: 'x'.repeat(201) }).expect(400);
  await request(app).post('/api/todos').send({ title: 'ok', extra: 1 }).expect(400);
  await request(app).patch(`/api/todos/${randomUUID()}`).send({}).expect(400);
  await request(app).patch('/api/todos/not-a-uuid').send({ completed: true }).expect(400);
  await request(app)
    .post('/api/todos')
    .set('Content-Type', 'application/json')
    .send('{bad json')
    .expect(400, { error: 'Invalid JSON body' });
});

test('returns 404 for unknown todo and route', async () => {
  await request(app).patch(`/api/todos/${randomUUID()}`).send({ completed: true }).expect(404);
  await request(app).get('/api/nope').expect(404);
});
