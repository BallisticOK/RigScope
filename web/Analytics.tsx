import { useEffect, useState, type ReactNode } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ErrorBar,
  Legend,
  Line,
  LineChart,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Trophy } from "lucide-react";

type Part = {
  name: string | null;
  specs: Record<string, number | string>;
  score: number | null;
};
type Build = {
  version: number;
  name: string;
  status: string;
  resolution: string;
  memory: string;
  created: string;
  typed: { cpu: string; gpu: string };
  cpu: Part;
  gpu: Part;
};
type Cell = {
  version: number;
  game: number;
  preset: string;
  resolution: string;
  kind: string;
  fps: number;
  low: number | null;
  high: number | null;
  low1: number | null;
};
type Comparison = {
  builds: Build[];
  games: { id: number; title: string }[];
  cells: Cell[];
};
type Snapshot = {
  id: number;
  pc: number;
  created: string;
  spec: { name: string; gpu: string; resolution: string };
};
type Logged = {
  id: number;
  game: number;
  version: number;
  fps: number;
  preset: string;
  kind: string;
  created: string;
};

// Order checked for colour-blind separation on the panel background.
const COLORS = ["#00a888", "#e76624", "#338ced", "#e24d8b"];
const PRESETS = ["Low", "Medium", "High", "Ultra"];
const SIZES = ["1280x720", "1920x1080", "2560x1440"];
const INK = "#a4afb2";
const RULE = "#293032";
const axis = { stroke: RULE, tick: { fill: INK, fontSize: 12 } };
const bubble = {
  contentStyle: {
    background: "#0d1113",
    border: "1px solid " + RULE,
    borderRadius: 8,
  },
  labelStyle: { color: "#eff3f3" },
  itemStyle: { color: "#eff3f3" },
  cursor: { fill: "#ffffff0a", stroke: RULE },
};
const legend = (value: string) => <em className="legend">{value}</em>;

function Panel({
  title,
  note,
  children,
}: {
  title: string;
  note?: string;
  children: ReactNode;
}) {
  return (
    <section className="chart">
      <h2>{title}</h2>
      {note && <p>{note}</p>}
      {children}
    </section>
  );
}

export function Analytics({
  versions,
  current,
  games,
  results,
  request,
}: {
  versions: Snapshot[];
  current: number;
  games: { id: number; title: string }[];
  results: Logged[];
  request: (path: string) => Promise<Comparison>;
}) {
  const [picked, pick] = useState<number[]>(() => {
    // Start with the current build and the version it replaced, if there is one.
    const pc = versions.find((v) => v.id === current)?.pc;
    const older = versions.find((v) => v.pc === pc && v.id < current);
    return older ? [older.id, current] : [current];
  });
  const [data, set] = useState<Comparison>();
  const [error, warn] = useState("");
  const [preset, choosePreset] = useState("High");
  const [size, chooseSize] = useState("");
  const [game, chooseGame] = useState(0);
  useEffect(() => {
    let closed = false;
    warn("");
    request("compare?" + picked.map((v) => "version=" + v).join("&"))
      .then((d) => !closed && set(d))
      .catch((e) => !closed && warn(e.message));
    return () => {
      closed = true;
    };
  }, [picked]);

  const label = (v: Snapshot) => {
    const line = versions.filter((x) => x.pc === v.pc);
    return `${v.spec.name} V${line.length - line.indexOf(v)}`;
  };
  const named = new Map(versions.map((v) => [v.id, label(v)]));
  const toggle = (id: number) =>
    pick((old) =>
      old.includes(id)
        ? old.length > 1
          ? old.filter((x) => x !== id)
          : old
        : old.length < 4
          ? [...old, id]
          : old,
    );
  const color = (id: number) => COLORS[picked.indexOf(id) % COLORS.length];

  const builds = data?.builds.filter((b) => picked.includes(b.version)) ?? [];
  const sizes = [
    ...new Set([...SIZES, ...builds.map((b) => b.resolution)]),
  ].filter((r) => data?.cells.some((c) => c.resolution === r));
  const shownSize = sizes.includes(size)
    ? size
    : (builds.at(-1)?.resolution ?? "");
  const cells =
    data?.cells.filter(
      (c) => c.preset === preset && c.resolution === shownSize,
    ) ?? [];
  const cell = (g: number, v: number, p = preset, r = shownSize) =>
    data?.cells.find(
      (c) =>
        c.game === g && c.version === v && c.preset === p && c.resolution === r,
    );
  const row = (
    name: string,
    find: (v: number) => Cell | undefined,
  ): Record<string, unknown> => {
    const out: Record<string, unknown> = { name };
    for (const b of builds) {
      const c = find(b.version);
      if (!c) continue;
      out["v" + b.version] = c.fps;
      out["k" + b.version] = c.kind;
      if (c.low && c.high)
        out["e" + b.version] = [c.fps - c.low, c.high - c.fps];
    }
    return out;
  };
  const covered = (data?.games ?? []).filter((g) =>
    cells.some((c) => c.game === g.id),
  );
  const fps = covered.map((g) => row(g.title, (v) => cell(g.id, v)));
  const focus = data?.games.find((g) => g.id === game) ?? covered[0];
  const scaling = focus
    ? sizes.map((r) =>
        row(r.replace("x", "×"), (v) => cell(focus.id, v, preset, r)),
      )
    : [];
  const presets = focus
    ? PRESETS.map((p) => row(p, (v) => cell(focus.id, v, p)))
    : [];
  const filled = (rows: Record<string, unknown>[]) =>
    rows.filter((r) => Object.keys(r).length > 1);

  const base: Build | undefined = builds[0];
  // Average only games where every build has the same kind of evidence. Setting a
  // measurement against a modelled value would blur the hardware difference.
  const shared = covered.filter((g) => {
    const kind = base && cell(g.id, base.version)?.kind;
    return kind && builds.every((b) => cell(g.id, b.version)?.kind === kind);
  });
  const mean = (v: number) =>
    Math.exp(
      shared.reduce((sum, g) => sum + Math.log(cell(g.id, v)!.fps), 0) /
        shared.length,
    );
  const standing =
    builds.length > 1 && shared.length
      ? builds.map((b) => ({
          build: b,
          change: Math.round((mean(b.version) / mean(base!.version) - 1) * 100),
        }))
      : [];
  const top = Math.max(...standing.map((x) => x.change));
  const winners = standing.filter((x) => x.change === top);

  const measures: [string, (b: Build) => number | null | undefined][] = [
    ["CPU score", (b) => b.cpu.score],
    ["GPU score", (b) => b.gpu.score],
    ["VRAM", (b) => Number(b.gpu.specs.vram_mb) || null],
    ["Bandwidth", (b) => Number(b.gpu.specs.bandwidth_gbs) || null],
    ["Threads", (b) => Number(b.cpu.specs.threads) || null],
  ];
  const known = builds.filter((b) => measures.every(([, f]) => f(b)));
  const shape = measures.map(([name, f]) => {
    const best = Math.max(...known.map((b) => f(b)!));
    return Object.fromEntries([
      ["name", name],
      ...known.map((b) => ["v" + b.version, Math.round((f(b)! / best) * 100)]),
    ]);
  });

  const lows = cells
    .filter((c) => c.low1)
    .map((c) => ({
      name: `${data!.games.find((g) => g.id === c.game)?.title} · ${named.get(c.version)}`,
      average: c.fps,
      low: c.low1,
    }));

  const pc = versions.find((v) => v.id === current)?.pc;
  const line = new Set(versions.filter((v) => v.pc === pc).map((v) => v.id));
  const logged = results.filter((r) => line.has(r.version));
  const often = [...new Set(logged.map((r) => r.game))]
    .map((g) => ({ g, n: logged.filter((r) => r.game === g).length }))
    .sort((a, b) => b.n - a.n)
    .slice(0, 4)
    .map((x) => x.g);
  const history = [...logged].reverse().map((r) => ({
    name: `${r.created.slice(0, 10)} · ${named.get(r.version)?.split(" ").at(-1)}`,
    ["v" + r.game]: r.fps,
    detail: `${r.preset} · ${r.kind}`,
  }));

  const tip = (
    value: unknown,
    _: unknown,
    item: { dataKey?: unknown; payload?: Record<string, unknown> },
  ) => {
    const id = String(item.dataKey).slice(1);
    const error = item.payload?.["e" + id] as number[] | undefined;
    const kind = item.payload?.["k" + id];
    const range = error
      ? ` (${Number(value) - error[0]}–${Number(value) + error[1]})`
      : "";
    return [
      `${value} FPS${range}${kind ? " · " + kind : ""}`,
      named.get(Number(id)),
    ] as [string, string];
  };
  const bars = (
    rows: Record<string, unknown>[],
    height: number,
    name: string,
  ) => (
    <div className="scroll">
      <div role="img" aria-label={name} style={{ minWidth: rows.length * 92 }}>
        <ResponsiveContainer width="100%" height={height}>
          <BarChart data={rows} barGap={2} margin={{ left: -12, right: 8 }}>
            <CartesianGrid stroke={RULE} vertical={false} />
            <XAxis
              dataKey="name"
              {...axis}
              interval={0}
              tickFormatter={(t) => (t.length > 15 ? t.slice(0, 14) + "…" : t)}
            />
            <YAxis {...axis} />
            <Tooltip {...bubble} formatter={tip as never} />
            {builds.length > 1 && (
              <Legend formatter={legend} itemSorter={null} />
            )}
            {builds.map((b) => (
              <Bar
                key={b.version}
                dataKey={"v" + b.version}
                name={named.get(b.version)}
                fill={color(b.version)}
                radius={[4, 4, 0, 0]}
                maxBarSize={26}
                isAnimationActive={false}
              >
                <ErrorBar
                  dataKey={"e" + b.version}
                  stroke="#eff3f3"
                  strokeWidth={1}
                  width={3}
                  opacity={0.55}
                  isAnimationActive={false}
                />
              </Bar>
            ))}
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );

  return (
    <div className="analytics">
      <section>
        <h2>Compare builds</h2>
        <p>Choose up to four versions. The first one is the baseline.</p>
        <div className="filters">
          {versions.map((v) => (
            <button
              key={v.id}
              aria-pressed={picked.includes(v.id)}
              disabled={!picked.includes(v.id) && picked.length === 4}
              onClick={() => toggle(v.id)}
            >
              {picked.includes(v.id) && (
                <i className={"dot c" + picked.indexOf(v.id)} />
              )}
              {named.get(v.id)} · {v.spec.gpu}
            </button>
          ))}
        </div>
        <div className="forecastControls">
          <label>
            Game detail
            <select
              value={focus?.id ?? 0}
              onChange={(e) => chooseGame(Number(e.target.value))}
            >
              {!data?.games.length && <option value={0}>No data yet</option>}
              {data?.games.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.title}
                </option>
              ))}
            </select>
          </label>
          <label>
            Preset
            <select
              value={preset}
              onChange={(e) => choosePreset(e.target.value)}
            >
              {PRESETS.map((p) => (
                <option key={p}>{p}</option>
              ))}
            </select>
          </label>
          <label>
            Resolution
            <select
              value={shownSize}
              onChange={(e) => chooseSize(e.target.value)}
            >
              {!sizes.length && <option value={shownSize}>{shownSize}</option>}
              {sizes.map((r) => (
                <option key={r} value={r}>
                  {r.replace("x", "×")}
                </option>
              ))}
            </select>
          </label>
        </div>
      </section>
      {error && <p role="alert">{error}</p>}
      {!data && !error && <section className="skeleton" aria-label="Loading" />}

      {standing.length > 0 && (
        <div className="tiles">
          {standing.map(({ build: b, change }) => (
            <section key={b.version}>
              <small>
                <i className={"dot c" + picked.indexOf(b.version)} />
                {named.get(b.version)}
              </small>
              <strong>
                {b === base
                  ? "Baseline"
                  : (change > 0 ? "+" : change < 0 ? "−" : "±") +
                    Math.abs(change) +
                    "%"}
              </strong>
              <p>
                {winners.length === 1 && winners[0].build === b ? (
                  <>
                    <Trophy size={14} /> Strongest here
                  </>
                ) : (
                  `Average across ${shared.length} ${shared.length === 1 ? "game" : "games"} with the same kind of evidence`
                )}
              </p>
            </section>
          ))}
        </div>
      )}

      {data && (
        <Panel
          title="FPS by game"
          note={`${preset} at ${shownSize.replace("x", "×")}, native. Thin lines show the estimated range. Overlapping ranges mean the difference is uncertain.`}
        >
          {fps.length ? (
            <>
              {bars(
                fps.slice(0, 12),
                320,
                "FPS by game chart. A table follows.",
              )}
              <details>
                <summary>View as table</summary>
                <div className="scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>Game</th>
                        {builds.map((b) => (
                          <th key={b.version}>{named.get(b.version)}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {covered.map((g) => (
                        <tr key={g.id}>
                          <td>{g.title}</td>
                          {builds.map((b) => {
                            const c = cell(g.id, b.version);
                            return (
                              <td key={b.version}>
                                {c
                                  ? `${c.fps}${c.low ? ` (${c.low}–${c.high})` : ""} · ${c.kind}`
                                  : "Insufficient benchmark data"}
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </details>
            </>
          ) : (
            <p>
              Insufficient benchmark data for these builds and settings. Player
              reports cover hardware up to mid-2020 at 720p to 1440p. Request AI
              estimates on Overview or log a measurement to fill the gap.
            </p>
          )}
        </Panel>
      )}

      <div className="pair">
        {focus && filled(scaling).length > 1 && (
          <Panel title="Resolution scaling" note={`${focus.title} · ${preset}`}>
            <div
              role="img"
              aria-label={"Resolution scaling for " + focus.title}
            >
              <ResponsiveContainer width="100%" height={250}>
                <LineChart
                  data={filled(scaling)}
                  margin={{ left: -12, right: 16 }}
                >
                  <CartesianGrid stroke={RULE} vertical={false} />
                  <XAxis dataKey="name" {...axis} />
                  <YAxis {...axis} />
                  <Tooltip {...bubble} formatter={tip as never} />
                  {builds.length > 1 && (
                    <Legend formatter={legend} itemSorter={null} />
                  )}
                  {builds.map((b) => (
                    <Line
                      key={b.version}
                      dataKey={"v" + b.version}
                      name={named.get(b.version)}
                      stroke={color(b.version)}
                      strokeWidth={2}
                      dot={{ r: 4, fill: color(b.version) }}
                      isAnimationActive={false}
                    />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </div>
          </Panel>
        )}
        {focus && filled(presets).length > 1 && (
          <Panel
            title="Preset comparison"
            note={`${focus.title} · ${shownSize.replace("x", "×")}`}
          >
            {bars(filled(presets), 250, "FPS by preset for " + focus.title)}
          </Panel>
        )}
        {known.length > 0 && (
          <Panel
            title="Hardware shape"
            note="Each axis is relative to the best selected build."
          >
            <div
              role="img"
              aria-label="Hardware radar. The table below has the values."
            >
              <ResponsiveContainer width="100%" height={280}>
                <RadarChart data={shape} outerRadius="72%">
                  <PolarGrid stroke={RULE} />
                  <PolarAngleAxis
                    dataKey="name"
                    tick={{ fill: INK, fontSize: 12 }}
                  />
                  <PolarRadiusAxis
                    domain={[0, 100]}
                    tick={false}
                    axisLine={false}
                  />
                  <Tooltip {...bubble} formatter={(v) => v + "%"} />
                  {known.length > 1 && (
                    <Legend formatter={legend} itemSorter={null} />
                  )}
                  {known.map((b) => (
                    <Radar
                      key={b.version}
                      dataKey={"v" + b.version}
                      name={named.get(b.version)}
                      stroke={color(b.version)}
                      strokeWidth={2}
                      fill={color(b.version)}
                      fillOpacity={0.1}
                      isAnimationActive={false}
                    />
                  ))}
                </RadarChart>
              </ResponsiveContainer>
            </div>
          </Panel>
        )}
        {lows.length > 0 && (
          <Panel
            title="Average and 1% low"
            note="Reviewed tests that report both."
          >
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={lows} barGap={2} margin={{ left: -12 }}>
                <CartesianGrid stroke={RULE} vertical={false} />
                <XAxis dataKey="name" {...axis} />
                <YAxis {...axis} />
                <Tooltip {...bubble} />
                <Legend formatter={legend} itemSorter={null} />
                <Bar
                  dataKey="average"
                  name="Average"
                  fill={COLORS[0]}
                  maxBarSize={26}
                  radius={[4, 4, 0, 0]}
                  isAnimationActive={false}
                />
                <Bar
                  dataKey="low"
                  name="1% low"
                  fill={COLORS[1]}
                  maxBarSize={26}
                  radius={[4, 4, 0, 0]}
                  isAnimationActive={false}
                />
              </BarChart>
            </ResponsiveContainer>
          </Panel>
        )}
      </div>

      {builds.length > 0 && (
        <Panel
          title="Hardware"
          note="Scores are relative FPS ceilings fitted to player reports. 100 equals an i7-6700 or RTX 2060. They are not synthetic benchmark results."
        >
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th />
                  {builds.map((b) => (
                    <th key={b.version}>{named.get(b.version)}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {(
                  [
                    ["CPU", (b) => b.typed.cpu],
                    ["CPU score", (b) => b.cpu.score],
                    [
                      "Cores / threads",
                      (b) =>
                        b.cpu.specs.cores &&
                        `${b.cpu.specs.cores} / ${b.cpu.specs.threads}`,
                    ],
                    [
                      "Boost clock",
                      (b) =>
                        b.cpu.specs.boost_mhz && `${b.cpu.specs.boost_mhz} MHz`,
                    ],
                    ["GPU", (b) => b.typed.gpu],
                    ["GPU score", (b) => b.gpu.score],
                    [
                      "VRAM",
                      (b) =>
                        b.gpu.specs.vram_mb &&
                        `${Math.round(Number(b.gpu.specs.vram_mb) / 100) / 10} GB ${b.gpu.specs.memory_type ?? ""}`,
                    ],
                    [
                      "GPU bandwidth",
                      (b) =>
                        b.gpu.specs.bandwidth_gbs &&
                        `${b.gpu.specs.bandwidth_gbs} GB/s`,
                    ],
                    ["Memory", (b) => b.memory],
                  ] as [string, (b: Build) => ReactNode][]
                ).map(([name, value]) => (
                  <tr key={name}>
                    <th>{name}</th>
                    {builds.map((b) => (
                      <td key={b.version}>{value(b) || "Not in catalogue"}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}

      {history.length > 1 && (
        <Panel
          title="Logged results over time"
          note="Your own records for this PC across upgrades. Presets can differ between points."
        >
          <div role="img" aria-label="Logged FPS over time">
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={history} margin={{ left: -12, right: 16 }}>
                <CartesianGrid stroke={RULE} vertical={false} />
                <XAxis dataKey="name" {...axis} />
                <YAxis {...axis} />
                <Tooltip
                  {...bubble}
                  formatter={
                    ((
                      v: number,
                      n: string,
                      i: { payload: { detail: string } },
                    ) => [`${v} FPS · ${i.payload.detail}`, n]) as never
                  }
                />
                <Legend formatter={legend} itemSorter={null} />
                {often.map((g, i) => (
                  <Line
                    key={g}
                    dataKey={"v" + g}
                    name={games.find((x) => x.id === g)?.title}
                    stroke={COLORS[i]}
                    strokeWidth={2}
                    dot={{ r: 4, fill: COLORS[i] }}
                    connectNulls
                    isAnimationActive={false}
                  />
                ))}
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Panel>
      )}
    </div>
  );
}
