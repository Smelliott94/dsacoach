importScripts("pyodide.js");

async function start() {
  const [py, response] = await Promise.all([
    loadPyodide({ indexURL: new URL(".", self.location.href).href }),
    fetch("grade.py"),
  ]);
  if (!response.ok) throw new Error("Python grader unavailable");
  const grade = await response.text();
  self.onmessage = ({ data }) => {
    try {
      py.globals.set("payload", JSON.stringify(data));
      postMessage(JSON.parse(py.runPython(grade)));
    } catch (error) {
      postMessage({ system: true, error: String(error).slice(-800) });
    }
  };
  postMessage("ready");
}
start().catch((error) => postMessage({ system: true, error: String(error) }));
