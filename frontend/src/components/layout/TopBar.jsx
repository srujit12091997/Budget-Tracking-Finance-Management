import { useTheme } from "../../lib/theme";
import Button from "../ui/Button";
import Input from "../ui/Input";
import Select from "../ui/Select";
import { MenuIcon, MoonIcon, SunIcon } from "../ui/icons";

const WORKSPACES = [1, 2, 3];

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
  const { theme, toggleTheme } = useTheme();

  return (
    <header className="topbar">
      <div className="topbar-row">
        <Button variant="ghost" size="sm" className="sidebar-toggle icon-button" onClick={onToggleSidebar} aria-label="Toggle menu">
          <MenuIcon size={18} />
        </Button>
        <div className="topbar-title">
          <p className="topbar-eyebrow">AI Expense Intelligence Copilot</p>
          <h2>Financial Intelligence Workspace</h2>
        </div>
      </div>

      <div className="topbar-controls">
        <Select
          id="workspace"
          label="Workspace"
          value={userId}
          onChange={(event) => onUserIdChange(Number(event.target.value || 1))}
        >
          {WORKSPACES.map((id) => (
            <option value={id} key={id}>
              Demo Workspace {id}
            </option>
          ))}
        </Select>
        <Input id="start-date" label="From" type="date" value={startDate} onChange={(event) => onStartDateChange(event.target.value)} />
        <Input id="end-date" label="To" type="date" value={endDate} onChange={(event) => onEndDateChange(event.target.value)} />
        <Button
          variant="ghost"
          size="sm"
          className="icon-button theme-toggle"
          onClick={toggleTheme}
          aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
          title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
        >
          {theme === "dark" ? <SunIcon size={18} /> : <MoonIcon size={18} />}
        </Button>
        <Button onClick={onQuickUpload}>Quick Upload</Button>
      </div>
    </header>
  );
}
