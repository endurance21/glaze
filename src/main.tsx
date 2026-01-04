import { createRoot } from "react-dom/client";
import App from "./App.tsx";
import "./index.css";
import { initializeApiConfig } from "./lib/api";
import { analytics } from "./lib/analytics";

// Initialize analytics early (it will load GA if VITE_GA_MEASUREMENT_ID is set)
// This ensures GA script loads as soon as possible
analytics.isEnabled(); // Trigger initialization

// Initialize API config from backend before rendering app
// This will also allow analytics to fetch GA ID from backend if not in env
initializeApiConfig().then(async () => {
  // After API config is ready, try to load GA from backend if needed
  if (!import.meta.env.VITE_GA_MEASUREMENT_ID) {
    await analytics.loadGAFromBackend();
  }
  createRoot(document.getElementById("root")!).render(<App />);
});
