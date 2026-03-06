import { classNames } from "../../lib/format";

export default function Sidebar({ items, activeKey, onChange, collapsed = false }) {
  return (
    <aside className={classNames("app-sidebar", collapsed && "is-collapsed")}>
      <div className="sidebar-brand">
        <div className="brand-mark">AI</div>
        <div>
          <p className="brand-title">Expense Copilot</p>
          <p className="brand-subtitle">Intelligence Console</p>
        </div>
      </div>

      <nav className="sidebar-nav" aria-label="Primary">
        {items.map((item) => (
          <button
            type="button"
            key={item.key}
            className={classNames("sidebar-link", activeKey === item.key && "is-active")}
            onClick={() => onChange(item.key)}
          >
            <span className="sidebar-link-icon" aria-hidden="true">
              {item.icon}
            </span>
            <span>{item.label}</span>
          </button>
        ))}
      </nav>
    </aside>
  );
}
