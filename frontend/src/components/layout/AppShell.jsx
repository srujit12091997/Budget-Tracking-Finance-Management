import { classNames } from "../../lib/format";
import Sidebar from "./Sidebar";
import TopBar from "./TopBar";

export default function AppShell({
  navItems,
  activeNav,
  onNavChange,
  sidebarOpen,
  onCloseSidebar,
  topBarProps,
  children,
}) {
  return (
    <div className="app-shell">
      <div className={classNames("sidebar-overlay", sidebarOpen && "is-open")} onClick={onCloseSidebar} aria-hidden={!sidebarOpen} />
      <div className={classNames("app-shell-sidebar", sidebarOpen && "is-open")}>
        <Sidebar items={navItems} activeKey={activeNav} onChange={(key) => {
          onNavChange(key);
          onCloseSidebar();
        }} />
      </div>
      <div className="app-shell-main">
        <TopBar {...topBarProps} />
        <main className="app-content">
          <div className="app-container">{children}</div>
        </main>
      </div>
    </div>
  );
}
