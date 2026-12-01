import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { Layout } from "./components/ui";
import "./index.css";
import { Help } from "./pages/Help";
import { Home } from "./pages/Home";
import { Landing } from "./pages/Landing";
import { Lookup } from "./pages/Lookup";
import { MapPage } from "./pages/MapPage";
import { PlacePage } from "./pages/PlacePage";
import { ReportFlow } from "./pages/ReportFlow";
import { Consult, DeadAnimal, NotFound } from "./pages/Simple";
import { usePath } from "./router";

function App() {
  const path = usePath();
  const code = /^\/r\/([^/]+)$/.exec(path)?.[1];
  const place = /^\/lugar\/([^/]+)$/.exec(path)?.[1];
  let page;
  if (path === "/") page = <Landing />;
  else if (path === "/inicio") page = <Home />;
  else if (path === "/reportar") page = <ReportFlow />;
  else if (code) page = <Lookup code={decodeURIComponent(code)} />;
  else if (place) page = <PlacePage code={decodeURIComponent(place)} />;
  else if (path === "/animal") page = <DeadAnimal />;
  else if (path === "/mapa") page = <MapPage />;
  else if (path === "/ayudar") page = <Help />;
  else if (path === "/consultar") page = <Consult />;
  else page = <NotFound />;
  return <Layout path={path}>{page}</Layout>;
}

createRoot(document.getElementById("root") as HTMLElement).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
