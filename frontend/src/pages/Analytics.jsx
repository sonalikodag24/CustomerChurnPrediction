import { useEffect, useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import { api } from "../services/api";

export default function Analytics() {
  const [charts, setCharts] = useState([]);
  const [error, setError] = useState("");
  useEffect(() => {
    const groups = [
      ["Contract", "churn-by-contract", "contract"],
      ["Payment method", "churn-by-payment", "payment_method"],
      ["Tenure", "churn-by-tenure", "tenure_group"],
      ["Internet service", "churn-by-internet-service", "internet_service"],
      ["Tech support", "churn-by-tech-support", "tech_support"],
      ["Online security", "churn-by-online-security", "online_security"],
      ["Monthly charges", "churn-by-monthly-charges", "charge_group"],
      ["Service combinations", "churn-by-service-combination", "service_combination"],
    ];
    Promise.all(groups.map(async ([title, endpoint, key]) => {
      const { data } = await api.get(`/api/dashboard/${endpoint}`);
      return { title, data, key };
    })).then(setCharts).catch((requestError) => {
      setError(requestError.response?.data?.detail || "Unable to load churn analytics.");
    });
  }, []);
  const contract = charts.find((item) => item.title === "Contract")?.data || [];
  const payment = charts.find((item) => item.title === "Payment method")?.data || [];
  return (
    <div>
      {error && <div className="error-banner" role="alert">{error}</div>}
      <div className="insight-banner">
        <strong>How to read this page</strong>
        <span>These charts describe associations in historical labels, not proof of causation or future forecasting.</span>
      </div>
      <div className="chart-grid">
        {charts.map((chart) => <Chart key={chart.title} title={`Churn by ${chart.title.toLowerCase()}`} data={chart.data} name={chart.key} />)}
      </div>
      {charts.length > 0 && (
        <div className="card table-card"><h3>Business questions</h3>
          <ol className="question-list">
            <li>Which contract group has the highest historical churn rate? <strong>{[...contract].sort((a,b) => b.churn_rate-a.churn_rate)[0]?.contract}</strong></li>
            <li>Which payment method is associated with the highest churn rate? <strong>{[...payment].sort((a,b) => b.churn_rate-a.churn_rate)[0]?.payment_method}</strong></li>
            <li>Use tenure, services, and charge segments together to identify retention opportunities; these are associations.</li>
          </ol>
        </div>
      )}
    </div>
  );
}

function Chart({ title, data, name }) {
  return (
    <section className="chart-card">
      <div className="card-heading"><div><h3>{title}</h3><p>Historical churn rate (%)</p></div></div>
      <div className="chart-wrap"><ResponsiveContainer width="100%" height={300}>
        <BarChart data={data}><XAxis dataKey={name} /><YAxis /><Tooltip /><Bar dataKey="churn_rate" fill="#3B82F6" radius={[6,6,0,0]} /></BarChart>
      </ResponsiveContainer></div>
    </section>
  );
}
