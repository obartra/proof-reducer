# Website

`portal.py` writes the site to `public/`. It uses:

- `content.py` and `build.py` for page text
- `contract.py` for the command-line options, read from the real parser
- `results.json` for the results page
- `templates/`, `portal.css`, `portal.js` and `mockup/` for the design

To build and test it, install lxml, jsonschema and Playwright, save the published releases with `gh api`, then run:

```sh
python3 site-proposal/portal.py --releases releases.json
bash site-proposal/build_search.sh
python3 site-proposal/validate_portal.py
```

[PUBLISHING.md](PUBLISHING.md) covers releases.
