import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { BrainCircuit, Upload, Download } from "lucide-react";
import { api } from "../services/api";

const defaults = {
  customer_id: "", Partner: "No", Dependents: "No", tenure: 12, PhoneService: "Yes",
  MultipleLines: "No", InternetService: "DSL", OnlineSecurity: "No", OnlineBackup: "No",
  DeviceProtection: "No", TechSupport: "No", StreamingTV: "No", StreamingMovies: "No",
  Contract: "Month-to-month", PaperlessBilling: "Yes", PaymentMethod: "Electronic check",
  MonthlyCharges: 70, TotalCharges: 840,
};

export default function Predictions() {
  const { register, handleSubmit } = useForm({ defaultValues: defaults });
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [batch, setBatch] = useState(null);
  const [file, setFile] = useState(null);
  const loadHistory = () => api.get("/api/predictions", { params: { page_size: 20 } }).then(({ data }) => setHistory(data.items));
  useEffect(() => { loadHistory(); }, []);
  const predict = async (values) => {
    const payload = {
      customer_id: values.customer_id || `MANUAL-${Date.now()}`,
      partner: values.Partner, dependents: values.Dependents, tenure: Number(values.tenure),
      phone_service: values.PhoneService, multiple_lines: values.MultipleLines,
      internet_service: values.InternetService, online_security: values.OnlineSecurity,
      online_backup: values.OnlineBackup, device_protection: values.DeviceProtection,
      tech_support: values.TechSupport, streaming_tv: values.StreamingTV,
      streaming_movies: values.StreamingMovies, contract: values.Contract,
      paperless_billing: values.PaperlessBilling, payment_method: values.PaymentMethod,
      monthly_charges: Number(values.MonthlyCharges), total_charges: Number(values.TotalCharges),
      historical_churn: null,
    };
    try {
      const { data } = await api.post("/api/predictions/single", payload);
      setResult(data); loadHistory();
    } catch (error) { alert(error.response?.data?.detail || "Prediction failed"); }
  };
  const upload = async () => {
    if (!file) return;
    const form = new FormData(); form.append("file", file);
    try {
      const { data } = await api.post("/api/predictions/batch", form, { headers: { "Content-Type": "multipart/form-data" } });
      setBatch(data); loadHistory();
    } catch (error) { alert(error.response?.data?.detail || "Batch prediction failed"); }
  };
  return (
    <div className="prediction-layout">
      <section className="card prediction-form-card">
        <div className="card-heading"><div><h3><BrainCircuit size={18} /> Individual prediction</h3><p>Historical-pattern classification, not a future forecast</p></div></div>
        <form onSubmit={handleSubmit(predict)} className="form-grid prediction-grid">
          <label>Customer ID<input {...register("customer_id")} placeholder="Optional" /></label>
          <label>Partner<select {...register("Partner")}><option>No</option><option>Yes</option></select></label>
          <label>Dependents<select {...register("Dependents")}><option>No</option><option>Yes</option></select></label>
          <label>Tenure (months)<input type="number" {...register("tenure")} /></label>
          <label>Phone Service<select {...register("PhoneService")}><option>Yes</option><option>No</option></select></label>
          <label>Multiple Lines<select {...register("MultipleLines")}><option>No</option><option>Yes</option><option>No phone service</option></select></label>
          <label>Internet Service<select {...register("InternetService")}><option>DSL</option><option>Fiber optic</option><option>No</option></select></label>
          <label>Contract<select {...register("Contract")}><option>Month-to-month</option><option>One year</option><option>Two year</option></select></label>
          <label>Payment Method<select {...register("PaymentMethod")}><option>Electronic check</option><option>Mailed check</option><option>Bank transfer (automatic)</option><option>Credit card (automatic)</option></select></label>
          <label>Online Security<select {...register("OnlineSecurity")}><option>No</option><option>Yes</option><option>No internet service</option></select></label>
          <label>Online Backup<select {...register("OnlineBackup")}><option>No</option><option>Yes</option><option>No internet service</option></select></label>
          <label>Device Protection<select {...register("DeviceProtection")}><option>No</option><option>Yes</option><option>No internet service</option></select></label>
          <label>Streaming TV<select {...register("StreamingTV")}><option>No</option><option>Yes</option><option>No internet service</option></select></label>
          <label>Streaming Movies<select {...register("StreamingMovies")}><option>No</option><option>Yes</option><option>No internet service</option></select></label>
          <label>Paperless Billing<select {...register("PaperlessBilling")}><option>Yes</option><option>No</option></select></label>
          <label>Monthly Charges<input type="number" step="0.01" {...register("MonthlyCharges")} /></label>
          <label>Total Charges<input type="number" step="0.01" {...register("TotalCharges")} /></label>
          <label>Tech Support<select {...register("TechSupport")}><option>No</option><option>Yes</option><option>No internet service</option></select></label>
          <button className="primary-button prediction-submit" type="submit">Generate prediction</button>
        </form>
        {result && <div className={`prediction-result risk-${result.risk_category.toLowerCase()}`}>
          <div><span>Churn probability</span><strong>{(result.probability * 100).toFixed(1)}%</strong></div>
          <div className="probability-track"><span style={{ width: `${result.probability * 100}%` }} /></div>
          <div className="prediction-meta"><span className="status">{result.risk_category} risk</span><small>{result.model_version}</small></div>
          {result.retention_suggestions.map((item) => <p key={item}>• {item}</p>)}
        </div>}
      </section>
      <aside>
        <section className="card upload-card">
          <h3><Upload size={18} /> Batch prediction</h3><p>CSV only, maximum 5 MB. Churn is not required.</p>
          <input type="file" accept=".csv,text/csv" onChange={(e) => setFile(e.target.files[0])} />
          <button className="secondary-button" onClick={upload} disabled={!file}>Process CSV</button>
          {batch && <div className="batch-result"><strong>{batch.processed} predictions created</strong>{batch.errors.length > 0 && <span>{batch.errors.length} row errors</span>}
            <button className="text-button" onClick={() => { const blob = new Blob([batch.download_csv], { type: "text/csv" }); const url = URL.createObjectURL(blob); const a = document.createElement("a"); a.href=url; a.download="churnshield_predictions.csv"; a.click(); URL.revokeObjectURL(url); }}><Download size={15} /> Download CSV</button></div>}
        </section>
        <section className="card history-card">
          <h3>Recent predictions</h3>
          {history.map((item) => <div className="history-row" key={item.id}><div><strong>{item.customer_id}</strong><small>{item.model_version}</small></div><span className={`risk-pill ${item.risk_category.toLowerCase()}`}>{item.risk_category}</span></div>)}
          {history.length === 0 && <div className="empty-state">No predictions yet.</div>}
        </section>
      </aside>
    </div>
  );
}
