import { classNames } from "../../lib/format";

export default function Button({
  children,
  variant = "primary",
  size = "md",
  className = "",
  loading = false,
  type = "button",
  ...props
}) {
  return (
    <button
      type={type}
      className={classNames("ui-button", `ui-button-${variant}`, `ui-button-${size}`, loading && "is-loading", className)}
      disabled={props.disabled || loading}
      {...props}
    >
      {loading ? <span className="ui-button-spinner" aria-hidden="true" /> : null}
      <span>{children}</span>
    </button>
  );
}
