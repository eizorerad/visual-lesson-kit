# This visual lesson

Start with `guide/START.md` (`../docs/START.md` in the original starter). Use the concept selector to find the relevant contract, then read the selected section. Source files and examples are available on demand. Do not load the whole library or a compiled HTML bundle just to discover what exists.

Create a new lesson in a fresh folder with the kit generator. Existing lessons contain local runtime copies; update them intentionally with `python3 upgrade.py <lesson>` from the central kit (the `upgrade` card explains statuses and version changes). Edit episode scripts and metadata first. Use the supplied primary material and this kit; sibling presentations and historical archives are unnecessary. A user's explicit scope takes priority.

If an older project lacks the navigator, consult the central kit’s `docs/START.md` and check the selected API against the project’s own runtime before reuse.

## Core contract

- Choose the viewer's question, visible operation, result and next question. Preserve the identity of the same scientific object. Distinguish records, copies, aggregates, estimates and model expectations. Keep units and comparable scales explicit. Invented examples are labelled; paper claims retain their sources.
- Compose new SVG views and local helpers when useful. A catalog entry is optional; a missing component does not forbid new work. Use verified numerical models independently of their ready-made views. A schematic motion is not a computed biological trajectory.
- A figure that must look exactly as the analysis notebook draws it (matplotlib, seaborn, plotly, Altair) is drawn in Python from the analysis's own data and code: see the `python-figures` card. Buttons then switch between figures drawn in advance. Check with `python3 figures/render.py --check` and `node qa/figures/check.cjs`.
- Keep the 1280×720 stage and compact five-control shell. Drawing area: x60–1220/y147–610. Use live semantic C colors, selectable bundled fonts and complete font licenses. Preserve the minimal canvas, notes, QA and sources. Look up `theme` or `shell` when changing them.
- Use `L.textBox` or `L.contract` for intended text regions; allocate real space instead of silently shrinking or clipping. Use the `clearance` card when labels meet lines, contours or moving geometry. Text containment alone does not prove visual clearance.
- Create persistent objects once. Keep current values, geometry, captions and controls consistent in the same paint. Use cancellable `F.driver` animation and dispose it through `ctx.onDispose`. Manual input must interrupt guided motion safely.
- Author RU/EN slides, one note per state, and relevant QA. Translate full strings; keep numerical values and object IDs unchanged. Language and appearance changes retain state. Use `languages` for the registration contract.
- Preserve native pinch, zoomed panning and reading/control gestures. Interactive regions need keyboard access and clear focus. Select `mobile`, `svg-button` or `hit-audit` when that behavior is involved.
- A narrated video is an optional extra, never a default step. After the main lesson is delivered, you may ask once whether the user also wants a video; if yes, ask which voice: a Google AI Studio key (Gemini API), a gcloud login (Cloud Text-to-Speech) or offline macOS `say` without a key. Keys stay in environment variables only. See the `narrated-video` card.
- A passing check is not a finished lesson. Run `node qa/film/review.cjs` (or open the export) and describe in words what the endpoint and mid-transition frames actually show, including what is missing. Numbers in the brief, such as duration or cue count, are part of the specification. Report exactly what you changed.
- Verify scientific values and affected interactions. Inspect real text bounds and intermediate motion after fonts load in relevant languages, fonts and backgrounds. Build with `python3 build/bundle.py`, then use `--check`; inspect the final artifact. State actual coverage, including unmeasured regions and untested physical gestures.

All domain-specific contracts are reached through `START.md` and its selector. New scenes may start with `scene` and `story`; repairs go directly to the affected capability. Read related cards only for an actual dependency. Advanced calculations, coordinate conventions and assumptions belong to the selected API guide.
