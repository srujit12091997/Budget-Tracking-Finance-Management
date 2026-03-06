import { classNames } from "../../lib/format";

export default function LoadingSkeleton({ rows = 3, compact = false, className = "" }) {
  return (
    <div className={classNames("skeleton-group", compact && "is-compact", className)}>
      {Array.from({ length: rows }).map((_, idx) => (
        <div className="skeleton-line" key={idx} />
      ))}
    </div>
  );
}
