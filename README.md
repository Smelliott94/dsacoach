# DSA Coach

A single-learner Python study app. Work through the bundled 15 phases in order or choose a topic in Roadmap. Each of the original 47 lessons includes an explanation, a Python execution trace, and five exercises. The exercises cover explanation, tracing intermediate state in short Python snippets, reconstruction, recognition and transfer. The original course has 235 activities, including 94 coding problems.

Executes python code submitted only on your local machine.

## Quick start on Windows, macOS and Linux

Install **uv** and **npm** (use npm 10 or newer with its Node.js 22+ runtime). Use a writable project folder. No separate Python install, virtual environment activation, global JavaScript packages, database service or compiler is needed on supported platforms with prebuilt packages.

Open a terminal in the folder containing this README. Run these commands on all three systems.

```sh
npm run setup
npm start
```

Setup needs internet access on first use. uv provisions Python 3.12 and the packages in `uv.lock`. npm installs the locked frontend packages and builds the site and offline Python runner. Repeat setup after updating dependencies or moving the source to another machine. Do not copy `.venv` or `node_modules` between machines.

Open [DSA Coach](http://127.0.0.1:8765/) in your browser. Keep the terminal open. Press Ctrl+C to stop. Subsequent sessions need only `npm start` and work offline. Use the numeric address because the runner checks the exact origin. Both 8765 and 8766 must be available on loopback.

- **Windows** — Use Command Prompt or PowerShell. If PowerShell blocks the npm script, use `npm.cmd run setup` and `npm.cmd start`.
- **macOS** — After setup, double-clicking `start.command` also works.
- **Linux** — Use the same commands as your normal user.
- **Moving progress** — Use **Progress → Export** and then **Restore** on the new machine. Restore replaces existing history on that machine. Browser drafts are local to the current browser profile.

Each exercise reopens with your latest draft or submitted answer. Drafts are saved in this browser and stay out of exported history. Submissions remain in **Progress**. Trace answers are paired with their input, and **Retry with support** moves to the next input.

## Optional assessment through ChatGPT

Use **Check sign-in** on any exercise to verify the local Codex CLI. GPT grading is optional and requires internet access and the Codex CLI signed in with ChatGPT. The app checks PATH on every platform and can also find the CLI bundled with ChatGPT on macOS. If necessary run `codex login` and choose ChatGPT sign-in. No API key is required or accepted.

Choose **Grade with GPT** on any exercise. This sends the question and your answer to OpenAI through Codex using your ChatGPT allowance. Written questions include the selected approach and lesson context. Trace includes the input and expected value. Code grading includes the local pass or fail result when available. Notes and earlier answers stay local.

| Exercise | GPT rubric out of 10 |
| --- | --- |
| Explanation | Mechanism 4, invariant 3, time and space 2, use case 1 |
| Trace | Accuracy of the requested value or state 10. Equivalent values count and multi-part states can earn partial credit. |
| Implementation and Transfer | Correct behavior 6, explicit requirements 2, efficiency 2. Code alone is sufficient. |
| Recognition | Approach 4, justification 3, expected costs 2, identifying the clue 1 |

- In Implementation and Transfer, GPT grades a draft and shows a refinement of your approach followed by an interview recommendation. Generated Python examples are parsed for syntax and displayed without execution. Editing changes the draft and invalidates its grade.
- **Run tests** keeps the editor open. **Submit & continue** or **Submit & finish** saves the tested version and any matching GPT grade. Only local tests determine code progress.
- For other exercises, grading directly with GPT records the attempt. Independent scores of 8–10 pass, 5–7 repeat the interval, and lower scores or fundamental misconceptions schedule review tomorrow.
- After self-grading or a local check, **Grade with GPT** attaches the grade without changing the saved result or schedule. You can also open a submission in **Progress** and select **Get feedback**. Older traces without a recorded input are available in history only.
- GPT-6 Luna is the default. You can select another available model manually. GPT grades and examples can contain mistakes.
- On timeout, missing sign-in, invalid feedback or usage limits, you can continue with the local check. Codex runs in an ephemeral, read-only session. The CLI manages its own sign-in. The app does not read credential files.

## How to practise

1. Open **Today** to start your next review or lesson. The first pass takes roughly 20–30 minutes. Step through highlighted lines and inspect the state before the line executes.
2. Close the example and write an explanation from memory. Assess your answer against the lesson. Trace a short snippet and predict the state at the checkpoint, then implement `solve(x)` in the editor. Return a value instead of printing it.
3. In **Challenge**, choose a technique and explain the clues. The local check compares your choice with the intended technique. Optional GPT grading considers the explanation and valid alternatives. Compare your own justification and complexity with the feedback. Alternative valid strategies can exist. Try the contrasting problem after a miss.
4. Save a note after an exercise. When you submit a repeat attempt, the latest note for that concept appears alongside your feedback. Expand **Earlier notes** to see the rest.
5. Use **Progress** for due dates, confused techniques, notes, submissions and JSON backup. Restore replaces all history after confirmation.

Reviews advance after an independent success when due, using intervals of 1, 3, 7, 14, 30, 60 and 90 days. Hints, supported retries and expired challenges count as assisted. A miss returns the exercise to one day. Mastery requires an independent review after a gap of at least 30 days in each exercise type.

Python runs in a fresh Pyodide worker per test run with a four-second execution timer and a 4,000-character print limit. The runner checks sample and additional inputs, not algorithm choice, memory usage or asymptotic complexity. Compare your method with the walkthrough. This is a local learning tool for your own code. Do not paste untrusted programs.

## Development

Run commands from the project root after setup.

| Command | Purpose |
| --- | --- |
| `npm run build` | Rebuild the frontend and local Python runner |
| `npm run course -- --help` | Show curriculum import and export commands |
| `npm test` | Run API tests, Svelte checks, UI tests and Pyodide reference checks |
| `npm run lint` | Check Python lint and formatting |
| `npm run browser:install` | Download Playwright's headless Chromium for the optional end-to-end test |
| `npm run browser` | Start both servers with a temporary database and exercise a real browser session |

Build after editing frontend code. Reload the browser after building. Restart the server after Python or curriculum changes. Stop the normal app before the optional browser test because it uses the same ports. The CI workflow runs these checks on Windows, macOS and Linux.

### Project layout

- `run.py` checks the build and reserves both loopback ports before starting either server.
- `backend/app.py` serves the local API. `backend/history.py` saves progress. `backend/assessment.py` handles optional GPT grading.
- `backend/runtime.py` separates the site on port 8765 from the runner on 8766. The build writes them to `frontend/dist/site` and `frontend/dist/runtime` respectively.
- `frontend/src` contains Svelte components and TypeScript modules for scheduling, drafts, API calls, shortcuts and the runner connection. `frontend/runtime/grade.py` runs inside Pyodide. The runtime check uses the same grader.
- `personal_progress.sqllite` stores your progress, notes and submitted code in the project root. Set `COACH_DB` to use a different file.
- `curriculum/course.sqlite` contains the complete course. The API reads it at startup. `curriculum/schema.sql` defines its tables. Share this file or export concepts without including private history.

Ruff runs locally when you format a draft, run tests or open a saved coding submission. Incomplete drafts stay unchanged. Formatting past submissions for display leaves the stored originals intact.

### Adding a concept

1. Run `npm run course -- export concept.json --id 0` to get an editable template. Omit `--id 0` to export the entire course. Export creates a new file.
2. Give the concept a unique nonnegative integer `id` and a unique title. The original IDs 0–46 match saved progress, backups and drafts. Never renumber or reuse them. Use `phase` and `phaseOrder` for the group and `position` for order within it. For example, position 5 in Foundations fits between 0 and 10. Changing a phase’s order moves the entire phase. Set `prerequisite` to another concept ID or null.
3. Edit the lesson, complexity, explanation, trace cases, recognition question and both coding problems. Each solution defines Python `solve(x)`. The first three inputs correspond to the three example notes. Additional inputs are grading cases. The first input generates the walkthrough. Keep existing trace cases in order since previous attempts refer to their case number.
4. **Only import files you trust.** The command executes both reference solutions locally to generate expected outputs and walkthroughs. Run `npm run course -- import concept.json --trusted`. To edit existing IDs explicitly, add `--update`. Imports are transactional and leave omitted concepts alone.
5. Restart the server and reload the app. No frontend rebuild is needed for content changes.

To try an import on a separate copy, put `--db path/to/copy.sqlite` before the subcommand. A full export can populate an empty database. Commit the updated `curriculum/course.sqlite` to distribute the changes.
