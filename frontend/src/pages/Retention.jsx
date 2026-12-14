import { useEffect, useState } from "react";
import { api } from "../services/api";

export default function Retention() {
  const [rows, setRows] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [error, setError] = useState("");
  useEffect(() => {
    Promise.all([api.get("/api/retention/high-risk"), api.get("/api/retention/recommendations")])
      .then(([a, b]) => { setRows(a.data); setRecommendations(b.data); })
      .catch((requestError) => setError(requestError.response?.data?.detail || "Unable to load retention recommendations."));
  }, []);
  const recommendationMap = Object.fromEntries(recommendations.map((item) => [item.customer_id, item.recommendations]));
  return (
    <div className="table-card">
      {error && <div className="error-banner" role="alert">{error}</div>}
      <div className="card-heading"><div><h3>High-risk customers</h3><p>Based on saved model predictions</p></div></div>
      <div className="table-scroll"><table>
        <thead><tr><th>Customer ID</th><th>Tenure</th><th>Contract</th><th>Monthly charges</th><th>Churn probability</th><th>Recommended action</th></tr></thead>
        <tbody>{rows.map((row) => <tr key={row.prediction_id}>
          <td><strong>{row.customer_id}</strong></td><td>{row.tenure ?? "—"} mo</td><td>{row.contract ?? "—"}</td>
          <td>${Number(row.monthly_charges || 0).toFixed(2)}</td>
          <td><span className="risk-pill high">{(row.probability * 100).toFixed(1)}%</span></td>
          <td>{recommendationMap[row.customer_id]?.join(" ") || "Review as an individual case."}</td>
        </tr>)}
        {rows.length === 0 && <tr><td className="empty-state" colSpan="6">No saved high-risk predictions. Generate a prediction first.</td></tr>}
        </tbody>
      </table></div>
    </div>
  );
}
