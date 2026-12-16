import { z } from 'zod';

export const idSchema = z.uuid();

const titleSchema = z.string().trim().min(1, 'Title is required').max(200);

export const createTodoSchema = z.strictObject({ title: titleSchema });

export const updateTodoSchema = z
  .strictObject({ title: titleSchema.optional(), completed: z.boolean().optional() })
  .refine((body) => Object.keys(body).length > 0, 'Provide title and/or completed');

export type TodoPatch = z.infer<typeof updateTodoSchema>;
