import { defineCollection, z } from 'astro:content';
import { glob } from 'astro/loaders';

const docs = defineCollection({
  loader: glob({
    pattern: '**/*.md',
    base: '../docs',
    generateId: ({ entry }) =>
      entry
        .replace(/\\/g, '/')
        .replace(/\.md$/i, '')
        .replace(/\/index$/i, '')
        .toLowerCase(),
  }),
  schema: z.object({
    title: z.string(),
    description: z.string().default(''),
    order: z.number().default(999),
    tags: z.array(z.string()).default([]),
    section: z.string().optional(),
  }),
});

export const collections = { docs };
