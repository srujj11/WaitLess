import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { getQueueAnalytics } from "../api/staffApi";
import { getQueue } from "../api/visitorApi";
import { useAuth } from "../auth/AuthContext";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { ErrorMessage } from "../components/ErrorMessage";
import {
  downloadAnalyticsCsv,
  formatHourLabel,
  mapDailyOutcomesData,
  mapDailyWaitData,
  mapHourlyChartData,
} from "../utils/analyticsData";

const RANGE_OPTIONS = [
  { label: "Today", days: 1 },
  { label: "3 days", days: 3 },
  { label: "7 days", days: 7 },
];

export function QueueAnalyticsPage() {
  const { queueId } = useParams();
  const { getAuthHeaders } = useAuth();
  const [days, setDays] = useState(7);
  const [queue, setQueue] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [qData, aData] = await Promise.all([
        getQueue(queueId),
        getQueueAnalytics(queueId, days, getAuthHeaders()),
      ]);
      setQueue(qData);
      setAnalytics(aData);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, [days, getAuthHeaders, queueId]);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  const hourlyData = mapHourlyChartData(analytics);
  const waitData = mapDailyWaitData(analytics);
  const outcomeData = mapDailyOutcomesData(analytics);
  const totals = analytics?.totals;
  const tokens = analytics?.tokens || [];
  const isDemoQueue = queue?.name?.includes("[DEMO DATA]");

  return (
    <div className="stack-md">
      <div className="row-between">
        <div>
          <p className="ui-hint" style={{ margin: 0 }}>
            {queue?.orgName || "Analytics"}
            {isDemoQueue ? " · SYNTHETIC DEMO DATA" : ""}
          </p>
          <h1 style={{ margin: 0 }}>{queue?.name || "Queue Analytics"}</h1>
        </div>
        <div className="row-between">
          <Button
            variant="secondary"
            disabled={loading || tokens.length === 0}
            onClick={() => downloadAnalyticsCsv(queueId, days, tokens)}
          >
            Download CSV
          </Button>
          <Link
            className="ui-btn ui-btn--secondary"
            to={`/staff/queues/${encodeURIComponent(queueId)}`}
          >
            Control panel
          </Link>
        </div>
      </div>

      <div className="row-between" role="group" aria-label="Date range">
        <span className="ui-hint">Showing last {days} {days === 1 ? "day" : "days"}</span>
        <div className="segmented-group">
          {RANGE_OPTIONS.map((opt) => (
            <Button
              key={opt.days}
              size="sm"
              variant={days === opt.days ? "primary" : "ghost"}
              aria-pressed={days === opt.days}
              onClick={() => setDays(opt.days)}
            >
              {opt.label}
            </Button>
          ))}
        </div>
      </div>

      {error && (
        <ErrorMessage
          title="Could not load analytics"
          message={error.message}
          onRetry={loadAnalytics}
        />
      )}

      {loading && (
        <div className="stats-grid" aria-busy="true" aria-label="Loading analytics">
          <Card><p className="ui-hint">Loading metrics...</p></Card>
          <Card><p className="ui-hint">Loading charts...</p></Card>
        </div>
      )}

      {!loading && analytics && totals?.total === 0 && (
        <Card className="stack-sm">
          <h2 style={{ margin: 0 }}>Not enough data yet</h2>
          <p className="ui-hint" style={{ margin: 0 }}>
            No tokens were issued in the last {days}{" "}
            {days === 1 ? "day" : "days"}. Try switching to a 7-day range or
            serving a few test tokens first.
          </p>
        </Card>
      )}

      {!loading && analytics && totals && totals.total > 0 && (
        <>
          <div className="stats-grid">
            <Card className="stat-box">
              <p className="stat-value">{totals.waitStats.avgMinutes} min</p>
              <p className="stat-label">Average wait</p>
            </Card>
            <Card className="stat-box">
              <p className="stat-value">{totals.waitStats.p90Minutes} min</p>
              <p className="stat-label">90th percentile wait (p90)</p>
            </Card>
            <Card className="stat-box">
              <p className="stat-value">{totals.serviceStats.avgMinutes} min</p>
              <p className="stat-label">Average service time</p>
            </Card>
            <Card className="stat-box">
              <p className="stat-value">{totals.noShowRate}%</p>
              <p className="stat-label">
                No-show rate ({totals.skipped} of {totals.total})
              </p>
            </Card>
          </div>

          <Card className="stack-sm">
            <h2 style={{ margin: 0 }}>Tokens per hour ({analytics.timezone})</h2>
            <p className="ui-hint" style={{ margin: 0 }}>
              {analytics.peakHours.length > 0
                ? `Peak hour(s): ${analytics.peakHours.map(formatHourLabel).join(", ")}`
                : "No peak hour yet"}
            </p>
            <div style={{ width: "100%", height: 260 }}>
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={hourlyData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="label" />
                  <YAxis
                    allowDecimals={false}
                    label={{ value: "Tokens", angle: -90, position: "insideLeft" }}
                  />
                  <Tooltip />
                  <Bar dataKey="count" name="Tokens" radius={[6, 6, 0, 0]}>
                    {hourlyData.map((entry) => (
                      <Cell
                        key={entry.hour}
                        fill={entry.isPeak ? "#0d9488" : "#64748b"}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
            <details>
              <summary className="ui-hint">Hourly table summary</summary>
              <table className="ui-table">
                <thead>
                  <tr>
                    <th>Hour</th>
                    <th>Tokens</th>
                  </tr>
                </thead>
                <tbody>
                  {hourlyData.map((row) => (
                    <tr key={row.hour}>
                      <td>{row.label}{row.isPeak ? " (Peak)" : ""}</td>
                      <td>{row.count}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </details>
          </Card>

          <Card className="stack-sm">
            <h2 style={{ margin: 0 }}>Wait time trend (minutes per day)</h2>
            <div style={{ width: "100%", height: 260 }}>
              <ResponsiveContainer width="100%" height={260}>
                <LineChart data={waitData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="shortDate" />
                  <YAxis
                    label={{
                      value: "Minutes",
                      angle: -90,
                      position: "insideLeft",
                    }}
                  />
                  <Tooltip />
                  <Legend />
                  <Line
                    type="monotone"
                    dataKey="avgWaitMinutes"
                    name="Average wait (min)"
                    stroke="#0f766e"
                    strokeWidth={2}
                  />
                  <Line
                    type="monotone"
                    dataKey="p90WaitMinutes"
                    name="p90 wait (min)"
                    stroke="#b45309"
                    strokeWidth={2}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
            <details>
              <summary className="ui-hint">Daily wait table summary</summary>
              <table className="ui-table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Avg wait (min)</th>
                    <th>p90 wait (min)</th>
                  </tr>
                </thead>
                <tbody>
                  {waitData.map((row) => (
                    <tr key={row.queueDate}>
                      <td>{row.queueDate}</td>
                      <td>{row.avgWaitMinutes}</td>
                      <td>{row.p90WaitMinutes}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </details>
          </Card>

          <Card className="stack-sm">
            <h2 style={{ margin: 0 }}>Daily token outcomes</h2>
            <div style={{ width: "100%", height: 260 }}>
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={outcomeData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="shortDate" />
                  <YAxis
                    allowDecimals={false}
                    label={{ value: "Tokens", angle: -90, position: "insideLeft" }}
                  />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="served" stackId="a" name="Served" fill="#15803d" />
                  <Bar dataKey="skipped" stackId="a" name="Skipped" fill="#b45309" />
                  <Bar
                    dataKey="cancelled"
                    stackId="a"
                    name="Cancelled"
                    fill="#be123c"
                    radius={[6, 6, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <details>
              <summary className="ui-hint">Daily outcomes table summary</summary>
              <table className="ui-table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Served</th>
                    <th>Skipped</th>
                    <th>Cancelled</th>
                  </tr>
                </thead>
                <tbody>
                  {outcomeData.map((row) => (
                    <tr key={row.queueDate}>
                      <td>{row.queueDate}</td>
                      <td>{row.served}</td>
                      <td>{row.skipped}</td>
                      <td>{row.cancelled}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </details>
          </Card>
        </>
      )}
    </div>
  );
}
