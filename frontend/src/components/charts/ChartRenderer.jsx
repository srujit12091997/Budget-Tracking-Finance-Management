import BarChartCard from "./BarChartCard";
import LineChartCard from "./LineChartCard";
import PieChartCard from "./PieChartCard";

export default function ChartRenderer({ chart }) {
  if (!chart || !Array.isArray(chart.series) || !chart.series.length) return null;
  const first = chart.series[0];

  if (chart.chart_type === "pie") {
    return (
      <PieChartCard
        title={chart.title || "Chart"}
        subtitle={`${chart.x_label || "Category"} vs ${chart.y_label || "Value"}`}
        items={(first.points || []).map((point) => ({ label: point.x, value: point.y }))}
        labelKey="label"
        valueKey="value"
      />
    );
  }
  if (chart.chart_type === "line") {
    const xValues = new Map();
    chart.series.forEach((series, index) => {
      (series.points || []).forEach((point) => {
        const existing = xValues.get(point.x) || { x: point.x };
        existing[`line_${index}`] = point.y;
        xValues.set(point.x, existing);
      });
    });
    return (
      <LineChartCard
        title={chart.title || "Trend"}
        subtitle={`${chart.x_label || "x"} vs ${chart.y_label || "y"}`}
        items={Array.from(xValues.values())}
        xKey="x"
        lines={chart.series.map((series, index) => ({
          key: `line_${index}`,
          name: series.name || `Series ${index + 1}`,
          color: index % 2 === 0 ? "#0f766e" : "#1d4ed8",
        }))}
      />
    );
  }
  return (
    <BarChartCard
      title={chart.title || "Chart"}
      subtitle={`${chart.x_label || "x"} vs ${chart.y_label || "y"}`}
      items={(first.points || []).map((point) => ({ x: point.x, y: point.y }))}
    />
  );
}
