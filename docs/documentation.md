# Documentation

Edit the Markdown files in `docs/`. GitHub displays them directly and Zensical builds the same files into a searchable website. Use relative links such as `[Spaced reviews](reviews.md)` and add new pages to the navigation in `zensical.toml`.

## Preview locally

Run this command from the project root. uv installs the documentation dependencies from the lockfile.

```sh
uv run --locked --group docs zensical serve
```

Open [the local documentation](http://localhost:8000/). The preview updates when you save a page. Press **Ctrl+C** to stop it.

## Check the build

```sh
uv run --locked --group docs zensical build --clean --strict
```

Zensical writes generated files to `site/`. Commit the source files and configuration only.

If the live preview cannot start its file watcher, build the site as above and serve the output with Python instead. Rebuild after edits and refresh [the preview](http://127.0.0.1:8000/).

```sh
uv run --locked --group docs python -m http.server 8000 --bind 127.0.0.1 --directory site
```

## Publish to GitHub Pages

In the repository’s **Settings → Pages**, select **GitHub Actions** as the source. Run **Actions → Documentation → Run workflow** on `main` for the first deployment.

Pull requests that change the docs or build configuration run a strict build. Once Pages is enabled, changes to those files on `main` also deploy the site. The deployment uploads only the generated documentation.
