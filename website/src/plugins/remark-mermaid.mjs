function escapeHtml(value) {
  return value
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');
}

function walk(node) {
  if (!node || !Array.isArray(node.children)) return;
  for (let i = 0; i < node.children.length; i += 1) {
    const child = node.children[i];
    if (child.type === 'code' && child.lang === 'mermaid') {
      const encoded = escapeHtml(child.value);
      node.children[i] = {
        type: 'html',
        value: `<figure class="mermaid-block" data-pagefind-ignore><div class="mermaid" data-mermaid-source="${encoded}">${encoded}</div></figure>`,
      };
      continue;
    }
    walk(child);
  }
}

export function remarkMermaid() {
  return (tree) => {
    walk(tree);
  };
}
