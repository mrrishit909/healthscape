# Deployment

Target: GitHub Pages, https://mrrishit909.github.io/healthscape/ (repo `mrrishit909/healthscape`, Pages source `gh-pages` root). Base path `/healthscape/` is set in `site/vite.config.ts`.

1. Gate: `uv run pytest -q`; in `site/`: `npm run typecheck && npm run lint && npm test`, `npm run build`, `node tests/serve.mjs`, `npx playwright test --workers 1`; evidence harness and Lighthouse x3.
2. Publish: `scripts/deploy_site_pages.sh healthscape` (copy of the shared script): builds, writes `site/dist` to the `gh-pages` branch with `.nojekyll`, sets the Pages source.
3. Verify: `curl -I` the site and `data/facts.json` (200), the stylesheet content type is `text/css` before measuring, live smoke at 1440 and 390 (requests, failures, console errors, external hosts), Lighthouse x3 on the live URL.
4. Portfolio case study in `projects-site` (cover, motion tile, `project.json`), merged to main and every link checked.

CI (`.github/workflows/ci.yml`) runs the Python tests and the site typecheck, lint, unit tests and build; it never deploys. Rollback: re-run the script from an earlier commit.

Results: filled at release (see `docs/BUILD_STATUS.md`).
