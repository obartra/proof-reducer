# Publishing the documentation

`portal.py` writes the site. `build.py` holds the released version, the supported Lean versions and some page text. `content.py` holds the other pages and the navigation. `mockup/` holds fonts, styles and scripts.

Use a full Git checkout with release tags and Python 3.11 or newer. Run from the repository root with an empty build destination named `public`. Only run this on trusted source. The metadata extractor executes the argument parser and preflight of the selected release and checkout, stopping before pipeline creation.

```sh
python3 -m venv .docs-env
. .docs-env/bin/activate
pip install lxml==6.0.2 jsonschema==4.25.1 playwright==1.56.0
python -m playwright install chromium
python site-proposal/portal.py
bash site-proposal/build_search.sh
python site-proposal/validate_portal.py
```

For a production build, pass `--releases releases.json` to portal.py using the release feed in the publishing workflow. The unversioned site and latest track the highest published stable tag. The dev edition reads the working checkout. The first publication under v/ for a tag is preserved on later runs. If a release changes the parser, update contract.py and validation fixtures before publishing. Review compiler support, gate semantics and examples separately from the update of the release links. Evidence is always tied to the revision and hashes in sources.json.

Each edition includes HTML, Markdown, machine metadata, example projections and local search. The CLI examples undergo argument parsing and preflight only. Receipt samples are synthetic core fields. The Stage 1 fixture suite covers executable workloads separately. The docs job tests presentation, schema acceptance and rejection, link integrity, search and navigation. It does not run arbitrary sample projects.

Keep the GitHub Pages project prefix in the local server path. The release tests do this automatically. A plain file viewer cannot run the search fetches.
