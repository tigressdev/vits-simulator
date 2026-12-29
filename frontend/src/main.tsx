import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App, Opening } from "./App";
import { Provider } from "./store";
import "./styles.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode><Provider loading={(error, retry) => <Opening error={error} retry={retry} />}><App /></Provider></StrictMode>,
);
