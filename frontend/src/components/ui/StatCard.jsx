import Card from "./Card";
import { useCountUp } from "../../lib/useCountUp";

export default function StatCard({ label, value, amount, format, meta, tone = "default" }) {
  const hasAmount = typeof amount === "number" && Number.isFinite(amount);
  const animated = useCountUp(hasAmount ? amount : 0);
  const display = hasAmount ? (format ? format(animated) : Math.round(animated)) : value;

  return (
    <Card className={`stat-card stat-card-${tone}`}>
      <p className="stat-label">{label}</p>
      <p className="stat-value">{display}</p>
      {meta ? <p className="stat-meta">{meta}</p> : null}
    </Card>
  );
}
