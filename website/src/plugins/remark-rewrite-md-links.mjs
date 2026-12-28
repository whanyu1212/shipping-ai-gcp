import path from 'node:path';
import { fileURLToPath } from 'node:url';

const PLUGIN_DIR = path.dirname(fileURLToPath(import.meta.url));
const DOCS_ROOT = path.resolve(PLUGIN_DIR, '../../../docs');

function walkLinks(node, fn) {
  if (!node) return;
  if (node.type === 'link') {
    fn(node);
  }
  if (Array.isArray(node.children)) {
    for (const child of node.children) {
      walkLinks(child, fn);
    }
  }
}

export function remarkRewriteMdLinks(options = {}) {
  const base = (options.base ?? '').replace(/\/$/, '');

  return (tree, file) => {
    const currentFile = file?.history?.[0];
    if (!currentFile) return;
    const currentDir = path.dirname(currentFile);

    walkLinks(tree, (node) => {
      if (typeof node.url !== 'string') return;
      if (/^(https?:|mailto:|#)/i.test(node.url)) return;

      const [rawPath, hash] = node.url.split('#');
      if (!rawPath || !rawPath.toLowerCase().endsWith('.md')) return;

      const resolved = path.resolve(currentDir, rawPath);
      const rel = path.relative(DOCS_ROOT, resolved);
      if (rel.startsWith('..') || path.isAbsolute(rel)) return;

      const slug = rel
        .replace(/\\/g, '/')
        .replace(/\.md$/i, '')
        .replace(/(^|\/)index$/i, '')
        .toLowerCase();

      const targetPath = slug ? `${base}/${slug}/` : `${base}/`;
      node.url = hash ? `${targetPath}#${hash}` : targetPath;
    });
  };
}
