import { Download } from "lucide-react";
import { useState } from "react";
import { api } from "../services/api";

export default function Reports() {
  const [error, setError] = useState("");
  const download = async (type) => {
    try {
      const response = await api.get(`/api/reports/export/${type}`, { params: { format: "csv" }, responseType: "blob" });
      const url = URL.createObjectURL(response.data);
      const link = document.createElement("a");
      link.href = url; link.download = `${type}.csv`; link.click();
      URL.revokeObjectURL(url);
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Unable to download this report.");
    }
  };
  const downloadExcel = async (type) => {
    try {
      const response = await api.get(`/api/reports/export/${type}`, { params: { format: "xlsx" }, responseType: "blob" });
      const url = URL.createObjectURL(response.data);
      const link = document.createElement("a");
      link.href = url; link.download = `${type}.xlsx`; link.click();
      URL.revokeObjectURL(url);
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Unable to download this Excel report.");
    }
  };
  return (
    <div>
    {error && <div className="error-banner" role="alert">{error}</div>}
    <div className="report-grid">
      {[
        ["customers", "Customer records", "Export customer profiles and historical labels"],
        ["predictions", "Prediction history", "Export saved probabilities and risk categories"],
        ["campaigns", "Campaign outcomes", "Export campaign records and status"],
      ].map(([type, title, description]) => <article className="card report-card" key={type}>
        <div className="kpi-icon"><Download size={20} /></div><h3>{title}</h3><p>{description}</p>
        <div className="report-actions"><button className="secondary-button" onClick={() => download(type)}>Download CSV</button><button className="secondary-button" onClick={() => downloadExcel(type)}>Download Excel</button></div>
      </article>)}
    </div>
    </div>
  );
}
