import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  ArrowDown,
  ArrowUp,
  ChevronLeft,
  ChevronRight,
  Eye,
  FilterX,
  Plus,
  Search,
  Trash2,
  UserRound,
  Users,
  UserCheck,
  UserX,
  X,
  Pencil,
} from "lucide-react";
import { api } from "../services/api";

const emptyCustomer = {
  customer_id: "",
  gender: "Female",
  senior_citizen: 0,
  partner: "No",
  dependents: "No",
  tenure: 0,
  phone_service: "Yes",
  multiple_lines: "No",
  internet_service: "DSL",
  online_security: "No",
  online_backup: "No",
  device_protection: "No",
  tech_support: "No",
  streaming_tv: "No",
  streaming_movies: "No",
  contract: "Month-to-month",
  paperless_billing: "Yes",
  payment_method: "Electronic check",
  monthly_charges: "",
  total_charges: "",
  historical_churn: "",
};

const serviceFields = [
  ["phone_service", "Phone service", ["Yes", "No"]],
  ["multiple_lines", "Multiple lines", ["No", "Yes", "No phone service"]],
  ["internet_service", "Internet service", ["DSL", "Fiber optic", "No"]],
  ["online_security", "Online security", ["No", "Yes", "No internet service"]],
  ["online_backup", "Online backup", ["No", "Yes", "No internet service"]],
  ["device_protection", "Device protection", ["No", "Yes", "No internet service"]],
  ["tech_support", "Tech support", ["No", "Yes", "No internet service"]],
  ["streaming_tv", "Streaming TV", ["No", "Yes", "No internet service"]],
  ["streaming_movies", "Streaming movies", ["No", "Yes", "No internet service"]],
];

const sortOptions = [
  ["customer_id", "Customer ID"],
  ["tenure", "Tenure"],
  ["contract", "Contract type"],
  ["monthly_charges", "Monthly charges"],
  ["historical_churn", "Historical churn"],
  ["risk_category", "Predicted risk"],
];

const numberFormat = new Intl.NumberFormat(undefined, { maximumFractionDigits: 0 });
const currencyFormat = new Intl.NumberFormat(undefined, { style: "currency", currency: "USD" });

function RiskBadge({ prediction }) {
  if (!prediction) return <span className="badge badge-neutral">No prediction</span>;
  const risk = prediction.risk_category.toLowerCase();
  return (
    <span className={`badge risk-badge ${risk}`}>
      {prediction.risk_category} · {(prediction.probability * 100).toFixed(1)}%
    </span>
  );
}

function HistoricalBadge({ value }) {
  if (value === "Yes") return <span className="badge historical-churned">Churned</span>;
  if (value === "No") return <span className="badge historical-retained">Retained</span>;
  return <span className="badge badge-neutral">Unknown</span>;
}

export default function Customers() {
  const [params, setParams] = useSearchParams();
  const [rows, setRows] = useState([]);
  const [summary, setSummary] = useState(null);
  const [total, setTotal] = useState(0);
  const [pages, setPages] = useState(1);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState(params.get("search") || "");
  const [contract, setContract] = useState("");
  const [paymentMethod, setPaymentMethod] = useState("");
  const [historicalChurn, setHistoricalChurn] = useState("");
  const [riskCategory, setRiskCategory] = useState("");
  const [sort, setSort] = useState("customer_id");
  const [direction, setDirection] = useState("asc");
  const [modal, setModal] = useState(false);
  const [form, setForm] = useState(emptyCustomer);
  const [editing, setEditing] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [deletingId, setDeletingId] = useState("");
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [notice, setNotice] = useState(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [customerResponse, summaryResponse] = await Promise.all([
        api.get("/api/customers", {
          params: {
            search: search.trim(),
            contract,
            payment_method: paymentMethod,
            historical_churn: historicalChurn,
            risk_category: riskCategory,
            sort,
            direction,
            page,
            page_size: 20,
          },
        }),
        api.get("/api/dashboard/summary"),
      ]);
      setRows(customerResponse.data.items);
      setTotal(customerResponse.data.total);
      setPages(customerResponse.data.pages);
      setSummary(summaryResponse.data);
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Unable to load customer data. Check your connection and try again.");
    } finally {
      setLoading(false);
    }
  }, [contract, direction, historicalChurn, page, paymentMethod, riskCategory, search, sort]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  useEffect(() => {
    const query = params.get("search") || "";
    if (query !== search) setSearch(query);
  }, [params, search]);

  const setSearchValue = (value) => {
    setSearch(value);
    setParams(value ? { search: value } : {});
    setPage(1);
  };

  const clearFilters = () => {
    setSearchValue("");
    setContract("");
    setPaymentMethod("");
    setHistoricalChurn("");
    setRiskCategory("");
    setPage(1);
  };

  const openNewCustomer = () => {
    setForm(emptyCustomer);
    setEditing(false);
    setFormError("");
    setModal(true);
  };

  const openEditCustomer = (customer) => {
    setForm({
      ...emptyCustomer,
      ...customer,
      historical_churn: customer.historical_churn || "",
      total_charges: customer.total_charges ?? "",
    });
    setEditing(true);
    setFormError("");
    setModal(true);
  };

  const saveCustomer = async (event) => {
    event.preventDefault();
    setSaving(true);
    setFormError("");
    const payload = {
      ...form,
      customer_id: form.customer_id.trim(),
      senior_citizen: Number(form.senior_citizen),
      tenure: Number(form.tenure),
      monthly_charges: Number(form.monthly_charges),
      total_charges: form.total_charges === "" || form.total_charges == null
        ? null
        : Number(form.total_charges),
      historical_churn: editing ? (form.historical_churn || null) : null,
    };
    try {
      if (editing) {
        await api.put(`/api/customers/${encodeURIComponent(form.customer_id)}`, payload);
      } else {
        await api.post("/api/customers", payload);
      }
      const savedId = payload.customer_id;
      setModal(false);
      setForm(emptyCustomer);
      setNotice({
        message: editing ? "Customer changes saved." : "Customer saved to MySQL.",
        customerId: savedId,
      });
      await refresh();
    } catch (requestError) {
      setFormError(requestError.response?.data?.detail || "Unable to save this customer. Review the fields and try again.");
    } finally {
      setSaving(false);
    }
  };

  const deleteCustomer = async (customer) => {
    if (!window.confirm(`Delete customer ${customer.customer_id}? This cannot be undone.`)) return;
    setDeletingId(customer.customer_id);
    setError("");
    try {
      await api.delete(`/api/customers/${encodeURIComponent(customer.customer_id)}`);
      setNotice({ message: "Customer deleted." });
      await refresh();
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Unable to delete this customer.");
    } finally {
      setDeletingId("");
    }
  };

  const changeFilter = (setter) => (event) => {
    setter(event.target.value);
    setPage(1);
  };

  const updateSort = (event) => {
    setSort(event.target.value);
    setPage(1);
  };

  const sortBy = (key) => {
    if (sort === key) setDirection((value) => value === "asc" ? "desc" : "asc");
    else {
      setSort(key);
      setDirection("asc");
    }
    setPage(1);
  };

  const hasFilters = Boolean(search || contract || paymentMethod || historicalChurn || riskCategory);
  const metrics = [
    { label: "Total customers", value: summary?.total_customers, icon: Users, tone: "blue" },
    { label: "Historically churned", value: summary?.historical_churned_customers, icon: UserX, tone: "rose" },
    { label: "Historically retained", value: summary?.retained_customers, icon: UserCheck, tone: "green" },
    { label: "High-risk predictions", value: summary?.high_risk_customers, icon: UserRound, tone: "violet" },
  ];

  return (
    <div className="customer-page">
      <div className="section-heading customer-heading">
        <div>
          <span className="eyebrow">CUSTOMER DIRECTORY</span>
          <h2>Customer Management</h2>
          <p>View, search, manage, and understand your customer base.</p>
        </div>
        <button className="primary-button" type="button" onClick={openNewCustomer}>
          <Plus size={17} /> Add customer
        </button>
      </div>

      {notice && (
        <div className="success-banner" role="status">
          <span>{notice.message}</span>
          {notice.customerId && <Link to={`/customers/${encodeURIComponent(notice.customerId)}`}>View customer</Link>}
          <button type="button" aria-label="Dismiss notification" onClick={() => setNotice(null)}><X size={16} /></button>
        </div>
      )}
      {error && (
        <div className="error-banner" role="alert">
          <span>{error}</span>
          <button className="secondary-button" type="button" onClick={refresh}>Try again</button>
        </div>
      )}

      <section className="customer-metrics" aria-label="Customer summary">
        {metrics.map(({ label, value, icon: Icon, tone }) => (
          <article className={`metric-card ${tone}`} key={label}>
            <div className="metric-icon"><Icon size={19} /></div>
            <div>
              <span>{label}</span>
              <strong>{loading && value == null ? "—" : numberFormat.format(value || 0)}</strong>
            </div>
          </article>
        ))}
      </section>

      <section className="customer-list-section">
        <div className="customer-list-heading">
          <div>
            <h3>All customers</h3>
            <p>Historical outcomes and model predictions are shown separately.</p>
          </div>
          <span className="record-count">{numberFormat.format(total)} records</span>
        </div>

        <div className="customer-toolbar">
          <label className="customer-search">
            <Search size={17} aria-hidden="true" />
            <input
              value={search}
              onChange={(event) => setSearchValue(event.target.value)}
              placeholder="Search customer ID"
              aria-label="Search customer by ID"
            />
          </label>
          <select aria-label="Filter by contract" value={contract} onChange={changeFilter(setContract)}>
            <option value="">All contract types</option>
            <option>Month-to-month</option>
            <option>One year</option>
            <option>Two year</option>
          </select>
          <select aria-label="Filter by payment method" value={paymentMethod} onChange={changeFilter(setPaymentMethod)}>
            <option value="">All payment methods</option>
            <option>Electronic check</option>
            <option>Mailed check</option>
            <option>Bank transfer (automatic)</option>
            <option>Credit card (automatic)</option>
          </select>
          <select aria-label="Filter by historical churn" value={historicalChurn} onChange={changeFilter(setHistoricalChurn)}>
            <option value="">All historical outcomes</option>
            <option value="Yes">Historically churned</option>
            <option value="No">Historically retained</option>
          </select>
          <select aria-label="Filter by predicted risk" value={riskCategory} onChange={changeFilter(setRiskCategory)}>
            <option value="">All prediction risk levels</option>
            <option>High</option>
            <option>Medium</option>
            <option>Low</option>
          </select>
          <div className="sort-control">
            <label htmlFor="customer-sort">Sort by</label>
            <select id="customer-sort" value={sort} onChange={updateSort}>
              {sortOptions.map(([value, label]) => <option value={value} key={value}>{label}</option>)}
            </select>
            <button
              className="icon-button sort-direction"
              type="button"
              aria-label={`Sort ${direction === "asc" ? "descending" : "ascending"}`}
              title={`Sort ${direction === "asc" ? "descending" : "ascending"}`}
              onClick={() => setDirection((value) => value === "asc" ? "desc" : "asc")}
            >
              {direction === "asc" ? <ArrowUp size={16} /> : <ArrowDown size={16} />}
            </button>
          </div>
          {hasFilters && (
            <button className="clear-filters" type="button" onClick={clearFilters}>
              <FilterX size={16} /> Clear filters
            </button>
          )}
        </div>
        <p className="search-note">Customer names are not stored in the IBM Telco dataset; search uses the original customer ID.</p>

        {loading ? (
          <div className="customer-loading" role="status"><span className="loading-spinner" /> Loading customers from MySQL…</div>
        ) : rows.length === 0 ? (
          <div className="customer-empty">
            <div className="empty-icon"><Users size={24} /></div>
            <h3>{hasFilters ? "No customers match these filters" : "No customers to display"}</h3>
            <p>{hasFilters ? "Try changing or clearing your filters." : "Add a customer to get started."}</p>
            {hasFilters ? (
              <button className="secondary-button" type="button" onClick={clearFilters}>Clear filters</button>
            ) : (
              <button className="primary-button" type="button" onClick={openNewCustomer}><Plus size={16} /> Add customer</button>
            )}
          </div>
        ) : (
          <>
            <div className="customer-table-wrap">
              <table className="customer-table">
                <thead>
                  <tr>
                    <th><button type="button" onClick={() => sortBy("customer_id")}>Customer <SortMark active={sort === "customer_id"} direction={direction} /></button></th>
                    <th><button type="button" onClick={() => sortBy("tenure")}>Tenure <SortMark active={sort === "tenure"} direction={direction} /></button></th>
                    <th><button type="button" onClick={() => sortBy("contract")}>Contract type <SortMark active={sort === "contract"} direction={direction} /></button></th>
                    <th><button type="button" onClick={() => sortBy("monthly_charges")}>Monthly charges <SortMark active={sort === "monthly_charges"} direction={direction} /></button></th>
                    <th>Payment method</th>
                    <th><button type="button" onClick={() => sortBy("historical_churn")}>Historical status <SortMark active={sort === "historical_churn"} direction={direction} /></button></th>
                    <th>Predicted risk</th>
                    <th><span className="sr-only">Actions</span></th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((customer) => (
                    <tr key={customer.id}>
                      <td>
                        <Link className="customer-identity" to={`/customers/${encodeURIComponent(customer.customer_id)}`}>
                          <span className="customer-avatar"><UserRound size={17} /></span>
                          <span><strong>{customer.customer_id}</strong><small>{customer.name || "Unnamed Customer"}</small></span>
                        </Link>
                      </td>
                      <td>{customer.tenure} months</td>
                      <td>{customer.contract || "Unknown"}</td>
                      <td>{currencyFormat.format(customer.monthly_charges)}</td>
                      <td>{customer.payment_method || "Unknown"}</td>
                      <td><HistoricalBadge value={customer.historical_churn} /></td>
                      <td><RiskBadge prediction={customer.latest_prediction} /></td>
                      <td>
                        <div className="customer-actions">
                          <Link className="icon-button" to={`/customers/${encodeURIComponent(customer.customer_id)}`} title="View details" aria-label={`View ${customer.customer_id}`}>
                            <Eye size={16} />
                          </Link>
                          <button className="icon-button" type="button" title="Edit customer" aria-label={`Edit ${customer.customer_id}`} onClick={() => openEditCustomer(customer)}>
                            <Pencil size={15} />
                          </button>
                          <button className="icon-button danger" type="button" title="Delete customer" aria-label={`Delete ${customer.customer_id}`} disabled={deletingId === customer.customer_id} onClick={() => deleteCustomer(customer)}>
                            <Trash2 size={15} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="customer-cards">
              {rows.map((customer) => (
                <article className="customer-mobile-card" key={customer.id}>
                  <div className="mobile-card-heading">
                    <span className="customer-avatar"><UserRound size={17} /></span>
                    <div><strong>{customer.customer_id}</strong><small>{customer.name || "Unnamed Customer"}</small></div>
                    <HistoricalBadge value={customer.historical_churn} />
                  </div>
                  <div className="mobile-customer-details">
                    <span><small>Tenure</small><strong>{customer.tenure} months</strong></span>
                    <span><small>Contract</small><strong>{customer.contract || "Unknown"}</strong></span>
                    <span><small>Monthly charges</small><strong>{currencyFormat.format(customer.monthly_charges)}</strong></span>
                    <span><small>Payment</small><strong>{customer.payment_method || "Unknown"}</strong></span>
                  </div>
                  <div className="mobile-card-footer">
                    <RiskBadge prediction={customer.latest_prediction} />
                    <Link className="secondary-button" to={`/customers/${encodeURIComponent(customer.customer_id)}`}>View details <Eye size={15} /></Link>
                    <button className="icon-button" type="button" aria-label={`Edit ${customer.customer_id}`} onClick={() => openEditCustomer(customer)}><Pencil size={15} /></button>
                  </div>
                </article>
              ))}
            </div>
            <div className="customer-pagination">
              <span>Showing {Math.min((page - 1) * 20 + 1, total)}–{Math.min(page * 20, total)} of {numberFormat.format(total)}</span>
              <div>
                <button className="icon-button" type="button" aria-label="Previous page" disabled={page <= 1} onClick={() => setPage((value) => value - 1)}><ChevronLeft size={17} /></button>
                <span>Page {page} of {pages}</span>
                <button className="icon-button" type="button" aria-label="Next page" disabled={page >= pages} onClick={() => setPage((value) => value + 1)}><ChevronRight size={17} /></button>
              </div>
            </div>
          </>
        )}
      </section>

      {modal && (
        <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget && !saving) setModal(false); }}>
          <form
            className="modal customer-modal customer-form-modal"
            onSubmit={saveCustomer}
            role="dialog"
            aria-modal="true"
            aria-labelledby="customer-modal-title"
          >
            <div className="modal-heading">
              <div>
                <span className="eyebrow">{editing ? "CUSTOMER RECORD" : "NEW CUSTOMER"}</span>
                <h3 id="customer-modal-title">{editing ? "Edit customer" : "Add a customer"}</h3>
                <p>Customer records are saved to the connected MySQL database.</p>
              </div>
              <button className="icon-button" type="button" aria-label="Close form" disabled={saving} onClick={() => setModal(false)}><X size={18} /></button>
            </div>
            {formError && <div className="error-banner" role="alert">{formError}</div>}
            <section className="form-section">
              <div className="form-section-heading"><span>01</span><div><h4>Basic information</h4><p>Use the actual customer ID. Names are not available in the source dataset.</p></div></div>
              <div className="form-grid">
                <label className="form-field">Customer ID <em>*</em>
                  <input required maxLength="100" value={form.customer_id} disabled={editing} placeholder="e.g. CUST-1001" onChange={(event) => setForm((value) => ({ ...value, customer_id: event.target.value }))} />
                  <small>Must be unique. Existing dataset IDs are preserved.</small>
                </label>
                <SelectField label="Gender" value={form.gender} options={["Female", "Male"]} onChange={(value) => setForm((old) => ({ ...old, gender: value }))} />
                <SelectField label="Senior citizen" value={String(form.senior_citizen ?? 0)} options={["0", "1"]} display={["No", "Yes"]} onChange={(value) => setForm((old) => ({ ...old, senior_citizen: Number(value) }))} />
                <SelectField label="Partner" value={form.partner} options={["No", "Yes"]} onChange={(value) => setForm((old) => ({ ...old, partner: value }))} />
                <SelectField label="Dependents" value={form.dependents} options={["No", "Yes"]} onChange={(value) => setForm((old) => ({ ...old, dependents: value }))} />
              </div>
            </section>
            <section className="form-section">
              <div className="form-section-heading"><span>02</span><div><h4>Service information</h4><p>Choose the customer's current service options.</p></div></div>
              <div className="form-grid">
                <label className="form-field">Tenure in months <em>*</em>
                  <input type="number" min="0" max="1200" step="1" required value={form.tenure} onChange={(event) => setForm((old) => ({ ...old, tenure: event.target.value }))} />
                </label>
                {serviceFields.map(([key, label, options]) => (
                  <SelectField key={key} label={label} value={form[key] ?? ""} options={options} onChange={(value) => setForm((old) => ({ ...old, [key]: value }))} />
                ))}
              </div>
            </section>
            <section className="form-section">
              <div className="form-section-heading"><span>03</span><div><h4>Billing information</h4><p>Historical churn is not inferred or assigned to new customers.</p></div></div>
              <div className="form-grid">
                <SelectField label="Contract type" value={form.contract} options={["Month-to-month", "One year", "Two year"]} onChange={(value) => setForm((old) => ({ ...old, contract: value }))} />
                <SelectField label="Paperless billing" value={form.paperless_billing} options={["Yes", "No"]} onChange={(value) => setForm((old) => ({ ...old, paperless_billing: value }))} />
                <SelectField label="Payment method" value={form.payment_method} options={["Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)"]} onChange={(value) => setForm((old) => ({ ...old, payment_method: value }))} />
                <label className="form-field">Monthly charges <em>*</em>
                  <input type="number" min="0" step="0.01" required value={form.monthly_charges} placeholder="e.g. 65.00" onChange={(event) => setForm((old) => ({ ...old, monthly_charges: event.target.value }))} />
                </label>
                <label className="form-field">Total charges
                  <input type="number" min="0" step="0.01" value={form.total_charges} placeholder="Leave blank if unknown" onChange={(event) => setForm((old) => ({ ...old, total_charges: event.target.value }))} />
                </label>
                {editing && (
                  <SelectField label="Historical churn status" value={form.historical_churn || ""} options={["", "No", "Yes"]} display={["Unknown", "Retained", "Churned"]} onChange={(value) => setForm((old) => ({ ...old, historical_churn: value }))} />
                )}
              </div>
              {!editing && <p className="historical-note">New customer historical status will remain Unknown until a genuine historical outcome is recorded.</p>}
            </section>
            <div className="modal-actions">
              <button className="secondary-button" type="button" disabled={saving} onClick={() => setModal(false)}>Cancel</button>
              <button className="primary-button" type="submit" disabled={saving}>
                {saving && <span className="button-spinner" />}
                {saving ? "Saving…" : editing ? "Save changes" : "Save customer"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}

function SortMark({ active, direction }) {
  if (!active) return null;
  return direction === "asc" ? <ArrowUp size={13} /> : <ArrowDown size={13} />;
}

function SelectField({ label, value, options, display = options, onChange }) {
  return (
    <label className="form-field">
      {label}
      <select value={value ?? ""} onChange={(event) => onChange(event.target.value)}>
        {options.map((option, index) => <option key={`${option}-${index}`} value={option}>{display[index]}</option>)}
      </select>
    </label>
  );
}
