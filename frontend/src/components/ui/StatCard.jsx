import Card from "./Card";

export default function StatCard({ label, value, meta, tone = "default" }) {
  return (
    <Card className={`stat-card stat-card-${tone}`}>
      <p className="stat-label">{label}</p>
      <p className="stat-value">{value}</p>
      {meta ? <p className="stat-meta">{meta}</p> : null}
    </Card>
  );
}
