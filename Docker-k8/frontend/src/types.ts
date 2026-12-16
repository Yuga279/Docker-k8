// Mirrors the backend's Todo type (backend/src/types.ts).
export interface Todo {
  id: string;
  title: string;
  completed: boolean;
  createdAt: string;
  updatedAt: string;
}

export interface TodoPatch {
  title?: string;
  completed?: boolean;
}
