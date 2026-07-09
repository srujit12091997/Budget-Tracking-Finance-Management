import { useEffect, useState } from "react";
import { api } from "./api";
import AppShell from "./components/layout/AppShell";
import CopilotPage from "./pages/CopilotPage";
import DashboardPage from "./pages/DashboardPage";
import TransactionsPage from "./pages/TransactionsPage";
import UploadPage from "./pages/UploadPage";

const NAV_ITEMS = [
  { key: "dashboard", label: "Dashboard", icon: "D" },
  { key: "upload", label: "Upload", icon: "U" },
  { key: "transactions", label: "Transactions", icon: "T" },
  { key: "copilot", label: "SmartLedger", icon: "AI" },
];

function defaultStartDate() {
  const today = new Date();
  return new Date(today.getFullYear() - 1, today.getMonth(), 1).toISOString().slice(0, 10);
}

function defaultEndDate() {
  return new Date().toISOString().slice(0, 10);
}

export default function App() {
  const [activePage, setActivePage] = useState("dashboard");
  const [userId, setUserId] = useState(1);
  const [startDate, setStartDate] = useState(defaultStartDate());
  const [endDate, setEndDate] = useState(defaultEndDate());
  const [refreshSignal, setRefreshSignal] = useState(0);
  const [selectedTransaction, setSelectedTransaction] = useState(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [authReady, setAuthReady] = useState(false);

  // Exchange the selected demo workspace for a bearer token. The backend derives
  // identity from this token, so user_id can no longer be spoofed by the client.
  useEffect(() => {
    let cancelled = false;
    setAuthReady(false);
    api
      .authToken(`user${userId}@local.dev`)
      .catch(() => {})
      .finally(() => {
        if (!cancelled) setAuthReady(true);
      });
    return () => {
      cancelled = true;
    };
  }, [userId]);

  return (
    <AppShell
      navItems={NAV_ITEMS}
      activeNav={activePage}
      onNavChange={setActivePage}
      sidebarOpen={sidebarOpen}
      onCloseSidebar={() => setSidebarOpen(false)}
      topBarProps={{
        userId,
        startDate,
        endDate,
        onUserIdChange: (nextUserId) => {
          setUserId(Math.max(nextUserId || 1, 1));
          setSelectedTransaction(null);
        },
        onStartDateChange: setStartDate,
        onEndDateChange: setEndDate,
        onQuickUpload: () => setActivePage("upload"),
        onToggleSidebar: () => setSidebarOpen((prev) => !prev),
      }}
    >
      {authReady && activePage === "dashboard" ? (
        <DashboardPage
          userId={userId}
          startDate={startDate}
          endDate={endDate}
          onStartDateChange={setStartDate}
          onEndDateChange={setEndDate}
          refreshSignal={refreshSignal}
          onRefresh={() => setRefreshSignal((value) => value + 1)}
          onViewTransactions={() => setActivePage("transactions")}
          onSelectTransaction={setSelectedTransaction}
        />
      ) : null}

      {authReady && activePage === "upload" ? (
        <UploadPage
          userId={userId}
          onUploaded={() => {
            setRefreshSignal((value) => value + 1);
            setActivePage("dashboard");
          }}
        />
      ) : null}

      {authReady && activePage === "transactions" ? (
        <TransactionsPage
          userId={userId}
          startDate={startDate}
          endDate={endDate}
          onStartDateChange={setStartDate}
          onEndDateChange={setEndDate}
          refreshSignal={refreshSignal}
          selectedTransaction={selectedTransaction}
          onSelectTransaction={setSelectedTransaction}
          onAskCopilot={() => setActivePage("copilot")}
        />
      ) : null}

      {authReady && activePage === "copilot" ? (
        <CopilotPage
          userId={userId}
          startDate={startDate}
          endDate={endDate}
          activeTransaction={selectedTransaction}
        />
      ) : null}
    </AppShell>
  );
}
