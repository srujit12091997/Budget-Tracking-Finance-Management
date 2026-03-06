import { classNames } from "../../lib/format";
import EmptyState from "./EmptyState";
import LoadingSkeleton from "./LoadingSkeleton";

function SortIcon({ active, direction }) {
  if (!active) return <span className="table-sort-icon">-</span>;
  return <span className="table-sort-icon">{direction === "asc" ? "Asc" : "Desc"}</span>;
}

export default function Table({
  columns,
  rows,
  rowKey = "id",
  emptyTitle = "No data",
  emptyDescription = "There are no records for this view.",
  loading = false,
  sort,
  onSort,
  onRowClick,
  rowClassName,
}) {
  const hasRows = Array.isArray(rows) && rows.length > 0;

  return (
    <div className="table-shell">
      <table className="ui-table">
        <thead>
          <tr>
            {columns.map((col) => {
              const sortable = Boolean(col.sortable && onSort);
              const active = sort?.key === col.key;
              return (
                <th key={col.key} className={classNames(col.align ? `align-${col.align}` : "")}>
                  {sortable ? (
                    <button
                      type="button"
                      className="table-sort-button"
                      onClick={() => onSort(col.key)}
                    >
                      <span>{col.label}</span>
                      <SortIcon active={active} direction={sort?.direction} />
                    </button>
                  ) : (
                    <span>{col.label}</span>
                  )}
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody>
          {loading ? (
            <tr>
              <td colSpan={columns.length}>
                <LoadingSkeleton rows={5} compact />
              </td>
            </tr>
          ) : null}

          {!loading && hasRows
            ? rows.map((row) => (
                <tr
                  key={typeof rowKey === "function" ? rowKey(row) : row[rowKey]}
                  className={classNames(onRowClick && "is-clickable", rowClassName?.(row))}
                  onClick={onRowClick ? () => onRowClick(row) : undefined}
                >
                  {columns.map((col) => (
                    <td key={`${col.key}-${typeof rowKey === "function" ? rowKey(row) : row[rowKey]}`} className={classNames(col.align ? `align-${col.align}` : "")}>
                      {col.render ? col.render(row) : row[col.key]}
                    </td>
                  ))}
                </tr>
              ))
            : null}
        </tbody>
      </table>
      {!loading && !hasRows ? <EmptyState title={emptyTitle} description={emptyDescription} /> : null}
    </div>
  );
}
