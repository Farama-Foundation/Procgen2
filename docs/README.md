# Procgen2 documentation

This directory contains the source for the Procgen2 documentation website, built with [Sphinx](https://www.sphinx-doc.org/), [MyST Markdown](https://myst-parser.readthedocs.io/), and the Farama [Celshast](https://github.com/Farama-Foundation/Celshast) theme.

For documentation changes, open an issue or pull request in the [Procgen2 repository](https://github.com/Farama-Foundation/Procgen2).
For more information about how to contribute to the documentation go to our [CONTRIBUTING.md](https://github.com/Farama-Foundation/Celshast/blob/main/CONTRIBUTING.md)

## Building the docs locally

From the repository root, with [mise](https://mise.jdx.dev) installed:

```bash
mise trust && mise install  # once, to get `just`
just docs-serve
```

This creates a `.venv`, installs the docs dependencies, and opens the site in your browser. The site rebuilds automatically when you save a file. Run `just` to list the other recipes (`docs-build`, `docs-clean`).

Without mise or just:

```bash
pip install -r docs/requirements.txt
sphinx-autobuild -b dirhtml docs docs/_build/html
```

Then open <http://127.0.0.1:8000>.

## Layout

- `index.md`: landing page, and the table of contents (`toctree` blocks) for the sidebar
- `development.md`: building the games and implementing new ones
- `_static/img/`: images; logos live here
- `conf.py`: Sphinx and theme configuration

## Adding a page

1. Create a Markdown file, e.g. `docs/environments/coinrun.md`, starting with a `# Title` heading.
2. Add its path (without `.md`) to the matching `toctree` block in `index.md`, so it appears in the sidebar.

To add a new sidebar section, add another `toctree` block with its own `:caption:`.

## Deployment

**Docs Versioning** builds from a release tag and publishes the generated
site to the `gh-pages` branch. A version needs both a matching Git tag
(e.g. `v0.1.0`) and at least one non-yanked distribution on PyPI. The
`PYPI_PACKAGE` repository variable defaults to `procgen2`.

Tag pushes and published GitHub releases trigger a check. The hourly check
picks up delayed uploads and tags created by other workflows. Run **Docs
Versioning** from the Actions tab to check again immediately. Each run
publishes one missing version under its tag (e.g. `/v0.1.0/`). Only the
newest stable release also updates <https://procgen2.farama.org/>.

Pushing to `main` does not publish documentation. To refresh the separate
[development preview](https://procgen2.farama.org/main/), run **Update
development docs preview** from the Actions tab.

## Agent and LLM support

The site publishes a Markdown copy of each page alongside the HTML. Each HTML
page links to its Markdown copy in the same version. Canonical URLs and
`sitemap.xml` point to the latest release. Sphinx copies `robots.txt` and
`llms.txt` from `_extra/` to the output root. Update the links in
`_extra/llms.txt` when adding or renaming pages.

To reproduce the deployment build from the repository root on Linux, run

```bash
sphinx-build -b dirhtml docs _build
sphinx-build -b markdown -d _build/.doctrees docs _build_md
(cd _build_md && find . -name '*.md' -exec cp --parents -t ../_build {} +)
```
