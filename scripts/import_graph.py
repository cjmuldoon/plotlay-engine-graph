"""The import graph of Plotlay's own code, read from the repository: every module in src/core (the engine),
src/io (file readers and writers), src/app (the browser app) and every connector tool file in
supabase/functions/mcp, and which module imports which.

Writes, from the repository given (default: the current directory):
  data/import_links.csv   from,to,group,kind,bytes,lines,dom: one row per import (kind static or dynamic), and one
                          row per module with no 'to' carrying its group, size and whether it touches the page
  data/numbers.json       the headline numbers worked out below

Only module names, sizes and import edges are written; no source code.

    python3 scripts/import_graph.py /path/to/plotlay
"""
import csv, json, os, re, sys
from collections import defaultdict, deque

REPO = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
os.makedirs(OUT, exist_ok=True)

FOLDERS = [('src/core', 'engine'), ('src/io', 'files'), ('src/app', 'app'), ('supabase/functions/mcp', 'connector')]
STATIC = re.compile(r"""^\s*(?:import|export)\s[^'"]*?\sfrom\s+['"]([^'"]+)['"]|^\s*import\s+['"]([^'"]+)['"]""", re.M)
DYNAMIC = re.compile(r"""import\(\s*['"]([^'"]+)['"]\s*\)""")
DOM = re.compile(r"\bdocument\.(createElement|querySelector|getElementById|body|addEventListener)|\bwindow\.(addEventListener|location|innerWidth|devicePixelRatio|open)\b|\blocalStorage\.|\bnavigator\.|\brequestAnimationFrame\(|\bnew (Image|FileReader)\(")
COMMENT = re.compile(r"//[^\n]*|/\*.*?\*/", re.S)


def name_of(path):
    """A module's name: its path under src/ (core/chart.js), or mcp/<file> for the connector."""
    rel = os.path.relpath(path, REPO)
    if rel.startswith('supabase/functions/mcp/'):
        return 'mcp/' + rel[len('supabase/functions/mcp/'):]
    if rel.startswith('supabase/functions/_shared/plotlay/'):
        return rel[len('supabase/functions/_shared/plotlay/'):]
    return rel[len('src/'):] if rel.startswith('src/') else rel


def group_of(name):
    top = name.split('/')[0]
    return {'core': 'engine', 'io': 'files', 'app': 'app', 'mcp': 'connector'}.get(top)


modules = {}
for folder, group in FOLDERS:
    root = os.path.join(REPO, folder)
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d not in ('node_modules',))
        if folder == 'supabase/functions/mcp' and dirpath != root:
            continue
        for f in sorted(files):
            if f.endswith('.js') or (folder.startswith('supabase') and f.endswith('.ts')):
                p = os.path.join(dirpath, f)
                modules[name_of(p)] = p

links, info = [], {}
for name, p in sorted(modules.items()):
    src = open(p, encoding='utf-8').read()
    code = COMMENT.sub('', src)
    info[name] = {'group': group_of(name), 'bytes': len(src.encode('utf-8')), 'lines': src.count('\n') + 1, 'dom': bool(DOM.search(code))}
    seen = set()
    for kind, rx in (('static', STATIC), ('dynamic', DYNAMIC)):
        for m in rx.finditer(code):
            spec = next(g for g in m.groups() if g) if rx is STATIC else m.group(1)
            if not spec.startswith('.'):
                continue
            target = name_of(os.path.normpath(os.path.join(os.path.dirname(p), spec)))
            # the connector reads the engine from a generated copy (_shared/plotlay): the same module names
            if target in modules and target != name and (target, kind) not in seen and target not in {t for t, _ in seen}:
                seen.add((target, kind))
                links.append((name, target, kind))

with open(os.path.join(OUT, 'import_links.csv'), 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['from', 'to', 'group', 'kind', 'bytes', 'lines', 'dom'])
    for a, b, k in links:
        w.writerow([a, b, info[a]['group'], k, '', '', ''])
    for n in sorted(info):
        w.writerow([n, '', info[n]['group'], '', info[n]['bytes'], info[n]['lines'], 'yes' if info[n]['dom'] else 'no'])

# ── the numbers ──
out_edges = defaultdict(list)
for a, b, k in links:
    out_edges[a].append(b)
indeg = defaultdict(int)
for a, b, k in links:
    indeg[b] += 1


def reach(starts, follow=lambda n: True):
    seen, q = set(starts), deque(starts)
    while q:
        v = q.popleft()
        for w in out_edges[v]:
            if w not in seen and follow(w):
                seen.add(w)
                q.append(w)
    return seen


by_group = defaultdict(list)
for n in info:
    by_group[info[n]['group']].append(n)
engine = by_group['engine']
connector = by_group['connector']
pulled = reach(connector) - set(connector)
pulled_engine = [n for n in pulled if info[n]['group'] == 'engine']
pulled_files = [n for n in pulled if info[n]['group'] == 'files']
app_uses = reach(by_group['app']) - set(by_group['app'])

# the longest import chain (a depth-first search over the graph with loops broken, as the chart does)
order, state, back = [], {}, set()
for r in sorted(info):
    if r in state:
        continue
    stack = [(r, iter(out_edges[r]))]
    state[r] = 1
    while stack:
        v, it = stack[-1]
        w = next(it, None)
        if w is None:
            state[v] = 2
            order.append(v)
            stack.pop()
            continue
        if state.get(w) == 1:
            back.add((v, w))
        elif w not in state:
            state[w] = 1
            stack.append((w, iter(out_edges[w])))
best, nxt = {}, {}
for v in order:  # post-order: children first
    best[v], nxt[v] = 0, None
    for w in out_edges[v]:
        if (v, w) in back:
            continue
        if best[w] + 1 > best[v]:
            best[v], nxt[v] = best[w] + 1, w
start = max(sorted(info), key=lambda n: best[n])
chain = [start]
while nxt[chain[-1]]:
    chain.append(nxt[chain[-1]])

most = sorted(info, key=lambda n: (-indeg[n], n))[:10]
core_dom = [n for n in engine if info[n]['dom']]
numbers = {
    'modules': len(info), 'by_group': {g: len(v) for g, v in sorted(by_group.items())}, 'links': len(links),
    'dynamic_links': sum(1 for l in links if l[2] == 'dynamic'),
    'engine_bytes': sum(info[n]['bytes'] for n in engine), 'engine_lines': sum(info[n]['lines'] for n in engine),
    'connector_pulls_engine': len(pulled_engine), 'connector_pulls_files': len(pulled_files),
    'connector_pulls_engine_share': round(len(pulled_engine) / max(1, len(engine)), 3),
    'connector_pulls_engine_bytes_share': round(sum(info[n]['bytes'] for n in pulled_engine) / max(1, sum(info[n]['bytes'] for n in engine)), 3),
    'connector_pulls_app': len([n for n in pulled if info[n]['group'] == 'app']), 'connector_pulls_app_touching_page': len([n for n in pulled if info[n]['group'] == 'app' and info[n]['dom']]),
    'engine_imports_app': len({b for a, b, k in links if info[a]['group'] == 'engine' and info[b]['group'] == 'app'}),
    'app_uses_engine': len([n for n in app_uses if info[n]['group'] == 'engine']),
    'engine_used_by_both': len(set(pulled_engine) & set(n for n in app_uses if info[n]['group'] == 'engine')),
    'files_touching_page': sum(1 for n in by_group['files'] if info[n]['dom']), 'app_touching_page': sum(1 for n in by_group['app'] if info[n]['dom']),
    'engine_modules_touching_page': core_dom, 'engine_no_dom_share': round(1 - len(core_dom) / max(1, len(engine)), 3),
    'longest_chain_links': len(chain) - 1, 'longest_chain': chain,
    'most_imported': [[n, indeg[n]] for n in most], 'loops_closing_links': len(back),
}
json.dump(numbers, open(os.path.join(OUT, 'numbers.json'), 'w'), indent=1)
print(json.dumps({k: v for k, v in numbers.items() if k not in ('longest_chain',)}, indent=1))
print('chain:', ' > '.join(chain))
