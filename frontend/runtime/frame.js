onmessage = ({ source, origin, data }) => {
  if (source !== parent || origin !== "http://127.0.0.1:8765") return;
  const w = new Worker("runner.js");
  let timer = setTimeout(
    () => finish({ system: true, error: "Runtime startup timed out" }),
    30000,
  );
  function finish(result) {
    clearTimeout(timer);
    w.terminate();
    parent.postMessage(result, origin);
  }
  w.onerror = (e) =>
    finish({ system: true, error: e.message || "Worker failed" });
  w.onmessage = (e) => {
    if (e.data === "ready") {
      clearTimeout(timer);
      timer = setTimeout(
        () => finish({ error: "Time limit exceeded (4 seconds)" }),
        4000,
      );
      w.postMessage(data);
    } else finish(e.data);
  };
};
