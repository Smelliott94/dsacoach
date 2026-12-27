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

Start with **Today** for scheduled reviews or pick a lesson from **Roadmap**. For coding exercises, write `solve(x)` and return the result.

**Where code runs.** Pyodide runs your practice and interview submissions in a fresh web worker in your browser. The same runner checks GPT-generated solutions before you see a problem. The backend never executes your submissions.

**Grade with GPT** sends the exercise and your answer to OpenAI. This optional feature requires the Codex CLI signed in with ChatGPT. Local tests determine whether you pass coding exercises.

### Spaced reviews

Fresh reviews start blank. Use **Resume saved draft** to reopen unfinished work. On **Reveal answer**, compare your attempt with your saved card and the reference. **Edit card** changes the card independently of submission history. Choose Again, Hard, Good or Easy. Written reviews can request a GPT suggestion before you decide. After speaking or thinking through a question, select a rating yourself.

Again adds a retry after another exercise and a review tomorrow. Hard, hints and failed tests bring a question back tomorrow. Good advances one interval and Easy advances two on due reviews. To advance a coding review, pass the tests on the exact code you reveal. Skipping a run leaves its schedule unchanged.

### Interview practice

Open **Interview** to generate a new challenge using your Codex sign-in. Generation sends a topic, prior prompts and relevant feedback to OpenAI. Two generated solutions must match the examples and hidden tests in local browser workers. You can flag a faulty problem to remove it from scoring.

Type or dictate an explanation and submit it alongside your code. Review sends the problem, reference, code, explanation and test outcome to OpenAI. Grades cover efficiency, reasoning, complexity and edge cases alongside local correctness. An interrupted assessment stays pending for retry. **Progress** shows the last 20 completed first attempts, including give-ups. A missed topic returns for fresh practice after a day. Interview results never change lesson mastery.

The 47 concept illustrations are bundled [Microsoft Fluent Emoji](https://github.com/microsoft/fluentui-emoji) under the [MIT license](frontend/public/concepts/LICENSE.txt).

## Curriculum updates

The bundled course works offline. To install a release, sign in with [GitHub CLI](https://cli.github.com/) using `gh auth login`, then run one of these commands and restart DSA Coach.

| Command | Course |
| --- | --- |
| `npm run course:download` | Latest stable curriculum |
| `npm run course:download -- 1.2.0` | A specific version (example) |
| `npm run course:download -- bundled` | Return to the bundled course |

The selected course stays installed until you change it. Your progress is separate.

## Progress

By default, DSA Coach saves your progress in `personal_progress.sqlite`. Drafts stay in your browser. Use **Progress → Export** for a backup. **Restore** replaces all progress in the active database. Version 2 includes cards and saved interviews. Restoring a version 1 backup clears those newer records.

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
| `npm test` | Run backend and frontend tests, then check bundled reference solutions with Pyodide in Node.js |
| `npm run lint` | Check Python code and formatting |
| `npm run browser:install` | Install Chromium for Playwright |
| `npm run browser` | Run the browser test with the app stopped |
| `npm run course -- --help` | Show course import and export options |

Edit the bundled `curriculum/course.sqlite` with `npm run course`. Downloads use `curriculum/installed.sqlite`. Push a tag such as `curriculum-v1.2.0` to publish the bundled database to GitHub Releases after CI passes. Keep concept IDs stable so saved progress stays linked to the right lessons.

Only import trusted course files. The importer runs reference solutions in local Python to generate expected results and walkthroughs.
