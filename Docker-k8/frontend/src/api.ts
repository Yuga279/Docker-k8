import type { Todo, TodoPatch } from './types.ts';

const BASE_URL = `${import.meta.env.VITE_API_URL ?? ''}/api/todos`;

interface ApiError {
  error?: string;
  details?: { message: string }[];
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });

  if (!res.ok) {
    const body = (await res.json().catch(() => ({}))) as ApiError;
    throw new Error(body.details?.[0]?.message ?? body.error ?? `Request failed (${res.status})`);
  }
  return (res.status === 204 ? undefined : await res.json()) as T;
}

export const api = {
  list: () => request<Todo[]>(''),
  create: (title: string) =>
    request<Todo>('', { method: 'POST', body: JSON.stringify({ title }) }),
  update: (id: string, patch: TodoPatch) =>
    request<Todo>(`/${id}`, { method: 'PATCH', body: JSON.stringify(patch) }),
  remove: (id: string) => request<void>(`/${id}`, { method: 'DELETE' }),
};
