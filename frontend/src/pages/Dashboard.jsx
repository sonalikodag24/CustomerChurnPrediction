import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowUpRight,
  CircleDollarSign,
  Percent,
  RefreshCw,
  TriangleAlert,
  UserCheck,
  Users,
  UserX,
} from "lucide-react";
import {
  Bar,
  BarChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../services/api";

const COLORS = ["#5b64e8", "#cbd2e1"];
const countFormat = new Intl.NumberFormat(undefined, { maximumFractionDigits: 0 });
const currencyFormat = new Intl.NumberFormat(undefined, {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 0,
});

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [
        summary,
        contracts,
        payments,
        tenure,
        internet,
        revenueAtRisk,
      ] = await Promise.all([
        api.get("/api/dashboard/summary"),
        api.get("/api/dashboard/churn-by-contract"),
        api.get("/api/dashboard/churn-by-payment"),
        api.get("/api/dashboard/churn-by-tenure"),
        api.get("/api/dashboard/churn-by-internet-service"),
        api.get("/api/dashboard/revenue-at-risk"),
      ]);
      setData({
        summary: summary.data,
        contracts: contracts.data,
        payments: payments.data,
        tenure: tenure.data,
        internet: internet.data,
        revenueAtRisk: revenueAtRisk.data,
      });
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Dashboard data could not be loaded. Check the API connection and retry.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  if (loading && !data) {
    return <div className="page-loading"><span className="loading-spinner" /> Loading live dashboard data…</div>;
  }
  if (error && !data) {
    return (
      <div className="dashboard-error">
        <div className="error-banner" role="alert">{error}</div>
        <button className="secondary-button" type="button" onClick={load}><RefreshCw size={16} /> Retry</button>
      </div>
    );
  }
  if (!data) return null;

  const { summary, contracts, payments, tenure, internet, revenueAtRisk } = data;
  const distribution = [
    { name: "Historically churned", value: summary.historical_churned_customers },
    { name: "Historically retained", value: summary.retained_customers },
  ];
  const metrics = [
    { label: "Total customers", value: countFormat.format(summary.total_customers), icon: Users, tone: "blue", note: "Customer records in MySQL" },
    { label: "Historical churn rate", value: `${summary.historical_churn_rate.toFixed(2)}%`, icon: Percent, tone: "violet", note: "Among customers with known outcomes" },
    { label: "Historically churned", value: countFormat.format(summary.historical_churned_customers), icon: UserX, tone: "rose", note: "Known Churn = Yes" },
    { label: "Historically retained", value: countFormat.format(summary.retained_customers), icon: UserCheck, tone: "green", note: "Known Churn = No" },
    { label: "High-risk predictions", value: countFormat.format(summary.high_risk_customers), icon: TriangleAlert, tone: "amber", note: "Latest saved prediction per customer" },
    { label: "Revenue at risk", value: currencyFormat.format(revenueAtRisk.probability_weighted_monthly_revenue), icon: CircleDollarSign, tone: "blue", note: "Probability-weighted monthly charges" },
  ];

  return (
    <div className="dashboard-page">
      {error && <div className="error-banner" role="alert">{error}</div>}
      <div className="section-heading dashboard-heading">
        <div>
          <span className="eyebrow">EXECUTIVE OVERVIEW</span>
          <h2>Customer health at a glance</h2>
          <p>Historical outcomes and current model predictions are tracked separately.</p>
        </div>
        <button className="secondary-button dashboard-refresh" type="button" onClick={load} disabled={loading}>
          <RefreshCw size={16} className={loading ? "spin" : ""} /> Refresh data
        </button>
      </div>

      <section className="dashboard-kpis" aria-label="Business metrics">
        {metrics.map(({ label, value, icon: Icon, tone, note }) => (
          <article className={`metric-card ${tone}`} key={label}>
            <div className="metric-card-top"><span className="metric-icon"><Icon size={19} /></span><span className="metric-source">Live data</span></div>
            <span className="metric-label">{label}</span>
            <strong className="metric-value">{value}</strong>
            <small>{note}</small>
          </article>
        ))}
      </section>

      <div className="dashboard-section-title">
        <div><h3>Historical churn patterns</h3><p>Associations in recorded customer outcomes, not proof of cause or future behavior.</p></div>
        <Link className="text-link" to="/analytics">Explore analytics <ArrowUpRight size={15} /></Link>
      </div>

      <section className="dashboard-chart-grid">
        <ChartCard title="Churn distribution" subtitle="Known historical outcomes only">
          {distribution.some((item) => item.value > 0) ? (
            <div className="distribution-chart">
              <ResponsiveContainer width="100%" height={248}>
                <PieChart>
                  <Pie data={distribution} dataKey="value" nameKey="name" innerRadius={66} outerRadius={94} paddingAngle={3}>
                    {distribution.map((item, index) => <Cell key={item.name} fill={COLORS[index]} stroke="none" />)}
                  </Pie>
                  <Tooltip formatter={(value) => countFormat.format(value)} />
                </PieChart>
              </ResponsiveContainer>
              <div className="distribution-legend">
                {distribution.map((item, index) => (
                  <div key={item.name}><span style={{ backgroundColor: COLORS[index] }} /><span>{item.name}</span><strong>{countFormat.format(item.value)}</strong></div>
                ))}
              </div>
            </div>
          ) : <ChartEmpty />}
        </ChartCard>

        <ChartCard title="Churn by contract type" subtitle="Historical churn rate by contract">
          <RateBarChart data={contracts} category="contract" />
        </ChartCard>

        <ChartCard title="Churn by payment method" subtitle="Historical churn rate by payment method">
          <RateBarChart data={payments} category="payment_method" vertical />
        </ChartCard>

        <ChartCard title="Churn by customer tenure" subtitle="Historical churn rate by tenure segment">
          <RateBarChart data={tenure} category="tenure_group" />
        </ChartCard>

        <ChartCard title="Churn by internet service" subtitle="Historical churn rate by service type">
          <RateBarChart data={internet} category="internet_service" />
        </ChartCard>

        <ChartCard title="Customer segments" subtitle="Customer count across contract types">
          {contracts.length ? (
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={contracts} margin={{ top: 8, right: 12, left: 0, bottom: 8 }}>
                <XAxis dataKey="contract" tickLine={false} axisLine={false} />
                <YAxis tickLine={false} axisLine={false} tickFormatter={(value) => countFormat.format(value)} />
                <Tooltip formatter={(value) => countFormat.format(value)} />
                <Bar dataKey="customers" name="Customers" fill="#9b8af6" radius={[7, 7, 0, 0]} maxBarSize={54} />
              </BarChart>
            </ResponsiveContainer>
          ) : <ChartEmpty />}
        </ChartCard>
      </section>

      <p className="dashboard-footnote">
        Revenue at risk is the sum of monthly charges multiplied by the latest saved churn probability for linked high-risk customers. It is an estimate based on current model outputs, not realized or forecast revenue.
      </p>
    </div>
  );
}

function ChartCard({ title, subtitle, children }) {
  return (
    <section className="chart-card premium-chart-card">
      <div className="card-heading"><div><h3>{title}</h3><p>{subtitle}</p></div></div>
      {children}
    </section>
  );
}

function ChartEmpty() {
  return <div className="chart-empty">No historical data is available for this segment.</div>;
}

function RateBarChart({ data, category, vertical = false }) {
  if (!data?.length) return <ChartEmpty />;
  return (
    <ResponsiveContainer width="100%" height={250}>
      <BarChart
        data={data}
        layout={vertical ? "vertical" : "horizontal"}
        margin={vertical ? { top: 8, right: 16, left: 20, bottom: 8 } : { top: 8, right: 10, left: -12, bottom: 8 }}
      >
        {vertical ? (
          <>
            <XAxis type="number" domain={[0, 100]} tickFormatter={(value) => `${value}%`} tickLine={false} axisLine={false} />
            <YAxis type="category" dataKey={category} width={142} tickLine={false} axisLine={false} />
          </>
        ) : (
          <>
            <XAxis dataKey={category} tickLine={false} axisLine={false} />
            <YAxis domain={[0, 100]} tickFormatter={(value) => `${value}%`} tickLine={false} axisLine={false} />
          </>
        )}
        <Tooltip formatter={(value) => [`${Number(value).toFixed(1)}%`, "Historical churn rate"]} />
        <Bar dataKey="churn_rate" name="Historical churn rate" fill="#5b64e8" radius={vertical ? [0, 7, 7, 0] : [7, 7, 0, 0]} maxBarSize={38} />
      </BarChart>
    </ResponsiveContainer>
  );
}
