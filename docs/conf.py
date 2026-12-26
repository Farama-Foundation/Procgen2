# Configuration file for the Sphinx documentation builder.
#
# For the full list of options see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------

project = "Procgen2"
copyright = "2026 Farama Foundation"
author = "Farama Foundation"

# -- General configuration ---------------------------------------------------

extensions = [
    "sphinx.ext.githubpages",
    "myst_parser",
    "sphinx_sitemap",
]

templates_path = ["_templates"]
exclude_patterns = ["README.md", "_build"]

# Allow `## Heading` anchors to be linked from other pages, e.g. [](page.md#heading)
myst_heading_anchors = 3

# The landing page uses the project-logo directive in place of an H1 heading
suppress_warnings = ["myst.header"]

# -- Options for HTML output -------------------------------------------------

html_theme = "celshast"
html_title = "Procgen2 Documentation"
html_baseurl = "https://procgen2.farama.org"
html_copy_source = False
html_theme_options = {
    "light_logo": "img/procgen2-black.svg",
    "dark_logo": "img/procgen2-white.svg",
    "gtag": "G-72NR1FH37T",
    "description": "Procgen2 is a community rewrite of OpenAI's Procgen benchmark: procedurally generated game environments for reinforcement learning.",
    "image": "img/procgen2-text.png",
    "versioning": True,
    "source_repository": "https://github.com/Farama-Foundation/Procgen2/",
    "source_branch": "main",
    "source_directory": "docs/",
}

html_static_path = ["_static"]
html_favicon = "_static/img/favicon.svg"
html_css_files = []

html_extra_path = ["_extra"]
site_url = html_baseurl.rstrip("/") + "/"
sitemap_url_scheme = "{link}"
sitemap_excludes = ["404/", "search/", "genindex/", "py-modindex/", "_modules/*"]
markdown_uri_doc_suffix = ".md"


def add_agent_links(app, pagename, templatename, context, doctree):
    """Canonical URLs point to the latest release, Markdown stays in this version."""
    if app.builder.name != "dirhtml":
        return
    if pagename == "404":
        # The deployment workflows move 404/index.html to the site root.
        context["pageurl"] = site_url + "404.html"
        return

    context["pageurl"] = site_url + app.builder.get_target_uri(pagename)
    if pagename in app.env.found_docs:
        href = context["pathto"](f"{pagename}.md", 1)
        context["metatags"] = context.get("metatags", "") + (
            f'\n<link rel="alternate" type="text/markdown" href="{href}" />'
        )


def register_markdown_directives(app):
    # Celshast only registers the homepage directives for HTML builders.
    if app.builder.name == "markdown":
        from celshast.farama_directives import (
            FaramaProjectHeadingDirective,
            FaramaProjectLogoDirective,
        )

        app.add_directive("project-logo", FaramaProjectLogoDirective)
        app.add_directive("project-heading", FaramaProjectHeadingDirective)


def setup(app):
    app.connect("builder-inited", register_markdown_directives)
    app.connect("html-page-context", add_agent_links)
