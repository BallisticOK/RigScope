import { useEffect, useRef, useState } from "react";
import { Search as Glass } from "lucide-react";

export type Hit = {
  kind: "Game" | "PC" | "FPS" | "CPU" | "GPU" | "Member";
  title: string;
  note: string;
  id?: number;
  source?: string;
  fps?: [number, number];
  preset?: string;
  evidence?: string;
};
type Page = { items: Hit[]; total: number; pages: number };
type Choice = [value: string, label: string];

const same = (...names: string[]) => names.map((n): Choice => [n, n]);
const lists: [string, string, Choice[]][] = [
  [
    "kind",
    "Show",
    [
      ["Game", "Games"],
      ["PC", "PCs"],
      ["FPS", "FPS records"],
      ["CPU", "CPUs"],
      ["GPU", "GPUs"],
    ],
  ],
  ["maker", "Manufacturer", same("Intel", "AMD", "NVIDIA")],
  [
    "memory",
    "RAM",
    [8, 16, 32, 64].map((n): Choice => [String(n), `${n} GB or more`]),
  ],
  [
    "height",
    "Resolution",
    [720, 1080, 1440, 2160].map((n): Choice => [String(n), `${n}p`]),
  ],
  ["preset", "Preset", same("Low", "Medium", "High", "Ultra")],
  [
    "evidence",
    "Evidence",
    same("Reviewed test", "Logged result", "AI estimate", "Needs rechecking"),
  ],
];
const boxes: [string, string, string][] = [
  ["cpu", "CPU model", "text"],
  ["gpu", "GPU model", "text"],
  ["platform", "Platform", "text"],
  ["low", "FPS from", "number"],
  ["high", "FPS to", "number"],
  ["since", "Released from", "number"],
  ["until", "Released to", "number"],
];
const orders: Choice[] = [
  ["relevance", "Best match"],
  ["name", "Name"],
  ["fastest", "Highest FPS"],
  ["slowest", "Lowest FPS"],
  ["newest", "Newest"],
];

export function SearchPage({
  start = "",
  admin,
  request,
  openHit,
}: {
  start?: string;
  admin: boolean;
  request: (path: string) => Promise<Page>;
  openHit: (hit: Hit) => void;
}) {
  const [filters, set] = useState<Record<string, string>>(
    start ? { q: start } : {},
  );
  const [page, turn] = useState(1);
  const [found, show] = useState<Page>();
  const [notice, tell] = useState("");
  const field = useRef<HTMLInputElement>(null);
  const { sort, ...rest } = filters;
  const active = Object.values(rest).some((v) => v.trim());

  useEffect(() => field.current?.focus(), []);
  useEffect(() => {
    if (!active) {
      show(undefined);
      tell("");
      return;
    }
    let closed = false;
    const timer = window.setTimeout(() => {
      const used = Object.entries(filters).filter(([, v]) => v.trim());
      const query = new URLSearchParams([...used, ["page", String(page)]]);
      request("search?" + query)
        .then((r) => {
          if (closed) return;
          show(r);
          tell("");
        })
        .catch((e: Error) => !closed && tell(e.message));
    }, 250);
    return () => {
      closed = true;
      window.clearTimeout(timer);
    };
  }, [filters, page]);

  const change = (name: string, value: string) => {
    turn(1);
    set((old) => ({ ...old, [name]: value }));
  };
  const select = (
    name: string,
    label: string,
    choices: Choice[],
    any = "Any",
  ) => (
    <label key={name}>
      {label}
      <select
        value={filters[name] ?? ""}
        onChange={(e) => change(name, e.target.value)}
      >
        {any && <option value="">{any}</option>}
        {choices.map(([value, text]) => (
          <option key={value} value={value}>
            {text}
          </option>
        ))}
      </select>
    </label>
  );
  return (
    <section>
      <label className="search">
        <Glass size={17} />
        <input
          ref={field}
          aria-label="Search everything"
          placeholder="Games, PCs, parts or FPS records"
          maxLength={80}
          value={filters.q ?? ""}
          onChange={(e) => change("q", e.target.value)}
        />
      </label>
      <details>
        <summary>Filters</summary>
        <div className="searchFilters">
          {lists.map(([name, label, choices]) =>
            select(
              name,
              label,
              name === "kind" && admin
                ? [...choices, ["Member", "Members"]]
                : choices,
            ),
          )}
          {boxes.map(([name, label, type]) => (
            <label key={name}>
              {label}
              <input
                type={type}
                maxLength={80}
                value={filters[name] ?? ""}
                onChange={(e) => change(name, e.target.value)}
              />
            </label>
          ))}
        </div>
        {active && (
          <button
            onClick={() => {
              turn(1);
              set({});
            }}
          >
            Clear search
          </button>
        )}
      </details>
      {notice && <p role="alert">{notice}</p>}
      {found && (
        <>
          <div className="row">
            <p role="status">
              {found.total} {found.total === 1 ? "match" : "matches"}
            </p>
            {select("sort", "Sort by", orders, "")}
          </div>
          {found.items.map((hit, i) => (
            <div className="line row" key={i}>
              <div className="gameInfo">
                <strong>{hit.title}</strong>
                <small>
                  {[
                    hit.kind === "FPS" ? hit.evidence : hit.kind,
                    hit.preset,
                    hit.note,
                  ]
                    .filter(Boolean)
                    .join(" · ")}
                </small>
              </div>
              {hit.fps && (
                <strong>
                  {hit.fps[0] === hit.fps[1] ? hit.fps[0] : hit.fps.join("–")}{" "}
                  FPS
                </strong>
              )}
              {hit.source ? (
                <a
                  className="button"
                  href={hit.source}
                  target="_blank"
                  rel="noreferrer"
                >
                  Source
                </a>
              ) : hit.kind === "CPU" || hit.kind === "GPU" ? (
                <button
                  onClick={() => {
                    turn(1);
                    set({ kind: "FPS", [hit.kind.toLowerCase()]: hit.title });
                  }}
                >
                  FPS records
                </button>
              ) : (
                hit.id && (
                  <button onClick={() => openHit(hit)}>
                    Open<span className="hidden"> {hit.title}</span>
                  </button>
                )
              )}
            </div>
          ))}
          {found.pages > 1 && (
            <div className="filters">
              <button disabled={page <= 1} onClick={() => turn(page - 1)}>
                Previous
              </button>
              <span>
                Page {page} of {found.pages}
              </span>
              <button
                disabled={page >= found.pages}
                onClick={() => turn(page + 1)}
              >
                Next
              </button>
            </div>
          )}
        </>
      )}
    </section>
  );
}
