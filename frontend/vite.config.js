import { svelte } from "@sveltejs/vite-plugin-svelte";

export default {
  // Only the app is served on the main origin. The runner has its own build.
  publicDir: "public",
  build: {
    outDir: "dist/site",
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (/node_modules\/(@codemirror|@lezer|codemirror)\//.test(id))
            return "editor";
        },
      },
    },
  },
  resolve: { conditions: process.env.VITEST ? ["browser"] : undefined },
  plugins: [svelte()],
};
