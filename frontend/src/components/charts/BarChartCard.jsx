import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatCurrency } from "../../lib/format";
import ChartCard from "../ui/ChartCard";
import EmptyState from "../ui/EmptyState";

function BarTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="chart-tooltip">
      <p>{label}</p>
      <strong>{formatCurrency(payload[0].value)}</strong>
    </div>
  );
}

export default function BarChartCard({ title, subtitle, items = [], xKey = "x", yKey = "y", color = "#0369a1" }) {
  function formatCurrencyAxis(value) {
    const abs = Math.abs(Number(value) || 0);
    if (abs >= 1000000) return `$${(value / 1000000).toFixed(1)}M`;
    if (abs >= 1000) return `$${(value / 1000).toFixed(1)}K`;
    return `$${Number(value || 0).toFixed(0)}`;
  }

  return (
    <ChartCard title={title} subtitle={subtitle}>
      {!items.length ? (
        <EmptyState title="No trend data available" description="Try changing your date range or upload more transactions." />
      ) : (
        <div className="chart-height-md">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={items}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
              <XAxis dataKey={xKey} stroke="#64748b" tickLine={false} axisLine={false} />
              <YAxis
                stroke="#64748b"
                tickLine={false}
                axisLine={false}
                tickFormatter={formatCurrencyAxis}
              />
              <Tooltip content={<BarTooltip />} />
              <Bar dataKey={yKey} fill={color} radius={[8, 8, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </ChartCard>
  );
}
