import { defineConfig } from "vite";

export default defineConfig({
  server: {
    host: "127.0.0.1",
    strictPort: true,
    proxy: {
      "/login/": "http://127.0.0.1:8000",
      "/static/": "http://127.0.0.1:8000",
      "/api/ai/": "http://127.0.0.1:8000",
      "/api/readings": "http://127.0.0.1:8000",
    },
  },
});
