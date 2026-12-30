# Where code runs

Practice and interview submissions run in a fresh browser worker using Pyodide. The backend saves attempts but never executes your submissions.

| Task | Execution environment |
| --- | --- |
| Run tests on your solution | Pyodide in the browser |
| Check two AI-generated reference solutions | Pyodide in the browser |
| Run the reference checks in `npm test` | Pyodide in Node.js |
| Import trusted author files to build a course | Local Python |

The app listens on `127.0.0.1:8765`. The Python runner uses a separate origin on port `8766`. Coding exercises, interview generation and the interview editor preload one worker. After each run the frame terminates that worker before warming up a fresh one. Leaving these views releases the worker. Each worker has four seconds to execute the tests after startup.

The worker, grader and Pyodide files share a URL based on their contents. The browser can reuse cached files across runs for up to one year. Rebuilding with changed files produces a new URL.

## Using a released course

The bundled course and [downloaded releases](curriculum.md) already contain expected results and walkthroughs. The downloader checks the release size, checksum and database structure before installing it. It does not run the reference code. [Authoring a course](authoring.md) is the step that executes trusted solutions in local Python.

## Connect ChatGPT

You can study the bundled lessons, run Python tests and rate your own reviews without an account. GPT grading, suggested recall ratings and generated interview practice require internet access and an eligible **ChatGPT Plus or Pro** account. A Free account is insufficient for these features. OpenAI also checks account and workspace permissions. See [OpenAI’s current eligibility requirements](https://developers.openai.com/siwc/quickstart) and [plan access troubleshooting](https://developers.openai.com/siwc/token-sharing-open-source/errors-and-recovery/).

1. Open [DSA Coach](http://127.0.0.1:8765/) using the numeric address so the sign-in callback returns to the same site.
2. Choose **Continue with ChatGPT** in the top right. Allow the new tab to open, sign in and authorize plan usage.
3. Return to DSA Coach. Open the profile icon in the top right to choose a model. **Automatic** uses the first model listed for your account. You can choose a different model for both reviews and interviews.

If you used an older version, rerun `npm run setup` and restart the app. Sign in once inside DSA Coach. You can use the app without installing Codex or configuring an API key.

### Accounts and usage

Open the profile icon to switch accounts, reconnect, or sign out. Your course progress stays with the configured progress database when you switch. Check [ChatGPT usage](https://chatgpt.com/settings/usage) to manage limits. If you reach a limit, continue locally and retry GPT features later.

### Credentials and sign-out

The local server stores ChatGPT account registrations and renewable credentials in `~/.config/dsacoach/chatgpt.json` under your home directory. Keep this file private. Credentials stay out of progress backups and Turso. Sign out to clear local tokens and request revocation. The app keeps the account label and registration for your next sign-in. If revocation fails, disconnect the app in ChatGPT settings.

## What OpenAI receives

Opening ChatGPT settings fetches the available models for your account. When you request feedback or interview practice, the server calls the [OpenAI Responses API](https://developers.openai.com/siwc/token-sharing-open-source/models-and-inference/) with `store: false`.

| Action | Data sent |
| --- | --- |
| Grade an exercise or suggest a rating | The exercise, your answer and relevant lesson, trace or test context |
| Generate an interview problem | The selected topic, recent prompts for that topic and relevant feedback |
| Submit an interview for review | The problem, reference solution, submitted code, explanation and local test outcome |

You can complete the bundled lessons and rate your own reviews offline. For details on local and shared storage, see [Progress and backups](progress.md).
