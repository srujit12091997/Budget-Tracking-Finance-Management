import { useState } from "react";
import AppShell from "./components/layout/AppShell";
import CopilotPage from "./pages/CopilotPage";
import DashboardPage from "./pages/DashboardPage";
import TransactionsPage from "./pages/TransactionsPage";
import UploadPage from "./pages/UploadPage";

const NAV_ITEMS = [
  { key: "dashboard", label: "Dashboard", icon: "D" },
  { key: "upload", label: "Upload", icon: "U" },
  { key: "transactions", label: "Transactions", icon: "T" },
  { key: "copilot", label: "AI Copilot", icon: "AI" },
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
      {activePage === "dashboard" ? (
        <DashboardPage
          userId={userId}
          startDate={startDate}
          endDate={endDate}
          onStartDateChange={setStartDate}
          onEndDateChange={setEndDate}
          refreshSignal={refreshSignal}
          onViewTransactions={() => setActivePage("transactions")}
          onSelectTransaction={setSelectedTransaction}
        />
      ) : null}

      {activePage === "upload" ? (
        <UploadPage
          userId={userId}
          onUploaded={() => {
            setRefreshSignal((value) => value + 1);
            setActivePage("dashboard");
          }}
        />
      ) : null}

      {activePage === "transactions" ? (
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

      {activePage === "copilot" ? (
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
