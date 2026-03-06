import { classNames } from "../../lib/format";

export default function Card({ title, subtitle, actions, className = "", children }) {
  return (
    <section className={classNames("ui-card", className)}>
      {title || subtitle || actions ? (
        <header className="ui-card-head">
          <div>
            {title ? <h3 className="ui-card-title">{title}</h3> : null}
            {subtitle ? <p className="ui-card-subtitle">{subtitle}</p> : null}
          </div>
          {actions ? <div className="ui-card-actions">{actions}</div> : null}
        </header>
      ) : null}
      <div className="ui-card-body">{children}</div>
    </section>
  );
}
