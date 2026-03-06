import { classNames } from "../../lib/format";

export default function PageHeader({ title, subtitle, actions, className = "" }) {
  return (
    <div className={classNames("page-header", className)}>
      <div>
        <h1 className="page-title">{title}</h1>
        {subtitle ? <p className="page-subtitle">{subtitle}</p> : null}
      </div>
      {actions ? <div className="page-actions">{actions}</div> : null}
    </div>
  );
}
