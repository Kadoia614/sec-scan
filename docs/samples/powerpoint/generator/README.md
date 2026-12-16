# Sample PPTX template — generator

Builds `../sample.pptx`: a **public, brand‑neutral** PowerPoint template for the
Matrix/secmatrix PPTX report engine. It is *not* a copy of the production
StrataSec deck — the layouts were designed from scratch (dark "SecMatrix"
covers + light content, teal/amber on deep navy, a recon‑reticle + hex‑node
motif).

## What it produces

One slide master with **17 reusable, functional layouts** (plus pptxgenjs's
empty `DEFAULT`) covering every report component the generator emits. Each
placeholder is **named after the `data_field`** it should receive, so the
Admin → Templates PPTX mapping screen is self‑evident. The file ships with
**0 slides** (layouts only), so generated reports contain only generated
content.

Suggested component → layout mapping:

| Layout | Components |
|---|---|
| Capa | `cover` |
| Divisor de Seção | `findings_cover`, `timeline_cover`, `retest_cover` |
| Encerramento | `end` |
| Conteúdo — Texto | `summary`, `scope`, `methodology`, `final_considerations`, `observations` |
| Conteúdo — Imagem | `severity_chart`, `attack_chain`, `timeline`, `findings_list`, `detection_chart`, `detection_comparison`, `detection_tool_efficacy`, `detection_position_coverage` |
| Estatísticas — Execução | `execution_stats` |
| Detecção — Tempos | `detection_times` |
| Detecção — Resumo | `detection_summary` |
| Reteste — Resumo | `retest_summary` |
| Achado | `finding` |
| Evidência — Imagem | `evidence` |
| Evidência — Código | `evidence_text` |
| Evidência — Nota | `evidence_note`, `caveat` |
| Recomendação | `recommendation` |
| Reteste — Achado | `retest_finding` |
| Partes Interessadas | `stakeholders` |
| Tipo de Teste | `pentest_type_*` |

## One-step ingest (upload + parse + map)

The `ingest_pptx` management command does the whole admin flow for a template
that follows this sample's naming convention — upload, parse, component→layout
mappings and placeholder→`data_field` links — in a single call:

```sh
docker compose exec backend python manage.py ingest_pptx \
    docs/samples/powerpoint/sample.pptx --name Default
```

It relies on the convention baked into this sample: layouts named by function
(`Capa`, `Conteudo - Texto`, `Achado`, …) and placeholders named
`Rótulo (data_field)`, from which the `data_field` is read directly. The
layout→component table and the three shared-placeholder overrides live in the
command (`backend/secmatrix/management/commands/ingest_pptx.py`). On this
sample it produces **44 component mappings** (30 fixed components + one
`pentest_type_<slug>` per enabled pentest type) and **160 placeholder links**.
Anything it cannot resolve is left unmapped and printed as a warning — it never
guesses. By default it deactivates any other active template (pass
`--keep-existing` to skip, `--skip-thumbnails` to skip LibreOffice,
`--user <email>` to record an uploader).

## How to rebuild (Docker)

Needs node (pptxgenjs) + python‑pptx + Pillow + LibreOffice. The `Dockerfile`
bundles them; or reuse the `secmatrix-backend` image for the python/LibreOffice
steps and `node:20-slim` for the deck step.

```sh
docker build -t secmatrix-pptx .
docker run --rm -v "$PWD":/work -w /work secmatrix-pptx bash -lc '
  npm install pptxgenjs@3.12.0 >/dev/null 2>&1
  python3 assets.py                        # brand backgrounds + logo mark -> out/assets
  node deck.js                             # layouts -> out/sample.pptx
  python3 postproc.py out/sample.pptx      # fix pptxgenjs content-type bug, type pic phs, strip slides
  python3 ph_inspect.py out/sample.pptx    # verify layouts/placeholders
'
```

`qa_render.py out/sample.pptx out/qa.pptx` builds a throwaway deck (one slide
per layout, filled with sample data) for visual QA — render it to PDF with
LibreOffice.

### Important: pptxgenjs 3.12 content-type bug

pptxgenjs omits the `slideMaster1.xml` Override in `[Content_Types].xml`, which
makes the file unreadable by python‑pptx < 1.1 (the production parser is 1.0.2)
and prompts PowerPoint to "repair". `postproc.py` adds it back — do not skip it.
