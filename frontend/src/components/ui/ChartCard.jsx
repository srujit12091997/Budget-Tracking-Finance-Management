import Card from "./Card";

export default function ChartCard({ title, subtitle, actions, children, className = "" }) {
  return (
    <Card title={title} subtitle={subtitle} actions={actions} className={`chart-card ${className}`.trim()}>
      <div className="chart-card-body">{children}</div>
    </Card>
  );
}
