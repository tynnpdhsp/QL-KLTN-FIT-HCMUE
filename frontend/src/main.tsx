import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router";
import { App } from "./app/App";
import { SessionProvider } from "./app/session";
import { Feedback } from "./components/feedback";
import "./styles/app.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <SessionProvider>
        <App />
        <Feedback />
      </SessionProvider>
    </BrowserRouter>
  </StrictMode>,
);
