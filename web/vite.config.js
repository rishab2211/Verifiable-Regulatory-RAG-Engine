import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    // The page runs on Vite (port 5173); answers and PDFs come from FastAPI (port 8000).
    proxy: {
      "/query": "http://127.0.0.1:8000",
      "/pdf": "http://127.0.0.1:8000",
    },
  },
});