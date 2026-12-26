# DSA Coach

Practice data structures and algorithms in Python with 47 lessons, step-by-step execution traces and spaced reviews.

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

## Progress

The app saves submissions, notes and review history locally. Drafts stay in your browser.

Use **Progress → Export** to back up your history. **Restore** replaces the current history.

## Development

| Command | Purpose |
| --- | --- |
| `npm run build` | Rebuild the frontend and Python runner |
| `npm test` | Run backend, frontend and runtime checks |
| `npm run lint` | Check Python code and formatting |
| `npm run browser:install` | Install Chromium for Playwright |
| `npm run browser` | Run the browser test with the app stopped |
| `npm run course -- --help` | Show course import and export options |

The course lives in `curriculum/course.sqlite`. Keep concept IDs stable so saved progress stays linked to the right lessons. Only import trusted files because imports execute the reference solutions.
