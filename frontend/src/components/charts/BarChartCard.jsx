import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatCurrency } from "../../lib/format";
import { useChartTheme } from "../../lib/theme";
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

export default function BarChartCard({ title, subtitle, items = [], xKey = "x", yKey = "y", color }) {
  const chart = useChartTheme();
  const barColor = color || chart.palette[1];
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
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={chart.grid} />
              <XAxis dataKey={xKey} stroke={chart.axis} tickLine={false} axisLine={false} />
              <YAxis
                stroke={chart.axis}
                tickLine={false}
                axisLine={false}
                tickFormatter={formatCurrencyAxis}
              />
              <Tooltip content={<BarTooltip />} cursor={{ fill: chart.dark ? "rgba(255,255,255,0.05)" : "rgba(15,23,42,0.04)" }} />
              <Bar dataKey={yKey} fill={barColor} radius={[8, 8, 0, 0]} isAnimationActive={chart.animate} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </ChartCard>
  );
}
