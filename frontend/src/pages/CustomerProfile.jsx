import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Activity, ArrowLeft, BrainCircuit, Sparkles } from "lucide-react";
import { api } from "../services/api";

const currencyFormat = new Intl.NumberFormat(undefined, { style: "currency", currency: "USD" });

export default function CustomerProfile() {
  const { customerId } = useParams();
  const [profile, setProfile] = useState(null);
  const [recommendations, setRecommendations] = useState([]);
  const [recommendationError, setRecommendationError] = useState("");
  const [error, setError] = useState("");
  const [predictionError, setPredictionError] = useState("");
  const [predictionLoading, setPredictionLoading] = useState(false);
  const [notice, setNotice] = useState("");

  const loadProfile = useCallback(async () => {
    setError("");
    try {
      const { data } = await api.get(`/api/customers/${encodeURIComponent(customerId)}/profile`);
      setProfile(data);
      setRecommendations([]);
      setRecommendationError("");
      if (data.predictions[0]?.risk_category === "High") {
        try {
          const response = await api.get("/api/retention/recommendations");
          setRecommendations(
            response.data.find((item) => item.customer_id === data.customer.customer_id)?.recommendations || [],
          );
        } catch (requestError) {
          setRecommendationError(requestError.response?.data?.detail || "Retention recommendations could not be loaded.");
        }
      }
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Unable to load customer profile.");
    }
  }, [customerId]);

  useEffect(() => {
    loadProfile();
  }, [loadProfile]);

  const predictChurn = async () => {
    if (!profile) return;
    setPredictionLoading(true);
    setPredictionError("");
    setNotice("");
    const { id, created_at, updated_at, ...predictionInput } = profile.customer;
    try {
      const { data } = await api.post("/api/predictions/single", predictionInput);
      setNotice(`Prediction saved: ${(data.probability * 100).toFixed(1)}% ${data.risk_category.toLowerCase()} risk.`);
      await loadProfile();
    } catch (requestError) {
      setPredictionError(requestError.response?.data?.detail || "Unable to create a prediction. Check the customer details and try again.");
    } finally {
      setPredictionLoading(false);
    }
  };

  if (error) return <div className="error-banner" role="alert">{error}</div>;
  if (!profile) return <div className="page-loading"><span className="loading-spinner" /> Loading customer profile…</div>;
  const customer = profile.customer;
  const latest = profile.predictions[0];
  const personal = [
    ["Name", customer.name || "Unnamed Customer"],
    ["Gender", customer.gender], ["Senior citizen", customer.senior_citizen === 1 ? "Yes" : customer.senior_citizen === 0 ? "No" : "Unknown"],
    ["Partner", customer.partner], ["Dependents", customer.dependents],
  ];
  const subscription = [
    ["Tenure", `${customer.tenure} months`], ["Phone service", customer.phone_service],
    ["Multiple lines", customer.multiple_lines], ["Internet service", customer.internet_service],
    ["Online security", customer.online_security], ["Online backup", customer.online_backup],
    ["Device protection", customer.device_protection], ["Tech support", customer.tech_support],
    ["Streaming TV", customer.streaming_tv], ["Streaming movies", customer.streaming_movies],
    ["Contract", customer.contract],
  ];
  return (
    <div className="customer-profile-page">
      <Link className="back-link" to="/customers"><ArrowLeft size={16} /> Back to customers</Link>
      <div className="profile-header card">
        <div className="profile-identity">
          <span className="customer-avatar profile-avatar"><Activity size={20} /></span>
          <div><span className="eyebrow">CUSTOMER PROFILE</span><h2>{customer.name || "Unnamed Customer"}</h2><p>Customer ID: <strong>{customer.customer_id}</strong></p></div>
        </div>
        <div className="profile-actions">
          <span className={`badge ${customer.historical_churn === "Yes" ? "historical-churned" : customer.historical_churn === "No" ? "historical-retained" : "badge-neutral"}`}>
            Historical outcome: {customer.historical_churn === "Yes" ? "Churned" : customer.historical_churn === "No" ? "Retained" : "Unknown"}
          </span>
          <button className="primary-button" type="button" onClick={predictChurn} disabled={predictionLoading}>
            {predictionLoading ? <span className="button-spinner" /> : <BrainCircuit size={17} />}
            {predictionLoading ? "Predicting…" : "Predict churn"}
          </button>
        </div>
      </div>
      {notice && <div className="success-banner" role="status">{notice}</div>}
      {predictionError && <div className="error-banner" role="alert">{predictionError}</div>}
      <div className="profile-grid">
        <InfoCard title="Personal information" values={personal} />
        <InfoCard title="Subscription" values={subscription} />
        <InfoCard title="Billing" values={[
          ["Monthly charges", currencyFormat.format(Number(customer.monthly_charges))],
          ["Total charges", customer.total_charges == null ? "Unknown" : currencyFormat.format(Number(customer.total_charges))],
          ["Payment method", customer.payment_method], ["Paperless billing", customer.paperless_billing],
        ]} />
        <section className="card profile-card profile-prediction-card">
          <div className="profile-card-heading"><div><span className="eyebrow">MODEL OUTPUT</span><h3>Latest prediction</h3></div><BrainCircuit size={19} /></div>
          {latest ? (
            <>
              <p className="prediction-disclaimer">This is a model prediction, not a historical churn fact.</p>
              <div className="profile-probability"><strong>{(latest.probability * 100).toFixed(1)}%</strong><span className={`badge risk-badge ${latest.risk_category.toLowerCase()}`}>{latest.risk_category} risk</span></div>
              <div className="probability-track"><span style={{ width: `${latest.probability * 100}%` }} /></div>
              <dl className="profile-detail-list">
                <dt>Model version</dt><dd>{latest.model_version}</dd>
                <dt>Prediction time</dt><dd>{new Date(latest.created_at).toLocaleString()}</dd>
              </dl>
            </>
          ) : <div className="profile-empty"><BrainCircuit size={20} /><p>No prediction has been saved for this customer.</p><span>Run a prediction to see a model-based risk estimate here.</span></div>}
        </section>
        <section className="card profile-card">
          <div className="profile-card-heading"><h3>Prediction history</h3><span className="count-chip">{profile.predictions.length}</span></div>
          {profile.predictions.map((prediction) => <div className="profile-history" key={prediction.id}>
            <strong><span>{(prediction.probability * 100).toFixed(1)}%</span><span className={`badge risk-badge ${prediction.risk_category.toLowerCase()}`}>{prediction.risk_category}</span></strong>
            <span>{prediction.model_version} · {new Date(prediction.created_at).toLocaleString()}</span>
          </div>)}
          {!profile.predictions.length && <div className="profile-empty"><p>No previous predictions.</p></div>}
        </section>
        <section className="card profile-card">
          <div className="profile-card-heading"><div><h3>Retention recommendations</h3><p>Actions suggested from the latest high-risk prediction</p></div><Sparkles size={18} /></div>
          {recommendationError ? <div className="error-banner" role="alert">{recommendationError}</div> : recommendations.length ? (
            <ul className="recommendation-list">{recommendations.map((item) => <li key={item}>{item}</li>)}</ul>
          ) : <div className="profile-empty"><p>No recommendations available.</p><span>Recommendations appear for saved high-risk predictions.</span></div>}
        </section>
        <section className="card profile-card">
          <div className="profile-card-heading"><h3>Campaign history</h3><span className="count-chip">{profile.campaign_history.length}</span></div>
          {profile.campaign_history.map((item, index) => <div className="profile-history" key={`${item.campaign_name}-${index}`}>
            <strong>{item.campaign_name} · {item.assignment_status}</strong>
            <span>{item.follow_up_notes || item.outcome || item.campaign_status}</span>
          </div>)}
          {!profile.campaign_history.length && <div className="profile-empty"><p>No campaign assignments.</p></div>}
        </section>
      </div>
    </div>
  );
}

function InfoCard({ title, values }) {
  return <section className="card profile-card"><h3>{title}</h3><dl>
    {values.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value || "Unknown"}</dd></div>)}
  </dl></section>;
}
