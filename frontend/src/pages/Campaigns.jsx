import { useEffect, useState } from "react";
import { ChevronDown, Plus } from "lucide-react";
import { api } from "../services/api";

export default function Campaigns() {
  const [campaigns, setCampaigns] = useState([]);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [status, setStatus] = useState("Draft");
  const [customers, setCustomers] = useState([]);
  const [customerSearch, setCustomerSearch] = useState({});
  const [assignments, setAssignments] = useState({});
  const [selectedCustomers, setSelectedCustomers] = useState({});
  const [error, setError] = useState("");
  const load = () => api.get("/api/retention/campaigns").then(({ data }) => setCampaigns(data));
  useEffect(() => {
    load();
    api.get("/api/customers", { params: { page_size: 100 } })
      .then(({ data }) => setCustomers(data.items))
      .catch(() => setError("Unable to load customers for campaign assignment."));
  }, []);
  const create = async (event) => {
    event.preventDefault();
    try {
      await api.post("/api/retention/campaigns", { name, description, status });
      setName(""); setDescription(""); setStatus("Draft"); load();
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Unable to create campaign.");
    }
  };
  const toggleAssignments = async (campaignId) => {
    if (assignments[campaignId]) {
      setAssignments((current) => ({ ...current, [campaignId]: null }));
      return;
    }
    try {
      const { data } = await api.get(`/api/retention/campaigns/${campaignId}/assignments`);
      setAssignments((current) => ({ ...current, [campaignId]: data }));
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Unable to load campaign assignments.");
    }
  };
  const assignCustomer = async (campaignId) => {
    const form = selectedCustomers[campaignId] || {};
    if (!form.customer_id) {
      setError("Choose a customer before assigning them.");
      return;
    }
    try {
      await api.post(`/api/retention/campaigns/${campaignId}/assignments`, {
        customer_id: Number(form.customer_id),
        status: form.status || "Pending",
        follow_up_notes: form.follow_up_notes || null,
        outcome: form.outcome || null,
      });
      const { data } = await api.get(`/api/retention/campaigns/${campaignId}/assignments`);
      setAssignments((current) => ({ ...current, [campaignId]: data }));
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Unable to save campaign assignment.");
    }
  };
  const findCustomers = async (campaignId) => {
    try {
      const { data } = await api.get("/api/customers", {
        params: { search: customerSearch[campaignId] || "", page_size: 100 },
      });
      setCustomers(data.items);
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Unable to search customers.");
    }
  };
  return (
    <div className="campaign-layout">
      <form className="card campaign-form" onSubmit={create}>
        <h3>Create campaign</h3>
        <label>Campaign name<input required value={name} onChange={(e) => setName(e.target.value)} /></label>
        <label>Description<textarea value={description} onChange={(e) => setDescription(e.target.value)} /></label>
        <label>Status<select value={status} onChange={(e) => setStatus(e.target.value)}><option>Draft</option><option>Active</option><option>Completed</option><option>Cancelled</option></select></label>
        <button className="primary-button" type="submit"><Plus size={17} /> Create campaign</button>
      </form>
      <section className="campaign-list">
        {error && <div className="error-banner" role="alert">{error}</div>}
        {campaigns.map((campaign) => <article className="card campaign-card" key={campaign.id}>
          <div className="campaign-card-head"><div><h3>{campaign.name}</h3><p>{campaign.description || "No description"}</p></div>
            <div className="campaign-actions">
              <select value={campaign.status} onChange={async (event) => {
                try { await api.patch(`/api/retention/campaigns/${campaign.id}`, { status: event.target.value }); load(); }
                catch (requestError) { setError(requestError.response?.data?.detail || "Unable to update campaign."); }
              }}><option>Draft</option><option>Active</option><option>Completed</option><option>Cancelled</option></select>
              <button className="icon-button" onClick={() => toggleAssignments(campaign.id)} title="Manage assignments"><ChevronDown size={17} /></button>
            </div>
          </div>
          {assignments[campaign.id] && <div className="assignment-panel">
            <div className="assignment-form">
              <input placeholder="Find customer ID" value={customerSearch[campaign.id] || ""} onChange={(event) => setCustomerSearch((current) => ({ ...current, [campaign.id]: event.target.value }))} />
              <button type="button" className="secondary-button" onClick={() => findCustomers(campaign.id)}>Find</button>
              <select value={selectedCustomers[campaign.id]?.customer_id || ""} onChange={(event) => setSelectedCustomers((current) => ({ ...current, [campaign.id]: { ...current[campaign.id], customer_id: event.target.value } }))}>
                <option value="">Select customer…</option>{customers.map((customer) => <option key={customer.id} value={customer.id}>{customer.customer_id}</option>)}
              </select>
              <select value={selectedCustomers[campaign.id]?.status || "Pending"} onChange={(event) => setSelectedCustomers((current) => ({ ...current, [campaign.id]: { ...current[campaign.id], status: event.target.value } }))}>
                {["Pending", "Contacted", "Responded", "Retained", "Churned", "No Response"].map((item) => <option key={item}>{item}</option>)}
              </select>
              <input placeholder="Follow-up note" value={selectedCustomers[campaign.id]?.follow_up_notes || ""} onChange={(event) => setSelectedCustomers((current) => ({ ...current, [campaign.id]: { ...current[campaign.id], follow_up_notes: event.target.value } }))} />
              <select value={selectedCustomers[campaign.id]?.outcome || ""} onChange={(event) => setSelectedCustomers((current) => ({ ...current, [campaign.id]: { ...current[campaign.id], outcome: event.target.value } }))}>
                <option value="">No outcome yet</option><option>Retained</option><option>Churned</option><option>No Response</option>
              </select>
              <button className="secondary-button" onClick={() => assignCustomer(campaign.id)}>Save assignment</button>
            </div>
            <p className="campaign-count">
              Assignments: {assignments[campaign.id].length} · Retained outcomes: {assignments[campaign.id].filter((item) => item.outcome === "Retained").length}
              {assignments[campaign.id].length > 0 && ` · Recorded retention rate: ${(assignments[campaign.id].filter((item) => item.outcome === "Retained").length / assignments[campaign.id].length * 100).toFixed(1)}%`}
            </p>
            {assignments[campaign.id].map((assignment) => <div className="assignment-row" key={assignment.id}>
              <strong>{assignment.customer_id}</strong><span>{assignment.status}</span><small>{assignment.follow_up_notes || "No follow-up note"}</small>
            </div>)}
            {assignments[campaign.id].length === 0 && <p>No customers assigned.</p>}
          </div>}
        </article>)}
        {campaigns.length === 0 && <div className="card empty-state">No campaigns created.</div>}
      </section>
    </div>
  );
}
