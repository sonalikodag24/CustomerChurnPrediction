import { useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";
import { useState } from "react";
import { ShieldCheck } from "lucide-react";
import { api } from "../services/api";

const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function Register() {
  const { register, handleSubmit, watch, formState: { errors } } = useForm();
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [showPasswords, setShowPasswords] = useState(false);
  const onSubmit = async (values) => {
    setSubmitting(true);
    setError("");
    try {
      await api.post("/api/auth/register", {
        ...values,
        full_name: values.full_name.trim(),
        email: values.email.trim(),
      });
      navigate("/login", { replace: true });
    } catch (requestError) {
      const detail = requestError.response?.data?.detail;
      setError(typeof detail === "string" ? detail : "Unable to create account. Check your connection and try again.");
    } finally {
      setSubmitting(false);
    }
  };
  return (
    <div className="auth-page">
      <form className="auth-card" noValidate onSubmit={handleSubmit(onSubmit)}>
        <div className="auth-brand"><div className="brand-mark"><ShieldCheck /></div><strong>ChurnShield</strong></div>
        <h2>Create account</h2><p>Start your retention analytics workspace.</p>
        {error && <div className="error-banner" role="alert">{error}</div>}
        <label>Full name<input autoComplete="name" {...register("full_name", { required: "Full name is required", minLength: { value: 2, message: "Use at least 2 characters" } })} />
          {errors.full_name && <span className="field-error">{errors.full_name.message}</span>}</label>
        <label>Email address<input type="email" autoComplete="email" {...register("email", {
          required: "Email address is required",
          pattern: { value: emailPattern, message: "Enter a valid email address" },
        })} />
          {errors.email && <span className="field-error">{errors.email.message}</span>}</label>
        <div className="auth-field">
          <label htmlFor="register-password">Password</label>
          <div className="auth-password-input">
            <input id="register-password" type={showPasswords ? "text" : "password"} autoComplete="new-password" {...register("password", {
              required: "Password is required",
              minLength: { value: 8, message: "Use at least 8 characters" },
              validate: (value) => /[a-z]/.test(value) && /[A-Z]/.test(value) && /\d/.test(value) || "Include lowercase, uppercase, and a number",
            })} />
            <button className="auth-password-toggle" type="button" aria-label={showPasswords ? "Hide passwords" : "Show passwords"} onClick={() => setShowPasswords((value) => !value)}>
              {showPasswords ? "Hide" : "Show"}
            </button>
          </div>
          {errors.password && <span className="field-error">{errors.password.message}</span>}
        </div>
        <div className="auth-field">
          <label htmlFor="confirm-password">Confirm password</label>
          <input id="confirm-password" type={showPasswords ? "text" : "password"} autoComplete="new-password" {...register("confirm_password", {
            required: "Please confirm your password",
            validate: (value) => value === watch("password") || "Passwords do not match",
          })} />
          {errors.confirm_password && <span className="field-error">{errors.confirm_password.message}</span>}
        </div>
        <button className="primary-button" type="submit" disabled={submitting}>{submitting ? "Creating account…" : "Create account"}</button>
        <span className="auth-switch">Already have an account? <Link to="/login">Sign In</Link></span>
      </form>
    </div>
  );
}
