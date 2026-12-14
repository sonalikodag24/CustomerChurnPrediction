import { useAuth } from "../context/AuthContext";
import { useEffect, useState } from "react";
import { api } from "../services/api";
import { useOutletContext } from "react-router-dom";

export default function Settings() {
  const { user } = useAuth();
  const { requestLogout } = useOutletContext();
  const [model, setModel] = useState(null);
  const [thresholds, setThresholds] = useState({ low: 0.3, high: 0.6 });
  const [database, setDatabase] = useState("Checking…");
  const [message, setMessage] = useState("");
  useEffect(() => {
    Promise.all([
      api.get("/api/predictions/model-info"),
      api.get("/api/settings/risk-thresholds"),
      api.get("/api/health"),
    ]).then(([modelResponse, thresholdResponse, healthResponse]) => {
      setModel(modelResponse.data);
      setThresholds(thresholdResponse.data);
      const databaseType = healthResponse.data.database_type;
      const displayType = databaseType === "mysql" ? "MySQL" : databaseType;
      setDatabase(`${displayType} ${healthResponse.data.database}`);
    }).catch(() => setDatabase("Unavailable"));
  }, []);
  const saveThresholds = async (event) => {
    event.preventDefault();
    try {
      const { data } = await api.put("/api/settings/risk-thresholds", {
        low: Number(thresholds.low),
        high: Number(thresholds.high),
      });
      setThresholds(data);
      setMessage("Risk thresholds saved.");
    } catch (error) {
      setMessage(error.response?.data?.detail || "Unable to update risk thresholds.");
    }
  };
  return (
    <div className="settings-grid">
      <section className="card settings-card"><h3>User profile</h3><dl><dt>Name</dt><dd>{user?.full_name}</dd><dt>Email</dt><dd>{user?.email}</dd><dt>Role</dt><dd>{user?.role}</dd></dl></section>
      <section className="card settings-card"><h3>Model information</h3>{model ? <dl><dt>Version</dt><dd>{model.model_version}</dd><dt>Low risk</dt><dd>{model.risk_thresholds.low}</dd><dt>Medium risk</dt><dd>{model.risk_thresholds.medium}</dd><dt>High risk</dt><dd>{model.risk_thresholds.high}</dd></dl> : <p>Loading model information…</p>}
        {model?.limitations && <p className="limitation">{model.limitations}</p>}
      </section>
      <section className="card settings-card">
        <h3>Risk thresholds</h3>
        {user?.role === "admin" ? <form onSubmit={saveThresholds} className="threshold-form">
          <label>Low risk upper bound<input type="number" min="0" max="1" step="0.01" value={thresholds.low} onChange={(event) => setThresholds({ ...thresholds, low: event.target.value })} /></label>
          <label>High risk starts at<input type="number" min="0" max="1" step="0.01" value={thresholds.high} onChange={(event) => setThresholds({ ...thresholds, high: event.target.value })} /></label>
          <button className="primary-button">Save thresholds</button>
        </form> : <p>Only administrators can change risk thresholds.</p>}
        {message && <p role="status">{message}</p>}
      </section>
      <section className="card settings-card"><h3>Application</h3><dl><dt>Frontend</dt><dd>http://localhost:5173</dd><dt>API</dt><dd>http://127.0.0.1:8000</dd><dt>Database status</dt><dd>{database}</dd></dl></section>
      <section className="card settings-card">
        <h3>Account &amp; Security</h3>
        <p>End your current ChurnShield session on this device.</p>
        <button className="secondary-button" type="button" onClick={requestLogout}>Logout</button>
      </section>
    </div>
  );
}
