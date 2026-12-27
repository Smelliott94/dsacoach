# Get started with DSA Coach

DSA Coach runs on your computer. Work through a Python algorithm, trace a solution step by step, then try it again from memory.

## Start the app

Install [uv](https://docs.astral.sh/uv/), [Node.js](https://nodejs.org/) 22 or newer and npm 10 or newer. If you already have a copy of the project, skip the first two commands.

```sh
git clone https://github.com/Smelliott94/dsacoach.git
cd dsacoach
npm run setup
npm start
```

Open [DSA Coach on your computer](http://127.0.0.1:8765/). Keep the terminal open while you practice. Press **Ctrl+C** to stop the app. Next time, run `npm start` from the project directory.

## Try your first lesson

1. Open **Today** and select **Start session**, or pick a topic in **Roadmap**.
2. Step through the example. Before each step, predict which value will change.
3. Select **Test my recall**. Explain the idea in your own words.
4. For coding exercises, implement `solve(x)`, return the result and choose **Run tests**. Submit when you’re ready.

The bundled course, local tests and self-rated reviews work offline after setup. No account is required. Optional GPT feedback and [interview practice](interviews.md) require an eligible **ChatGPT Plus or Pro** account. Choose **[Continue with ChatGPT](execution.md#connect-chatgpt)** in the top right.

## Continue learning

- [Review a topic from memory](reviews.md) and decide when to see it again.
- [Practice an unfamiliar interview question](interviews.md) and find gaps in your explanation.
- [Install a curriculum release](curriculum.md) without replacing your history.
- [Back up progress or share it across devices](progress.md).

## Work on DSA Coach

[Development](development.md) covers builds and tests. Separate guides explain [course authoring](authoring.md) and [publishing the docs](documentation.md).
