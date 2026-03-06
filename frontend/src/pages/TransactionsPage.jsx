import { useEffect, useMemo, useState } from "react";
import { api } from "../api";
import Badge from "../components/ui/Badge";
import Button from "../components/ui/Button";
import Card from "../components/ui/Card";
import Drawer from "../components/ui/Drawer";
import Input from "../components/ui/Input";
import PageHeader from "../components/ui/PageHeader";
import Select from "../components/ui/Select";
import Table from "../components/ui/Table";
import { useToast } from "../components/ui/ToastProvider";
import { formatCurrency } from "../lib/format";

function sortRows(rows, sort) {
  if (!Array.isArray(rows)) return [];
  const directionMultiplier = sort.direction === "asc" ? 1 : -1;
  return rows.slice().sort((a, b) => {
    const valueA = a[sort.key];
    const valueB = b[sort.key];
    if (valueA == null && valueB == null) return 0;
    if (valueA == null) return 1 * directionMultiplier;
    if (valueB == null) return -1 * directionMultiplier;
    if (typeof valueA === "number" || typeof valueB === "number") {
      return (Number(valueA) - Number(valueB)) * directionMultiplier;
    }
    return String(valueA).localeCompare(String(valueB)) * directionMultiplier;
  });
}

function toDisplayRow(tx) {
  return {
    ...tx,
    date: tx.txn_date,
    description: tx.description_raw || tx.merchant || "Transaction",
    category: tx.category_name || "Other",
    debit: tx.direction === "debit" ? Number(tx.amount || 0) : 0,
    credit: tx.direction === "credit" ? Number(tx.amount || 0) : 0,
    balance: tx.balance_after == null ? null : Number(tx.balance_after),
  };
}

export default function TransactionsPage({
  userId,
  startDate,
  endDate,
  onStartDateChange,
  onEndDateChange,
  refreshSignal,
  selectedTransaction,
  onSelectTransaction,
  onAskCopilot,
}) {
  const { pushToast } = useToast();
  const [items, setItems] = useState([]);
  const [categories, setCategories] = useState([]);
  const [total, setTotal] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [page, setPage] = useState(1);
  const [sort, setSort] = useState({ key: "date", direction: "desc" });
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [drawerTx, setDrawerTx] = useState(null);
  const [categoryDraft, setCategoryDraft] = useState("");
  const [savingCategory, setSavingCategory] = useState(false);

  const pageSize = 25;
  const maxPage = useMemo(() => Math.max(Math.ceil(total / pageSize), 1), [total]);

  async function loadTransactions() {
    setBusy(true);
    setError("");
    try {
      const data = await api.listTransactions({
        user_id: userId,
        start_date: startDate,
        end_date: endDate,
        page,
        page_size: pageSize,
        search,
        category,
      });
      setItems(data.items || []);
      setTotal(data.total || 0);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    let mounted = true;
    async function loadCategories() {
      try {
        const data = await api.listCategories({ user_id: userId });
        if (mounted) setCategories(data.items || []);
      } catch (err) {
        if (mounted) setError(err.message);
      }
    }
    loadCategories();
    return () => {
      mounted = false;
    };
  }, [userId, refreshSignal]);

  useEffect(() => {
    loadTransactions();
  }, [userId, startDate, endDate, page, search, category, refreshSignal]);

  useEffect(() => {
    if (!selectedTransaction) return;
    setDrawerTx(toDisplayRow(selectedTransaction));
    setCategoryDraft(selectedTransaction.category_name || "");
    setDrawerOpen(true);
  }, [selectedTransaction]);

  const rows = useMemo(() => sortRows(items.map(toDisplayRow), sort), [items, sort]);

  async function saveCategory() {
    if (!drawerTx || !categoryDraft) return;
    setSavingCategory(true);
    try {
      await api.patchTransaction(drawerTx.id, userId, { category_name: categoryDraft });
      pushToast({ title: "Transaction updated", message: "Category saved.", variant: "success" });
      await loadTransactions();
      setDrawerTx((prev) => (prev ? { ...prev, category: categoryDraft } : prev));
    } catch (err) {
      pushToast({ title: "Update failed", message: err.message, variant: "danger" });
    } finally {
      setSavingCategory(false);
    }
  }

  function handleSort(key) {
    setSort((prev) => {
      if (prev.key === key) {
        return { key, direction: prev.direction === "asc" ? "desc" : "asc" };
      }
      return { key, direction: "asc" };
    });
  }

  return (
    <div className="page-stack">
      <PageHeader
        title="Transactions"
        subtitle="Search, filter, and inspect transactions with row-level detail."
        actions={
          <div className="header-filter-group">
            <Input id="tx-start-date" label="From" type="date" value={startDate} onChange={(event) => onStartDateChange(event.target.value)} />
            <Input id="tx-end-date" label="To" type="date" value={endDate} onChange={(event) => onEndDateChange(event.target.value)} />
          </div>
        }
      />

      <Card>
        <div className="filters-grid">
          <Input
            id="tx-search"
            label="Search"
            value={search}
            placeholder="Description or merchant"
            onChange={(event) => {
              setPage(1);
              setSearch(event.target.value);
            }}
          />
          <Select
            id="tx-category"
            label="Category"
            value={category}
            onChange={(event) => {
              setPage(1);
              setCategory(event.target.value);
            }}
          >
            <option value="">All categories</option>
            {categories.map((item) => (
              <option value={item.name} key={item.id}>
                {item.name}
              </option>
            ))}
          </Select>
        </div>
      </Card>

      <Card
        title="Ledger"
        subtitle={busy ? "Loading transactions..." : `Showing ${rows.length} of ${total} records`}
        actions={
          <div className="pager">
            <Button variant="secondary" size="sm" disabled={page === 1} onClick={() => setPage((prev) => Math.max(1, prev - 1))}>
              Prev
            </Button>
            <Badge tone="neutral">
              Page {page} / {maxPage}
            </Badge>
            <Button
              variant="secondary"
              size="sm"
              disabled={page >= maxPage}
              onClick={() => setPage((prev) => Math.min(maxPage, prev + 1))}
            >
              Next
            </Button>
          </div>
        }
      >
        <Table
          columns={[
            { key: "date", label: "Date", sortable: true },
            { key: "description", label: "Description", sortable: true },
            { key: "category", label: "Category", sortable: true },
            {
              key: "debit",
              label: "Debit",
              sortable: true,
              align: "right",
              render: (row) => (row.debit ? formatCurrency(row.debit) : "-"),
            },
            {
              key: "credit",
              label: "Credit",
              sortable: true,
              align: "right",
              render: (row) => (row.credit ? formatCurrency(row.credit) : "-"),
            },
            {
              key: "balance",
              label: "Balance",
              sortable: true,
              align: "right",
              render: (row) => (row.balance == null ? "-" : formatCurrency(row.balance)),
            },
          ]}
          rows={rows}
          rowKey="id"
          loading={busy}
          sort={sort}
          onSort={handleSort}
          onRowClick={(row) => {
            setDrawerTx(row);
            setCategoryDraft(row.category);
            setDrawerOpen(true);
            onSelectTransaction?.(row);
          }}
          rowClassName={(row) => (selectedTransaction?.id === row.id ? "is-selected" : "")}
          emptyTitle="No transactions yet"
          emptyDescription="Upload a file to get started."
        />
      </Card>

      {error ? <Card className="status-card error">{error}</Card> : null}

      <Drawer
        open={drawerOpen}
        title={drawerTx ? `Transaction #${drawerTx.id}` : "Transaction detail"}
        onClose={() => setDrawerOpen(false)}
      >
        {drawerTx ? (
          <div className="drawer-stack">
            <div className="detail-grid">
              <div className="detail-item">
                <span>Date</span>
                <strong>{drawerTx.txn_date}</strong>
              </div>
              <div className="detail-item">
                <span>Direction</span>
                <strong>{drawerTx.direction}</strong>
              </div>
              <div className="detail-item">
                <span>Amount</span>
                <strong>{formatCurrency(drawerTx.amount)}</strong>
              </div>
              <div className="detail-item">
                <span>Balance</span>
                <strong>{drawerTx.balance_after == null ? "-" : formatCurrency(drawerTx.balance_after)}</strong>
              </div>
              <div className="detail-item">
                <span>Merchant</span>
                <strong>{drawerTx.merchant || "-"}</strong>
              </div>
              <div className="detail-item">
                <span>Description</span>
                <strong>{drawerTx.description_raw}</strong>
              </div>
            </div>

            <Select label="Category" value={categoryDraft} onChange={(event) => setCategoryDraft(event.target.value)}>
              <option value="">Select category</option>
              {categories.map((item) => (
                <option value={item.name} key={`drawer-${item.id}`}>
                  {item.name}
                </option>
              ))}
            </Select>

            <div className="drawer-actions">
              <Button onClick={saveCategory} loading={savingCategory}>
                Save Category
              </Button>
              <Button variant="secondary" onClick={onAskCopilot}>
                Ask Copilot About This
              </Button>
            </div>
          </div>
        ) : null}
      </Drawer>
    </div>
  );
}
