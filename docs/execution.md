# Where code runs

Practice and interview submissions run in a fresh browser worker using Pyodide. The backend saves attempts but never executes your submissions.

| Task | Execution environment |
| --- | --- |
| Run tests on your solution | Pyodide in the browser |
| Check two GPT-generated reference solutions | Pyodide in the browser |
| Run the reference checks in `npm test` | Pyodide in Node.js |
| Import trusted author files to build a course | Local Python |

The app listens on `127.0.0.1:8765`. The Python runner uses a separate origin on port `8766`. Each worker has four seconds to execute the tests after startup.

## Using a released course

The bundled course and [downloaded releases](curriculum.md) already contain expected results and walkthroughs. The downloader checks the release size, checksum and database structure before installing it. It does not run the reference code. [Authoring a course](authoring.md) is the step that executes trusted solutions in local Python.

## What GPT receives

The app uses the Codex CLI signed in with ChatGPT. These actions send data to OpenAI.

| Action | Data sent |
| --- | --- |
| Grade an exercise or suggest a rating | The exercise, your answer and relevant lesson, trace or test context |
| Generate an interview problem | The selected topic, recent prompts for that topic and relevant feedback |
| Submit an interview for review | The problem, reference solution, submitted code, explanation and local test outcome |

You can complete the bundled lessons and rate your own reviews offline. For details on local and shared storage, see [Progress and backups](progress.md).
