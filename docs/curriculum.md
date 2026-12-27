# Curriculum updates

The bundled course works offline. To install a release, sign in with [GitHub CLI](https://cli.github.com/) using `gh auth login`, then run one of these commands and restart DSA Coach.

| Command | Course |
| --- | --- |
| `npm run course:download` | Latest stable curriculum |
| `npm run course:download -- 1.2.0` | A specific version (example) |
| `npm run course:download -- bundled` | Return to the bundled course |

The selected course stays installed until you change it. Your progress is separate.

For details on how DSA Coach checks a downloaded database, see [Where code runs](execution.md). To change the lessons themselves, see [Course authoring](authoring.md).
