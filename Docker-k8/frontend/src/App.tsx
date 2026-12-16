import { useEffect, useState } from 'react';
import { api } from './api.ts';
import type { Todo } from './types.ts';
import TodoForm from './components/TodoForm.tsx';
import TodoItem from './components/TodoItem.tsx';

const messageOf = (err: unknown) => (err instanceof Error ? err.message : String(err));

export default function App() {
  const [todos, setTodos] = useState<Todo[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .list()
      .then(setTodos)
      .catch((err: unknown) => setError(messageOf(err)))
      .finally(() => setLoading(false));
  }, []);

  // Wraps an action so failures surface in the error banner, then rethrows.
  const run = async (action: () => Promise<void>) => {
    setError('');
    try {
      await action();
    } catch (err) {
      setError(messageOf(err));
      throw err;
    }
  };

  const addTodo = (title: string) =>
    run(async () => {
      const todo = await api.create(title);
      setTodos((prev) => [todo, ...prev]);
    });

  const toggleTodo = (todo: Todo) => {
    run(async () => {
      const updated = await api.update(todo.id, { completed: !todo.completed });
      setTodos((prev) => prev.map((t) => (t.id === updated.id ? updated : t)));
    }).catch(() => {});
  };

  const deleteTodo = (id: string) => {
    run(async () => {
      await api.remove(id);
      setTodos((prev) => prev.filter((t) => t.id !== id));
    }).catch(() => {});
  };

  const remaining = todos.filter((t) => !t.completed).length;

  return (
    <main className="container">
      <h1>Todos</h1>
      <TodoForm onAdd={addTodo} />

      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      {loading ? (
        <p className="muted">Loading…</p>
      ) : todos.length === 0 ? (
        <p className="muted">Nothing to do. Add your first todo above.</p>
      ) : (
        <>
          <ul className="list">
            {todos.map((todo) => (
              <TodoItem key={todo.id} todo={todo} onToggle={toggleTodo} onDelete={deleteTodo} />
            ))}
          </ul>
          <p className="muted">{remaining} remaining</p>
        </>
      )}
    </main>
  );
}
