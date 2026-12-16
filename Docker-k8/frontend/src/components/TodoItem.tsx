import type { Todo } from '../types.ts';

interface TodoItemProps {
  todo: Todo;
  onToggle: (todo: Todo) => void;
  onDelete: (id: string) => void;
}

export default function TodoItem({ todo, onToggle, onDelete }: TodoItemProps) {
  return (
    <li className={`item ${todo.completed ? 'done' : ''}`}>
      <label>
        <input type="checkbox" checked={todo.completed} onChange={() => onToggle(todo)} />
        <span>{todo.title}</span>
      </label>
      <button
        className="delete"
        aria-label={`Delete "${todo.title}"`}
        onClick={() => onDelete(todo.id)}
      >
        ×
      </button>
    </li>
  );
}
