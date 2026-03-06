import { classNames } from "../../lib/format";

export default function Badge({ children, tone = "neutral", className = "" }) {
  return <span className={classNames("ui-badge", `ui-badge-${tone}`, className)}>{children}</span>;
}
