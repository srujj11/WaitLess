import { Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { Home } from "./pages/Home";
import { NotFound } from "./pages/NotFound";
import { QueueJoinPage } from "./pages/QueueJoinPage";
import { Styleguide } from "./pages/Styleguide";

export function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/q/:queueId" element={<QueueJoinPage />} />
        {import.meta.env.DEV && (
          <Route path="/styleguide" element={<Styleguide />} />
        )}
        <Route path="*" element={<NotFound />} />
      </Routes>
    </Layout>
  );
}

export default App;
