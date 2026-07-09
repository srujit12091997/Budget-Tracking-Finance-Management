import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatCurrency } from "../../lib/format";
import { useChartTheme } from "../../lib/theme";
import ChartCard from "../ui/ChartCard";
import EmptyState from "../ui/EmptyState";

function LineTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="chart-tooltip">
      <p>{label}</p>
      {payload.map((entry) => (
        <div className="chart-tooltip-row" key={entry.name}>
          <span>{entry.name}</span>
          <strong>{formatCurrency(entry.value)}</strong>
        </div>
      ))}
    </div>
  );
}

function formatCurrencyAxis(value) {
  const abs = Math.abs(Number(value) || 0);
  if (abs >= 1000000) return `$${(value / 1000000).toFixed(1)}M`;
  if (abs >= 1000) return `$${(value / 1000).toFixed(1)}K`;
  return `$${Number(value || 0).toFixed(0)}`;
}

export default function LineChartCard({
  title,
  subtitle,
  items = [],
  xKey = "x",
  lines = [{ key: "y", name: "Value", color: "#0f766e" }],
}) {
  const chart = useChartTheme();
  return (
    <ChartCard title={title} subtitle={subtitle}>
      {!items.length ? (
        <EmptyState title="No timeline data" description="Add data or widen your date window." />
      ) : (
        <div className="chart-height-md">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={items} margin={{ top: 8, right: 16, left: 4, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={chart.grid} />
              <XAxis dataKey={xKey} stroke={chart.axis} tickLine={false} axisLine={false} />
              <YAxis
                stroke={chart.axis}
                tickLine={false}
                axisLine={false}
                tickFormatter={formatCurrencyAxis}
              />
              <Tooltip content={<LineTooltip />} />
              <Legend />
              {lines.map((line) => (
                <Line
                  key={line.key}
                  type="monotone"
                  dataKey={line.key}
                  name={line.name || line.key}
                  stroke={line.color || "#0f766e"}
                  strokeWidth={2.4}
                  dot={false}
                  activeDot={{ r: 4 }}
                  isAnimationActive={chart.animate}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </ChartCard>
  );
}
