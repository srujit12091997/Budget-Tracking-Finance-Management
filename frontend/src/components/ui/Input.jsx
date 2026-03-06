import { classNames } from "../../lib/format";

export default function Input({ label, hint, className = "", id, ...props }) {
  return (
    <label className={classNames("ui-field", className)} htmlFor={id}>
      {label ? <span className="ui-field-label">{label}</span> : null}
      <input id={id} className="ui-input" {...props} />
      {hint ? <span className="ui-field-hint">{hint}</span> : null}
    </label>
  );
}
