function extractText(node) {
  if (!node) return '';
  if (node.type === 'text') return node.value ?? '';
  if (Array.isArray(node.children)) {
    return node.children.map(extractText).join('');
  }
  return '';
}

function enhanceChildren(node, state) {
  if (!node || !Array.isArray(node.children)) return;

  for (let i = 0; i < node.children.length; i += 1) {
    const child = node.children[i];
    if (child?.type !== 'element') continue;

    if (['h1', 'h2', 'h3', 'h4'].includes(child.tagName)) {
      const headingText = extractText(child).trim();
      if (headingText) {
        state.lastHeading = headingText;
      }
      // Make anchored headings focusable when jumped to from the TOC
      if (
        ['h2', 'h3', 'h4'].includes(child.tagName) &&
        child.properties?.id &&
        child.properties.tabIndex === undefined
      ) {
        child.properties.tabIndex = -1;
      }
    }

    // Wrap tables in a uniquely named scrollable container region
    if (child.tagName === 'table') {
      state.tableCount += 1;
      const label = state.lastHeading
        ? `${state.lastHeading} table`
        : `Data table ${state.tableCount}`;
      node.children[i] = {
        type: 'element',
        tagName: 'div',
        properties: {
          className: ['table-wrapper'],
          tabIndex: 0,
          role: 'region',
          ariaLabel: label,
        },
        children: [child],
      };
      continue;
    }

    enhanceChildren(child, state);
  }
}

export function rehypeEnhanceDocs() {
  return (tree) => {
    enhanceChildren(tree, { lastHeading: '', tableCount: 0 });
  };
}
