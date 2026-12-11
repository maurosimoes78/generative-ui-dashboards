import { useMemo, useState } from "react";
import type { TableBlock } from "../contract";
import { formatCell } from "../format";
import type { RendererProps } from "./registry";

type Row = TableBlock["rows"][number];
type SortState = { key: string; direction: 1 | -1 } | null;

export function filterRows(rows: Row[], query: string): Row[] {
  const needle = query.trim().toLowerCase();
  if (!needle) return rows;
  return rows.filter((row) =>
    Object.values(row).some((value) => String(value).toLowerCase().includes(needle)),
  );
}

export function sortRows(rows: Row[], sort: SortState): Row[] {
  if (!sort) return rows;
  return [...rows].sort((a, b) => {
    const left = a[sort.key] ?? "";
    const right = b[sort.key] ?? "";
    const order =
      typeof left === "number" && typeof right === "number"
        ? left - right
        : String(left).localeCompare(String(right));
    return order * sort.direction;
  });
}

export function TableRenderer({ block }: RendererProps<"table">) {
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState<SortState>(null);
  const rows = useMemo(() => sortRows(filterRows(block.rows, query), sort), [block.rows, query, sort]);

  const toggleSort = (key: string) =>
    setSort((current) =>
      current?.key === key ? { key, direction: current.direction === 1 ? -1 : 1 } : { key, direction: -1 },
    );

  return (
    <section className="card table-block" aria-label={block.title}>
      <div className="table-header">
        <h3>{block.title}</h3>
        {block.filterable && (
          <input
            type="search"
            placeholder="Filter rows…"
            aria-label={`Filter ${block.title}`}
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        )}
      </div>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              {block.columns.map((column) => (
                <th
                  key={column.key}
                  scope="col"
                  className={column.format ? "numeric" : undefined}
                  aria-sort={
                    sort?.key === column.key ? (sort.direction === 1 ? "ascending" : "descending") : "none"
                  }
                >
                  <button type="button" onClick={() => toggleSort(column.key)}>
                    {column.label}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, index) => (
              <tr key={index}>
                {block.columns.map((column) => (
                  <td key={column.key} className={column.format ? "numeric" : undefined}>
                    {formatCell(row[column.key], column.format)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        {rows.length === 0 && <p className="muted">No rows match “{query}”.</p>}
      </div>
    </section>
  );
}
