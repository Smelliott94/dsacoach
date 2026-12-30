const { appOrigin, workerURL } = window.runtimeConfig;
let worker;
let timer;
let ready = false;
let pending;

function stop() {
  clearTimeout(timer);
  if (worker) {
    worker.onmessage = worker.onerror = null;
    worker.terminate();
    worker = undefined;
  }
  ready = false;
  pending = undefined;
}

function finish(result) {
  const submitted = !!pending;
  stop();
  // A failed idle preload can retry on demand without a restart loop.
  if (!submitted) return;
  parent.postMessage(result, appOrigin);
  preload();
}

function execute() {
  clearTimeout(timer);
  timer = setTimeout(
    () => finish({ error: "Time limit exceeded (4 seconds)" }),
    4000,
  );
  worker.postMessage(pending);
}

function preload() {
  if (worker) return;
  worker = new Worker(workerURL);
  timer = setTimeout(
    () => finish({ system: true, error: "Runtime startup timed out" }),
    30000,
  );
  worker.onerror = (e) =>
    finish({ system: true, error: e.message || "Worker failed" });
  worker.onmessage = ({ data }) => {
    if (data !== "ready") return finish(data);
    clearTimeout(timer);
    ready = true;
    if (pending) execute();
  };
}

onmessage = ({ source, origin, data }) => {
  if (source !== parent || origin !== appOrigin || pending) return;
  pending = data;
  if (ready) execute();
  else preload();
};
onpagehide = stop;
onpageshow = preload;
