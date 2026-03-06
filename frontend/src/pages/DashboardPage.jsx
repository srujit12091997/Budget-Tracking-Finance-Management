import { useEffect, useMemo, useState } from "react";
import { api } from "../api";
import BarChartCard from "../components/charts/BarChartCard";
import LineChartCard from "../components/charts/LineChartCard";
import PieChartCard from "../components/charts/PieChartCard";
import Button from "../components/ui/Button";
import Card from "../components/ui/Card";
import EmptyState from "../components/ui/EmptyState";
import Input from "../components/ui/Input";
import LoadingSkeleton from "../components/ui/LoadingSkeleton";
import PageHeader from "../components/ui/PageHeader";
import Select from "../components/ui/Select";
import StatCard from "../components/ui/StatCard";
import { formatCompactDate, formatCurrency, formatMonthLabel, formatPercent, toNumber } from "../lib/format";

const VISUALIZATION_OPTIONS = [
  { key: "category", label: "Category Spending (Pie)" },
  { key: "monthly_debits", label: "Monthly Debits (Bar)" },
  { key: "income_vs_expense", label: "Income vs Expense (Line)" },
  { key: "daily_trend", label: "Daily Trend (Line)" },
];

function buildTrendData(overview) {
  return (overview?.daily_trend || []).map((row) => ({
    x: formatCompactDate(row.date),
    debit: toNumber(row.total_debits, 0),
    credit: toNumber(row.total_credits, 0),
  }));
}

function buildIncomeExpenseData(overview) {
  return (overview?.income_vs_expense || []).map((row) => ({
    x: formatMonthLabel(row.month),
    credits: toNumber(row.total_credits, 0),
    debits: toNumber(row.total_debits, 0),
  }));
}

function buildMonthlyDebitBars(overview) {
  return (overview?.income_vs_expense || []).map((row) => ({
    x: formatMonthLabel(row.month),
    y: toNumber(row.total_debits, 0),
  }));
}

export default function DashboardPage({
  userId,
  startDate,
  endDate,
  onStartDateChange,
  onEndDateChange,
  refreshSignal,
  onViewTransactions,
  onSelectTransaction,
}) {
  const [overview, setOverview] = useState(null);
  const [largestTransactions, setLargestTransactions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [vizMode, setVizMode] = useState("category");

  useEffect(() => {
    let mounted = true;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const [dashboardData, txData] = await Promise.all([
          api.dashboardOverview({
            user_id: userId,
            start_date: startDate,
            end_date: endDate,
          }),
          api.listTransactions({
            user_id: userId,
            start_date: startDate,
            end_date: endDate,
            page: 1,
            page_size: 120,
          }),
        ]);
        if (!mounted) return;
        setOverview(dashboardData);
        const largest = (txData?.items || [])
          .slice()
          .sort((a, b) => toNumber(b.amount, 0) - toNumber(a.amount, 0))
          .slice(0, 6);
        setLargestTransactions(largest);
      } catch (err) {
        if (mounted) setError(err.message);
      } finally {
        if (mounted) setLoading(false);
      }
    }
    load();
    return () => {
      mounted = false;
    };
  }, [userId, startDate, endDate, refreshSignal]);

  const trendData = useMemo(() => buildTrendData(overview), [overview]);
  const incomeExpenseData = useMemo(() => buildIncomeExpenseData(overview), [overview]);
  const monthlyDebitBars = useMemo(() => buildMonthlyDebitBars(overview), [overview]);

  return (
    <div className="page-stack">
      <PageHeader
        title="Dashboard"
        subtitle="Track balances, inflows, outflows, and category-level spending with one analytics layer."
        actions={
          <div className="header-filter-group">
            <Input id="dash-start-date" label="From" type="date" value={startDate} onChange={(event) => onStartDateChange(event.target.value)} />
            <Input id="dash-end-date" label="To" type="date" value={endDate} onChange={(event) => onEndDateChange(event.target.value)} />
            <Select value={vizMode} onChange={(event) => setVizMode(event.target.value)} label="Visualization">
              {VISUALIZATION_OPTIONS.map((option) => (
                <option value={option.key} key={option.key}>
                  {option.label}
                </option>
              ))}
            </Select>
          </div>
        }
      />

      <div className="stats-grid">
        <StatCard
          label="Opening Balance"
          value={
            overview?.totals?.opening_balance == null
              ? "N/A"
              : formatCurrency(overview?.totals?.opening_balance)
          }
          meta={`Window starts ${overview?.period?.start_date || startDate}`}
        />
        <StatCard
          label="Total Credits"
          value={formatCurrency(overview?.totals?.total_credits || 0)}
          meta="Money in"
          tone="success"
        />
        <StatCard
          label="Total Debits"
          value={formatCurrency(overview?.totals?.total_debits || 0)}
          meta="Money out"
          tone="danger"
        />
        <StatCard
          label="Ending Balance"
          value={
            overview?.totals?.ending_balance == null ? "N/A" : formatCurrency(overview?.totals?.ending_balance)
          }
          meta={`Transactions: ${overview?.totals?.transaction_count || 0}`}
          tone="accent"
        />
      </div>

      {loading ? <Card><LoadingSkeleton rows={7} /></Card> : null}
      {error ? <Card className="status-card error">{error}</Card> : null}

      {!loading && !error ? (
        <>
          {vizMode === "category" ? (
            <PieChartCard
              title="Category Spending"
              subtitle="Spending composition in selected date range"
              items={(overview?.category_breakdown || []).map((row) => ({
                label: row.category,
                value: row.total,
              }))}
              labelKey="label"
              valueKey="value"
            />
          ) : null}

          {vizMode === "monthly_debits" ? (
            <BarChartCard
              title="Monthly Expense Trend"
              subtitle="Debit totals by month"
              items={monthlyDebitBars}
              xKey="x"
              yKey="y"
            />
          ) : null}

          {vizMode === "income_vs_expense" ? (
            <LineChartCard
              title="Income vs Expense"
              subtitle="Credits and debits over months"
              items={incomeExpenseData}
              xKey="x"
              lines={[
                { key: "credits", name: "Credits", color: "#0284c7" },
                { key: "debits", name: "Debits", color: "#dc2626" },
              ]}
            />
          ) : null}

          {vizMode === "daily_trend" ? (
            <LineChartCard
              title="Daily Cashflow Trend"
              subtitle="Credits and debits by date"
              items={trendData}
              xKey="x"
              lines={[
                { key: "debit", name: "Debits", color: "#dc2626" },
                { key: "credit", name: "Credits", color: "#0284c7" },
              ]}
            />
          ) : null}

          <div className="two-col-grid">
            <Card
              title="Top Categories"
              subtitle="Highest spending categories in current window"
              actions={
                <Button variant="secondary" size="sm" onClick={onViewTransactions}>
                  View Transactions
                </Button>
              }
            >
              {(overview?.category_breakdown || []).length ? (
                <div className="vertical-list">
                  {(overview?.category_breakdown || []).slice(0, 8).map((row) => (
                    <div className="list-row" key={row.category}>
                      <div>
                        <p className="list-title">{row.category}</p>
                        <p className="list-subtle">{row.tx_count} transactions</p>
                      </div>
                      <div className="list-numeric">
                        <strong>{formatCurrency(row.total)}</strong>
                        <span>{formatPercent(row.pct_of_debits, 1)}</span>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <EmptyState title="No category analytics yet" description="Upload a file to populate category totals." />
              )}
            </Card>

            <Card title="Largest Transactions" subtitle="Top amounts in the selected date range">
              {largestTransactions.length ? (
                <div className="vertical-list">
                  {largestTransactions.map((tx) => (
                    <button
                      type="button"
                      key={tx.id}
                      className="list-row action-row"
                      onClick={() => {
                        onSelectTransaction(tx);
                        onViewTransactions();
                      }}
                    >
                      <div>
                        <p className="list-title">{tx.description_raw || tx.merchant || "Transaction"}</p>
                        <p className="list-subtle">
                          {tx.txn_date} • {tx.category_name || "Other"}
                        </p>
                      </div>
                      <div className="list-numeric">
                        <strong>{formatCurrency(tx.amount)}</strong>
                        <span>{tx.direction}</span>
                      </div>
                    </button>
                  ))}
                </div>
              ) : (
                <EmptyState title="No transactions in this range" description="Try widening your date filter." />
              )}
            </Card>
          </div>
        </>
      ) : null}
    </div>
  );
}
