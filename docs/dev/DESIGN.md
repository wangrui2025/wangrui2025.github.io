# Why this gateway stays small

## Development and validation

The change surface is a handful of static HTML redirect files. A reviewer checks that each known route goes directly to the matching canonical route, the fallback goes to the canonical homepage, and no file redirects through another compatibility gateway. [`AGENTS.md`](../../AGENTS.md) owns the present review checklist; the HTML owns the behavior. This is different from building or testing the private Astro homepage.

The repository-owned [`python3 .github/scripts/validate_redirects.py`](../../.github/scripts/validate_redirects.py) command checks the six tracked redirect routes, and `.github/workflows/ci.yml` runs it for pull requests and `main` pushes. The strict `main` ruleset requires the exact-head `Repository validation` status from GitHub Actions App 15368. [`LATEST.md`](LATEST.md) owns the current mode and gate summary. These checks validate the public gateway contract; they do not build or deploy the separate homepage.

The validator checks one robots directive, refresh, canonical link and readable fallback link on each route. It compares the complete inline script with the expected redirect statements, ignoring blank lines and indentation. A failure identifies the route and the affected field or statement. Four in-memory edits to the root page must trigger the matching diagnostics for an indexable page, broken fallback link, wrong script destination and missing navigation. Review the fixtures when changing the markup or script. Browser navigation and live publication need separate verification.

## Hosting choice and failure diagnosis

GitHub Pages already serves this public, static compatibility address from the repository. It needs no site framework, scheduled job, application server or extra build provider. Vercel serves the real homepage through its own source repository. A gateway change should not change that site's production settings, DNS or private code. The shared [CI standard](https://github.com/mykcs/.agents/blob/main/docs/agents/CI_STANDARD.md) governs this repository's validation semantics.

If an old link fails, first distinguish the redirect HTML/path from GitHub Pages publication and the canonical site's availability. Check the live Pages source/status and the target site's live response before editing redirects. A future CI failure should be classified by whether its runner started and which validation step failed. Only change provider authority after proving the replacement on a real candidate with a rollback path.
