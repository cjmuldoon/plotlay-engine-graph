# Plotlay, module by module

The import graph of [Plotlay](https://www.getplotlay.com)'s own code: 1,197 modules (the engine, file readers and writers, the browser app and the AI connector) and the 5,352 imports between them, read from the app's repository on 2 December 2026. **Live version:** [getplotlay.com/showcase/engine-graph](https://www.getplotlay.com/showcase/engine-graph/)

![The AI connector runs 575 of the engine's 636 modules](visuals/hero_16x9.png)

**Plotlay's AI connector (an MCP server that lets agents work in a person's projects) reaches 575 of the engine's 636 modules by following its imports: 97% of the engine's code. None of the 636 engine modules uses the browser's page, so the code that draws a room in a browser tab draws it on the server too. The longest import chain is 65 imports deep.**

[![Open in Plotlay](https://img.shields.io/badge/Open_in-Plotlay-1d4f91)](https://app.plotlay.io/?example=engine-graph&as=client)

## What the graph says

| Part | Modules | Touch the page |
|---|---|---|
| Engine (`src/core`) | 636 | 0 |
| File readers and writers (`src/io`) | 87 | 3 |
| Browser app (`src/app`) | 405 | 225 |
| AI connector (`supabase/functions/mcp`) | 69 | 0 |

- The connector reaches **575 of 636** engine modules (90%; 97% by size), 77 of the 87 file readers and writers, and 54 files kept under `src/app` (the Library's data and shapes), none of which use the page.
- The app reaches 624 engine modules; 571 are shared by both.
- 1,096 of the 5,352 imports load a module on first use (`import()`), so the app opens without loading every feature.
- 119 imports close a loop (two or more modules that import each other).

The most imported modules:

| Module | Imported by |
|---|---|
| `app/ui.js` | 276 |
| `core/agent.js` | 146 |
| `core/datalayers.js` | 104 |
| `app/store.js` | 102 |
| `core/fitout.js` | 70 |
| `io/planexport.js` | 55 |
| `core/datastyle.js` | 53 |
| `core/fitout-kit.js` | 49 |

![Two front doors, one engine](visuals/levels_16x9.png)

### The longest chain

65 imports deep, from the app shell to the geometry under every piece of furniture: `app/main.js` > `app/cmdk.js` > ... > `core/fitout-bath.js` > `core/fitout-kit.js`. The whole chain is printed by the notebook. It counts imports loaded on first use too, so it is not a chain the browser loads at start.

### Read it carefully

- **Imports, not calls.** A link means one module names another in an `import` (or `export ... from`, or `import()`). It says nothing about how often the code runs.
- **Reached is not run.** "The connector reaches" means the module is loaded, through some chain of imports, when the connector's files are. A tool may never call it.
- **Touching the page** is found by looking for browser-only names (`document.createElement`, `window.addEventListener`, `localStorage`, `navigator`, `requestAnimationFrame`, `new Image()` and a few more) in each module's code with comments left out. A check by eye, not a proof; the proof is that the connector runs the engine on a server with no page.
- **Loops are broken** the way Plotlay's chart does it: a depth-first walk from the modules in name order turns the links it meets going back into a loop's closing link. A different order can give a slightly different longest chain.
- **The day matters.** The repository changes every day; these are the numbers for 2 December 2026.

## How it was made with Plotlay

1. `scripts/import_graph.py` reads the repository and writes the import links and the modules as CSV (names, sizes and links only). Plotlay's repository is private, so the script is here to show the method; the data is the result.
2. **A table in Analysis:** `data/plotlay_table.csv`, an import a row, then a row per module carrying its group.
3. **Make a chart, Links and hierarchy:** from, to, and the group column as groups. Round a circle bundles each link through the groups (hierarchical edge bundling); in levels puts the app and the connector on top and the engine along the foot.
4. **The counts, the most imported and the longest chain** come with the chart; a click on a node picks out its links.
5. **PNG** for the pictures here, and a slide on a board.

## What's here

| Path | What |
|---|---|
| [`data/links.csv`](data/links.csv) | 5,352 imports: from, to, and whether static or loaded on first use |
| [`data/modules.csv`](data/modules.csv) | 1,197 modules: group, bytes, lines, whether it touches the page |
| [`data/plotlay_table.csv`](data/plotlay_table.csv) | Both as the one table the Plotlay example uses |
| [`data/numbers.json`](data/numbers.json) | Every number on this page |
| [`python/engine_graph.ipynb`](python/engine_graph.ipynb) | A narrated notebook that recomputes every number from `data/` |
| [`scripts/import_graph.py`](scripts/import_graph.py) | How the data was read from the repository |
| [`visuals/`](visuals) | The charts, made in Plotlay |

### Run the notebook

```
python -m venv .venv && . .venv/bin/activate
pip install -r python/requirements.txt
jupyter notebook python/engine_graph.ipynb
```

## Licences

Our tables and visuals are CC BY 4.0 ([LICENSE-DATA](LICENSE-DATA)); the code is MIT ([LICENSE](LICENSE)). See [NOTICE](NOTICE). No Plotlay source code is included.
