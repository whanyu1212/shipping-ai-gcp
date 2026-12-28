import type { CollectionEntry } from 'astro:content';

export type DocEntry = CollectionEntry<'docs'>;

export interface NavItem {
  id: string;
  title: string;
  description: string;
  href: string;
  order: number;
}

export interface NavGroup {
  key: string;
  label: string;
  order: number;
  items: NavItem[];
}

const GROUP_CONFIG: Record<string, { label: string; order: number }> = {
  root: { label: 'Overview', order: 0 },
  architecture: { label: 'Architecture', order: 1 },
  adr: { label: 'Architecture Decisions', order: 2 },
  mlops: { label: 'Tabular MLOps', order: 3 },
  llmops: { label: 'LLM Engineering', order: 4 },
  'cert-notes': { label: 'GCP Cert Notes', order: 5 },
};

function formatGroupLabel(key: string): string {
  return key
    .split(/[-_]/)
    .filter(Boolean)
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ');
}

export function docUrl(id: string, base: string): string {
  const cleanBase = base.replace(/\/$/, '');
  if (id === 'index' || id === '') {
    return `${cleanBase}/`;
  }
  return `${cleanBase}/${id}/`;
}

function extractFolderKey(entry: DocEntry): string {
  if (entry.filePath) {
    const normalized = entry.filePath.replace(/\\/g, '/');
    const docsMarker = '/docs/';
    const markerIdx = normalized.lastIndexOf(docsMarker);
    const rel =
      markerIdx !== -1
        ? normalized.slice(markerIdx + docsMarker.length)
        : normalized.replace(/^\.\.\/docs\//, '');
    const slashIdx = rel.indexOf('/');
    return slashIdx === -1 ? 'root' : rel.slice(0, slashIdx).toLowerCase();
  }
  const slashIdx = entry.id.indexOf('/');
  return slashIdx === -1 ? 'root' : entry.id.slice(0, slashIdx);
}

export function buildSidebar(entries: DocEntry[], base: string): NavGroup[] {
  const grouped = new Map<string, NavItem[]>();

  for (const entry of entries) {
    const folderKey = extractFolderKey(entry);
    const groupKey = entry.data.section
      ? entry.data.section.toLowerCase().replace(/\s+/g, '-')
      : folderKey;

    const list = grouped.get(groupKey) ?? [];
    list.push({
      id: entry.id,
      title: entry.data.title,
      description: entry.data.description,
      href: docUrl(entry.id, base),
      order: entry.data.order,
    });
    grouped.set(groupKey, list);
  }

  const groups: NavGroup[] = [];
  for (const [key, items] of grouped.entries()) {
    items.sort((a, b) => a.order - b.order || a.title.localeCompare(b.title));
    const meta = GROUP_CONFIG[key];
    groups.push({
      key,
      label: meta?.label ?? formatGroupLabel(key),
      order: meta?.order ?? 100,
      items,
    });
  }

  groups.sort((a, b) => a.order - b.order || a.label.localeCompare(b.label));
  return groups;
}

export function flattenNav(groups: NavGroup[]): NavItem[] {
  return groups.flatMap((group) => group.items);
}

export function getPrevNext(
  groups: NavGroup[],
  currentId: string,
): { prev: NavItem | null; next: NavItem | null } {
  const flat = flattenNav(groups);
  const index = flat.findIndex((item) => item.id === currentId);
  if (index === -1) return { prev: null, next: null };
  return {
    prev: index > 0 ? flat[index - 1] : null,
    next: index < flat.length - 1 ? flat[index + 1] : null,
  };
}
