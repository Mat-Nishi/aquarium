import { defineConfig } from "vite";

export default defineConfig({
  // Relative paths let the build work from any GitHub Pages subfolder.
  base: "./",
  // The shared constants live outside this folder.
  server: { fs: { allow: [".."] } },
});
