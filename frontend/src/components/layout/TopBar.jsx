import Button from "../ui/Button";
import Input from "../ui/Input";

export default function TopBar({
  userId,
  startDate,
  endDate,
  onUserIdChange,
  onStartDateChange,
  onEndDateChange,
  onQuickUpload,
  onToggleSidebar,
}) {
  return (
    <header className="topbar">
      <div className="topbar-row">
        <Button variant="ghost" size="sm" className="sidebar-toggle" onClick={onToggleSidebar}>
          Menu
        </Button>
        <div className="topbar-title">
          <p className="topbar-eyebrow">AI Expense Intelligence Copilot</p>
          <h2>Financial Intelligence Workspace</h2>
        </div>
      </div>

      <div className="topbar-controls">
        <Input
          id="user-id"
          label="User ID"
          type="number"
          min={1}
          value={userId}
          onChange={(event) => onUserIdChange(Number(event.target.value || 1))}
        />
        <Input id="start-date" label="From" type="date" value={startDate} onChange={(event) => onStartDateChange(event.target.value)} />
        <Input id="end-date" label="To" type="date" value={endDate} onChange={(event) => onEndDateChange(event.target.value)} />
        <Button onClick={onQuickUpload}>Quick Upload</Button>
      </div>
    </header>
  );
}
