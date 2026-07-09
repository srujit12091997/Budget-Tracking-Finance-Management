import { classNames } from "../../lib/format";
import { NAV_ICONS } from "../ui/icons";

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
        {items.map((item) => {
          const Icon = NAV_ICONS[item.key];
          return (
            <button
              type="button"
              key={item.key}
              className={classNames("sidebar-link", activeKey === item.key && "is-active")}
              onClick={() => onChange(item.key)}
            >
              <span className="sidebar-link-icon" aria-hidden="true">
                {Icon ? <Icon size={18} /> : item.icon}
              </span>
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>
    </aside>
  );
}
