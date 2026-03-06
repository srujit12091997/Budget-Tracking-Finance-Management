import { classNames } from "../../lib/format";

export default function Select({ label, hint, className = "", id, children, ...props }) {
  return (
    <label className={classNames("ui-field", className)} htmlFor={id}>
      {label ? <span className="ui-field-label">{label}</span> : null}
      <select id={id} className="ui-select" {...props}>
        {children}
      </select>
      {hint ? <span className="ui-field-hint">{hint}</span> : null}
    </label>
  );
}
