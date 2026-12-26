# DSA Coach

Practice data structures and algorithms in Python with interactive lessons, step-by-step execution traces and spaced reviews.

## Quick start

Requires uv, Node.js 22+ and npm 10+.

```sh
npm run setup
npm start
```

Open [DSA Coach](http://127.0.0.1:8765/). After setup, just run `npm start`.

## Practice

Start with **Today** for scheduled reviews or pick a lesson from **Roadmap**. For coding exercises, write `solve(x)` and return the result. Tests run locally in your browser.

**Grade with GPT** sends the exercise and your answer to OpenAI. This optional feature requires the Codex CLI signed in with ChatGPT. Local tests determine whether you pass coding exercises.

## Curriculum updates

The bundled course works offline. To install a release, sign in with [GitHub CLI](https://cli.github.com/) using `gh auth login`, then run one of these commands and restart DSA Coach.

| Command | Course |
| --- | --- |
| `npm run course:download` | Latest stable curriculum |
| `npm run course:download -- 1.2.0` | A specific version (example) |
| `npm run course:download -- bundled` | Return to the bundled course |

The selected course stays installed until you change it. Your progress is separate.

## Progress

By default, DSA Coach saves your progress in `personal_progress.sqlite`. Drafts stay in your browser. Use **Progress → Export** for a backup. **Restore** replaces all progress in the active database.

### Share progress across devices with Turso (optional)

1. Create an empty [Turso Cloud database](https://docs.turso.tech/quickstart) using the Turso engine. Get the database URL and a read/write token. With the Turso CLI, run these commands after signing in.

   ```sh
   turso db create dsacoach --tursodb
   turso db show --url dsacoach
   turso db tokens create dsacoach
   ```

2. After setup, on each device copy `.env.example` to `.env` in the project root and fill in `TURSO_DATABASE_URL` and `TURSO_AUTH_TOKEN`. Use the same database on both devices. Keep the token private.
3. **Already have local progress?** Stop the app and run `npm run progress:upload` once on the device with your history. This copies your progress to an empty database and leaves the local file intact. Skip this step if you're starting fresh.
4. Run `npm start` on each device. Look for **Saved to Turso** in the sidebar. Refresh an open tab to see changes from another device.

Turso requires an internet connection. If you previously set `COACH_DB`, unset it to enable Turso. To return to local storage, remove both Turso settings and restart. Export your shared progress first if you want to restore it locally.

## Development

| Command | Purpose |
| --- | --- |
| `npm run build` | Rebuild the frontend and Python runner |
| `npm test` | Run backend, frontend and runtime checks |
| `npm run lint` | Check Python code and formatting |
| `npm run browser:install` | Install Chromium for Playwright |
| `npm run browser` | Run the browser test with the app stopped |
| `npm run course -- --help` | Show course import and export options |

Edit the bundled `curriculum/course.sqlite` with `npm run course`. Downloads use `curriculum/installed.sqlite`. Push a tag such as `curriculum-v1.2.0` to publish the bundled database to GitHub Releases after CI passes. Keep concept IDs stable so saved progress stays linked to the right lessons. Only import trusted files because imports execute the reference solutions.
