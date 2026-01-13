import { defineConfig } from "vite";
import react from "@vitejs/plugin-react-swc";
import path from "path";
import { componentTagger } from "lovable-tagger";

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => ({
  server: {
    host: "::",
    port: 5000,
    // Proxy API calls to backend in development
    proxy: {
      "/api": {
        target: "http://localhost:5001",
        changeOrigin: true,
      },
      "/upload": {
        target: "http://localhost:5001",
        changeOrigin: true,
      },
      "/chat": {
        target: "http://localhost:5001",
        changeOrigin: true,
      },
      "/auth": {
        target: "http://localhost:5001",
        changeOrigin: true,
      },
      "/user": {
        target: "http://localhost:5001",
        changeOrigin: true,
      },
      "/health": {
        target: "http://localhost:5001",
        changeOrigin: true,
      },
      "/sources": {
        target: "http://localhost:5001",
        changeOrigin: true,
      },
      "/scrape": {
        target: "http://localhost:5001",
        changeOrigin: true,
      },
      "/status": {
        target: "http://localhost:5001",
        changeOrigin: true,
      },
    },
  },
  plugins: [react(), mode === "development" && componentTagger()].filter(Boolean),
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  // For production, build to dist directory (will be served by FastAPI)
  build: {
    outDir: "dist",
    // Don't set base path - we want relative paths so FastAPI can serve it
  },
}));
