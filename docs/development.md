# Development

Follow [Get started](index.md) to install dependencies. Run these commands from the project root.

| Command | Purpose |
| --- | --- |
| `npm run build` | Rebuild the frontend and Python runner |
| `npm test` | Run backend and frontend tests, then check bundled reference solutions with Pyodide in Node.js |
| `npm run lint` | Check Python code and formatting |
| `npm run browser:install` | Install Chromium for Playwright |
| `npm run browser` | Run the browser test with the app stopped |
| `npm run course -- --help` | Show course import and export options |

## How the tools fit together

The Svelte frontend lives in `frontend/src/`. FastAPI serves the built site and handles storage and assessment requests. Run `npm run build` after changing frontend files. Restart the app after editing Python code.

The browser test starts a temporary app with its own SQLite database. Stop your running copy first so both ports are free. The script uses `uv run --locked node frontend/browser.mjs` so Node finds the project’s Python interpreter when it starts the test server. Install Node separately.

## Testing ChatGPT integration

The automated tests use simulated OpenAI responses and signed test ID tokens. They require no account and consume no plan allowance. For a live check, start the app with `npm start`, [connect an eligible ChatGPT Plus or Pro account](execution.md#connect-chatgpt), select a model and grade a draft. Confirm that the preview leaves your history unchanged. Sign out and check that local practice still works.

The app serves the OAuth callback at `http://127.0.0.1:8765/auth/callback`. Keep access logging disabled on that server to protect the authorization code.

## Related guides

- [Where code runs](execution.md)
- [Edit and publish the curriculum](authoring.md)
- [Preview and publish documentation](documentation.md)

The concept illustrations come from [Microsoft Fluent Emoji](https://github.com/microsoft/fluentui-emoji). The repository includes the [MIT license](https://github.com/Smelliott94/dsacoach/blob/main/frontend/public/concepts/LICENSE.txt).
