import { defineConfig } from "@playwright/test";

// The tests use the real server with the real collection, and the Edge browser that comes with Windows.
// BROWSER=chrome uses Chrome instead.
export default defineConfig({
  testDir: "./tests",
  timeout: 60_000,
  workers: 2,
  use: {
    baseURL: process.env.BASE_URL || "http://127.0.0.1:8000",
    channel: process.env.BROWSER || "msedge",
    viewport: { width: 1440, height: 900 },
    colorScheme: "dark", // the page follows the device until a theme is chosen
    launchOptions: { args: ["--enable-gpu", "--ignore-gpu-blocklist"] },
  },
});
