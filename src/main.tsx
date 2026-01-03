import { createRoot } from "react-dom/client";
import App from "./App.tsx";
import "./index.css";
import { initializeApiConfig } from "./lib/api";

// Initialize API config from backend before rendering app
initializeApiConfig().then(() => {
  createRoot(document.getElementById("root")!).render(<App />);
});
