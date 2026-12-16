import type pg from 'pg';
import type { Todo, TodoPatch, TodoRepository } from './types.js';

interface TodoRow {
  id: string;
  title: string;
  completed: boolean;
  created_at: Date;
  updated_at: Date;
}

const COLUMNS = 'id, title, completed, created_at, updated_at';

function toTodo(row: TodoRow): Todo {
  return {
    id: row.id,
    title: row.title,
    completed: row.completed,
    createdAt: row.created_at.toISOString(),
    updatedAt: row.updated_at.toISOString(),
  };
}

export function createTodoRepository(pool: pg.Pool): TodoRepository {
  return {
    async list() {
      const { rows } = await pool.query<TodoRow>(
        `SELECT ${COLUMNS} FROM todos ORDER BY created_at DESC LIMIT 500`,
      );
      return rows.map(toTodo);
    },

    async create(title) {
      const { rows } = await pool.query<TodoRow>(
        `INSERT INTO todos (title) VALUES ($1) RETURNING ${COLUMNS}`,
        [title],
      );
      return toTodo(rows[0]!);
    },

    async update(id, { title, completed }: TodoPatch) {
      const { rows } = await pool.query<TodoRow>(
        `UPDATE todos
            SET title      = COALESCE($2, title),
                completed  = COALESCE($3, completed),
                updated_at = now()
          WHERE id = $1
      RETURNING ${COLUMNS}`,
        [id, title ?? null, completed ?? null],
      );
      return rows[0] ? toTodo(rows[0]) : null;
    },

    async remove(id) {
      const { rowCount } = await pool.query('DELETE FROM todos WHERE id = $1', [id]);
      return (rowCount ?? 0) > 0;
    },

    async ping() {
      await pool.query('SELECT 1');
    },
  };
}
