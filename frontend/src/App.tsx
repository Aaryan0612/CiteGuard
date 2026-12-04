import { useEffect } from "react";
import { Route, Routes, useLocation } from "react-router-dom";
import { AppShell } from "@/components/layout/app-shell";
import { AppErrorBoundary } from "@/app/error-boundary";
import { DashboardPage } from "@/pages/dashboard";
import { VerifyPage } from "@/pages/verify";
import { RunResultsPage } from "@/pages/run-results";
import { PromptLabPage } from "@/pages/prompt-lab";
import { HistoryPage } from "@/pages/history";
import { AboutPage } from "@/pages/about";
import { NotFoundPage } from "@/pages/not-found";

function ScrollToTop() {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);
  return null;
}

export function App() {
  const location = useLocation();

  return (
    <>
      <ScrollToTop />
      <AppShell>
        <AppErrorBoundary key={location.pathname}>
          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/verify" element={<VerifyPage />} />
            <Route path="/runs/:runId" element={<RunResultsPage />} />
            <Route path="/prompts" element={<PromptLabPage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/about" element={<AboutPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </AppErrorBoundary>
      </AppShell>
    </>
  );
}
