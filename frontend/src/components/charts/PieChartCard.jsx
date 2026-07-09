import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { formatCurrency, toNumber } from "../../lib/format";
import { useChartTheme } from "../../lib/theme";
import ChartCard from "../ui/ChartCard";
import EmptyState from "../ui/EmptyState";

function PieTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const point = payload[0]?.payload;
  return (
    <div className="chart-tooltip">
      <p>{point?.label}</p>
      <strong>{formatCurrency(point?.value)}</strong>
    </div>
  );
}

export default function PieChartCard({
  title,
  subtitle,
  items = [],
  valueKey = "value",
  labelKey = "label",
}) {
  const { palette: PIE_COLORS, animate } = useChartTheme();
  const values = items.slice(0, 8).map((item) => ({
    label: item[labelKey] || "Uncategorized",
    value: toNumber(item[valueKey], 0),
  }));
  const total = values.reduce((acc, item) => acc + item.value, 0);

  return (
    <ChartCard title={title} subtitle={subtitle || `Total ${formatCurrency(total)}`}>
      {!values.length ? (
        <EmptyState title="No category spend yet" description="Upload transactions to generate this chart." />
      ) : (
        <div className="pie-chart-layout">
          <div className="pie-chart-canvas">
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={values}
                  dataKey="value"
                  nameKey="label"
                  innerRadius={70}
                  outerRadius={108}
                  paddingAngle={2}
                  isAnimationActive={animate}
                >
                  {values.map((entry, index) => (
                    <Cell key={`${entry.label}-${index}`} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip content={<PieTooltip />} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="pie-legend">
            {values.map((item, idx) => (
              <div className="legend-row" key={`${item.label}-${idx}`}>
                <span className="legend-swatch" style={{ backgroundColor: PIE_COLORS[idx % PIE_COLORS.length] }} />
                <span className="legend-label">{item.label}</span>
                <span className="legend-value">{formatCurrency(item.value)}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </ChartCard>
  );
}
