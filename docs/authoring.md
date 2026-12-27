# Course authoring

To use an existing course, follow [Curriculum updates](curriculum.md). The commands below are for editing the bundled database in `curriculum/course.sqlite`.

## Edit one concept

Export a concept to a new file. This example uses concept 10.

```sh
npm run course -- export concept.json --id 10
```

Edit the lesson, exercises or examples in the JSON file. Keep the concept ID stable so existing reviews and saved cards stay attached to the right topic.

**Only import files you trust.** The importer runs reference solutions in local Python to calculate expected results and generate walkthroughs. Review the code before importing.

```sh
npm run course -- import concept.json --trusted --update
npm test
```

Omit `--update` when adding a new concept. Run `npm run course -- --help` for other commands. If you previously installed a release, [switch back to the bundled course](curriculum.md) and restart to see your changes.

## Publish a curriculum release

Commit the updated database. Push a tag in the form `curriculum-v1.2.0`, using the new version number. After the cross-platform checks pass, GitHub Actions validates and publishes the bundled database to GitHub Releases. Learner progress stays separate.
