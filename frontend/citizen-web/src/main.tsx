import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { Layout } from "./components/ui";
import "./index.css";
import { Home } from "./pages/Home";
import { Lookup } from "./pages/Lookup";
import { ReportFlow } from "./pages/ReportFlow";
import { DeadAnimal, NotFound, Soon } from "./pages/Simple";
import { usePath } from "./router";

function App() {
  const path = usePath();
  const code = /^\/r\/([^/]+)$/.exec(path)?.[1];
  let page;
  if (path === "/") page = <Home />;
  else if (path === "/reportar") page = <ReportFlow />;
  else if (code) page = <Lookup code={decodeURIComponent(code)} />;
  else if (path === "/animal") page = <DeadAnimal />;
  else if (path === "/mapa") page = <Soon title="Mapa ambiental" />;
  else if (path === "/ayudar") page = <Soon title="Ayudar a mi comunidad" />;
  else page = <NotFound />;
  return <Layout>{page}</Layout>;
}

createRoot(document.getElementById("root") as HTMLElement).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
