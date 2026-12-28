import { defineConfig } from 'astro/config';
import { remarkMermaid } from './src/plugins/remark-mermaid.mjs';
import { remarkRewriteMdLinks } from './src/plugins/remark-rewrite-md-links.mjs';
import { rehypeEnhanceDocs } from './src/plugins/rehype-enhance-docs.mjs';

const BASE = '/shipping-ai-gcp';

export default defineConfig({
  site: 'https://whanyu1212.github.io',
  base: BASE,
  trailingSlash: 'always',
  markdown: {
    shikiConfig: {
      themes: {
        light: 'github-light',
        dark: 'github-dark-dimmed',
      },
      wrap: false,
    },
    remarkPlugins: [
      remarkMermaid,
      [remarkRewriteMdLinks, { base: BASE }],
    ],
    rehypePlugins: [rehypeEnhanceDocs],
  },
  vite: {
    server: {
      fs: {
        allow: ['..'],
      },
    },
  },
});
