import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, import.meta.dirname, "");
  return {
    plugins: [react(), tailwindcss()],
    build: {
      chunkSizeWarningLimit: 600, // three.js; it loads after the page is already usable
      rolldownOptions: {
        output: {
          codeSplitting: {
            groups: [
              { name: "three", test: /node_modules[\\/]three/, priority: 3 },
              { name: "motion", test: /node_modules[\\/](framer-motion|motion-)/, priority: 2 },
              { name: "vendor", test: /node_modules/ },
            ],
          },
        },
      },
    },
    server: {
      port: 5173,
      // The browser talks to Vite, and Vite passes /api on to the Python server.
      proxy: { "/api": { target: env.BACKEND_URL || "http://127.0.0.1:8000", changeOrigin: true } },
    },
  };
});
