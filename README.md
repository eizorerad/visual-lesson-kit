# Visual Lesson Kit

Build scientific explanations as animated, interactive HTML lessons. Start from a blank scene, combine reusable visual components, and share one self-contained HTML file.

**[Подробное описание на русском](README.ru.md)** · **[Connect to Codex](docs/codex-setup.md)** · **[Authoring guide](docs/START.md)** · **[Examples](examples/README.md)**

Version **0.19.0**. Vanilla JavaScript and SVG at runtime, with WebGL and a Canvas 2D fallback for procedural 3D scenes; Python for project generation and export. No runtime package installation or server is required to view an exported lesson.

## First edit: connect two nodes

Clone or download the [repository](https://github.com/eizorerad/visual-lesson-kit). From its root, create a blank lesson and enter the new project:

```sh
python3 create.py ../my-lesson
cd ../my-lesson
```

Open `index.html` to see the empty drawing area. Press L to switch the lesson to English. In `js/episodes/blank.js`, paste this code inside `build(ctx)`, immediately before `return scene.root;`:

```js
const action = 'Удвоить вес ребра';
D.i18n.pack('en', { strings: { [action]: 'Double the edge weight' } });

let weight = 1;
const button = T.svgButton(scene.svg, {
  id: 'edge-weight', label: action, pressed: false,
  box: { x: 375, y: 300, width: 530, height: 110 },
  onActivate() {
    weight = weight === 1 ? 2 : 1;
    edge.setAttribute('stroke-width', 4 * weight);
    label.setText(weight);
    button.setPressed(weight === 2);
  }
});
const edge = F.line(button.g, 400, 380, 880, 380, C.white, 4 * weight);
const label = L.textBox(button.g, {
  x: 600, y: 310, width: 80, height: 60, text: weight
});
F.dot(scene.svg, 400, 380, 18, C.blue);
F.dot(scene.svg, 880, 380, 18, C.blue);
ctx.onDispose(button.dispose);
ctx.onDispose(label.dispose);
```

Rebuild from the lesson folder:

```sh
python3 build/bundle.py
```

Open `dist/lesson.html`. Click the line between the two nodes: the weight above it changes from 1 to 2 and the line thickens. Click again to return to 1. To use the keyboard, tab to the edge and press Enter or Space. The nodes stay in place.

To start with the 13 demos, run `python3 create.py ../my-gallery --template gallery` from the kit root. To preview further edits locally, run `python3 serve.py --port 8150` from the lesson folder and visit `http://127.0.0.1:8150`. Generated projects contain their own runtime, guides, data and notices. The generator refuses to overwrite nonempty folders.

By default a project receives the whole component library, so any template's actors can be added later. `--lean` copies only the shared runtime plus the selected template's scripts, data, builders and checks (about 6 MB instead of 14 MB for the tRNA film); the full toolkit can always be regenerated from the checkout.

## Keep a lesson current

Every generated project records the checksum of each kit file in `lesson-kit.json`. From the repository root:

```sh
python3 upgrade.py ../my-lesson            # report: add / update / same / conflict
python3 upgrade.py ../my-lesson --apply    # replace pristine kit files, back up the old ones
```

Authored files (`index.html`, `js/config.js`, `README.md`, your own docs, assets and episodes) are never touched. A kit file that you edited locally is reported as a conflict and kept unless you pass `--force`; replaced files are saved under `.vlk-upgrade-backup/`. Lessons created before checksums existed are upgraded conservatively: missing runtime files are added and differing ones are only replaced with `--force`. [Version notes](docs/upgrading.md) describe what each release changed.

**Prerequisites:** Python 3.9+ for generation and export, and a modern browser for viewing. Node.js is optional and used for development tests; see [Contributing](CONTRIBUTING.md).

## Use with Codex

From the repository root:

```sh
python3 tools/install-codex-skill.py
python3 tools/install-codex-skill.py --check
```

The installer connects the included `visual-lessons` skill to your full local checkout. Then ask Codex:

```text
Use $visual-lessons to create an explanatory lesson about telomerase.
Research primary sources. Start with molecular-views: show the complex,
then the RNA/DNA detail, using the same source coordinates.
Explain each transformation, keep RU/EN text, and check the exported HTML
in a browser. Create the project outside the library directory.
```

Read the [complete setup guide](docs/codex-setup.md) for installation scope, relocation, existing skills, troubleshooting and browser verification. This is a local library and skill; it does not require an MCP server or an API key of its own.

## What you can assemble

**Graph alignment and QUBO:** the new [Q-Align teaching pack](docs/graph-alignment.md) supplies 26 bilingual scenes, with a beginner opening and twelve notebook-detail scenes, fixed graph layouts, an explicitly labelled four-person warm-up, and source-backed scores, barriers and SA trajectories. Create it with `python3 create.py /absolute/new-lesson --template q-align --lean --palette ocean`.

![A source-backed telomerase complex view with labeled protein, RNA and DNA](docs/images/molecular-overview.png)

[See the atomic detail view](docs/images/molecular-detail.png) · [Run the two-scene example locally](examples/README.md)

| Template | Starting point |
| --- | --- |
| `blank` | One editable scene with an empty drawing area and a RU/EN note |
| `q-align` | Graph alignment and QUBO, from a worked example to the notebook results |
| `spatial-biology` | Procedural 3D cell labelling, bead/droplet capture, barcode–feature–UMI explanation and paired RNA/ADT libraries |
| `molecular-views` | Coordinate-backed complex overview and atomic detail, fitted camera, rotation, shared depth ordering and source provenance |
| `atac-seq` / `atac-components` | Four-minute ATAC-seq film with remixable cues, or independent source structures, readout and quantitative views |
| `trna-journey` | Continuous 6:38 tRNA film; remix named episodes, timing and RU/EN captions; atomic stem, D/T contacts, Mg/water and space-filling spheres |
| `rna-prediction` | Motif energies and alignment evidence → pair topology → 2D and schematic 3D; 20 scenes, 91 states, verified ViennaRNA data |
| `rna-folding` | Connected 17-scene explanation of RNA structure and folding concepts |
| `molecular` | Schematic DNA, proteins, CRISPR, chromatin and RNA-processing actors |
| `molecular-check` | Seven molecular elements with authored motion and close-up inspection |
| `chemistry-bridge` | 16 visual stories connecting chemistry to biological mechanisms |
| `methods` | Statistical, biological and geometric operations |
| `explanations` | Connected comparisons, distributions and stepwise derivations |
| `synthesis` | A recurring map linking model, observations and verification |
| `film` | Complete seven-cue film on the cinema clock (PCR: one molecule to 1024 copies) to replace with your own actors and catalog |
| `narrated` | Narrated film with chapters, shots and spoken RU/EN cues with tone markup; an MP4 with voice, subtitles and chapters is built on request (Gemini API key, gcloud Cloud TTS or offline `say`) |
| `crispri` | Eleven ordered CRISPRi design scenes: dCas9 origin and delivery, guide factory, repression, libraries, MOI, evidence and checks |
| `gallery` | General component gallery and teaching patterns |

The shared shell provides Russian/English switching, black/white backgrounds, three palettes, two text fonts, step navigation, reading notes and questions. Motion utilities preserve object identity; layout and interaction audits help find problems before export.

The separate [3D biology section](docs/three-dimensional.md) provides reusable `V3` molecule meshes, cell surfaces, capture beads, primers, droplets and barcode records. Start with `python3 create.py ../my-3d-lesson --template spatial-biology --lang en --palette ocean` for three complete editable scenes (24 states); [open the standalone example locally](examples/README.md). Geometry, visible molecule counts and trajectories are illustrative. The template follows the original solid-bead Drop-seq CITE-seq workflow and distinguishes co-capture from later synthesis. All components and recipes travel with new projects; other templates do not load these scenes.

The [RNA prediction template](docs/rna-prediction.md) preserves a continuous causal narrative and its pacing. Create it with `python3 create.py ../my-rna-prediction --template rna-prediction --palette ocean`; [open the standalone example locally](examples/README.md). The [indexed RNA actor](docs/rna-pair-molecule.md) and [visual/motion style recipe](docs/cinematic-explanation.md) can be reused independently.

The molecular constructor combines two high-level presets—`MolecularScenes.overview` and `MolecularScenes.detail`—with lower-level trace, fragment, camera, locator and control components. Follow the [assembly recipe](docs/molecular-views.md), [API](docs/molecular-views-api.md) and [PDB import guide](docs/molecular-data.md). Rotating source coordinates changes the view; it does not compute a folding trajectory or molecular dynamics.

## Figures from Python

When a scene must show a figure exactly as the analysis notebook draws it, draw it in Python: matplotlib, seaborn, pandas, plotnine, plotly or Altair. Every generated project has `figures/`: a scene module `figures/<scene>.py` defines `render(saver)`, and `python3 figures/render.py` saves each figure in Russian and English (translated labels, decimal commas) as lossless WebP with a manifest. `FIG.figure` (`js/lib/figures.js`) places it on the stage and shows the image for the page's language; buttons switch between figures drawn in advance, and the page computes nothing. `figures/figures.ipynb` runs the same code in Jupyter; `python3 figures/render.py --check` and `node qa/figures/check.cjs` check files, sizes, languages and the export. See [docs/python-figures.md](docs/python-figures.md) and the example in `starter/figures/examples/`.

## Look at the frames

Automated checks measure text bounds, node identity and sources; they cannot see an empty stage or a drawing lost in a corner. Every generated project carries a frame review:

```sh
node qa/film/review.cjs --expect-duration 40-70 --expect-cues 5-7
```

It renders each cue endpoint and transition midpoint in both languages, measures how much of the drawing area is used, and reports empty stages, sparse drawings, geometry displaced outside the drawing area, uncontracted or overflowing text, a stage that changes with the language or with the order of seeks, and duration or cue count against the brief; small drawings, labels that pop or teleport, close-ups, off-frame geometry during motion and dissolving edges are listed as notes to look at. Contact sheets go to `qa-output/film-review/`. Look at them and describe what the frames show; see [docs/film-review.md](docs/film-review.md).

## Find the right component

```sh
python3 docs/navigation/route.py "protein RNA complex 3D"
python3 docs/navigation/route.py --show molecular-views
python3 docs/navigation/route.py --tree
```

The selector reads a compact metadata catalog. Open the returned guide sections before inspecting implementation files. Start with a viewer's question and choose a visual operation that explains it; templates are editable examples, not mandatory presentation outlines.

## Development and attribution

[Contributing](CONTRIBUTING.md) lists test and browser-check commands; [CHANGELOG.md](CHANGELOG.md) summarizes releases.

Visual Lesson Kit is authored by **Leonid Klarov** ([eizorerad](https://github.com/eizorerad), [eizonix@gmail.com](mailto:eizonix@gmail.com)) and released under the [MIT License](LICENSE). Bundled fonts and structural data retain their separate terms and scientific attribution; see [third-party notices](THIRD_PARTY_NOTICES.md) and [provenance](docs/provenance.md).

## Narrated video on request

A video is an optional extra, not a default step: after the main lesson, an agent may ask once whether a narrated video is wanted and which voice to use — a Google AI Studio key (Gemini API TTS with intonation), a `gcloud` login (Google Cloud Text-to-Speech, no key) or offline macOS `say`. The `narrated` template holds the film (chapters, shots, cues whose spoken text carries a tone and `{style}`, `[pause]`, `*stress*` markup); one command voices, checks, renders and muxes it:

```sh
python3 create.py ../my-film --template narrated --palette ocean
python3 ../my-film/tools/video.py --engine say
```

Keys are read only from environment variables. See [docs/narrated-video.md](docs/narrated-video.md).

## Repeat or remix the tRNA film

```sh
python3 create.py ../my-trna-film --template trna-journey --palette ocean
python3 ../my-trna-film/build/bundle.py
```

[Open the standalone example locally](examples/README.md). Edit `js/trna-config.js` to select/reorder episodes and change motion, reading holds and bilingual text; the empty configuration retains all 39 cues and 398 seconds. The [assembly guide](docs/trna-journey.md) includes a complete shorter variant and component map. [CinemaTimeline](docs/cinema-timeline.md) can also pace explanations unrelated to RNA. Source coordinates and scientific caveats travel with the template.

## Repeat, remix or reuse the ATAC-seq film

```sh
python3 create.py ../my-atac-film --template atac-seq --palette ocean
python3 ../my-atac-film/build/atac-film.py
```

[Full film](examples/README.md): 46 cues / 240.6 seconds, source-backed 1KX5 nucleosomes and 1MUH Tn5, paired-end reading, fragment tracks and interpretation. Edit `js/atac-config.js` to choose episodes, timing and bilingual text. [Guide](docs/atac-seq.md).

For individual parts, use `--template atac-components`: [four independent scenes / 16 states](examples/README.md), with no full-film controller. [Component API and runnable assembly](docs/atac-components.md) cover structure views, nearby labels, contour-preserving straightening, read directions and histogram accumulation. Source data, reproducible builders and portable QA travel with every generated project; unrelated templates do not load the actors.
