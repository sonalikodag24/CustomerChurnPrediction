import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";
import { ShieldCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext";

const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function Login() {
  const { register, handleSubmit, formState: { errors } } = useForm({
    defaultValues: { rememberMe: true },
  });
  const { login } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  const onSubmit = async (values) => {
    setSubmitting(true);
    setError("");
    try {
      await login(values.email.trim(), values.password, values.rememberMe);
      navigate("/", { replace: true });
    } catch (requestError) {
      const detail = requestError.response?.data?.detail;
      setError(typeof detail === "string" ? detail : "Unable to sign in. Check your connection and try again.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <form className="auth-card" noValidate onSubmit={handleSubmit(onSubmit)}>
        <div className="auth-brand"><div className="brand-mark"><ShieldCheck /></div><strong>ChurnShield</strong></div>
        <h2>Welcome back</h2><p>Sign in to your analytics workspace.</p>
        {error && <div className="error-banner" role="alert">{error}</div>}
        <label>Email address<input type="email" autoComplete="email" {...register("email", {
          required: "Email address is required",
          pattern: { value: emailPattern, message: "Enter a valid email address" },
        })} />
          {errors.email && <span className="field-error">{errors.email.message}</span>}
        </label>
        <div className="auth-field">
          <label htmlFor="login-password">Password</label>
          <div className="auth-password-input">
            <input id="login-password" type={showPassword ? "text" : "password"} autoComplete="current-password" {...register("password", { required: "Password is required" })} />
            <button className="auth-password-toggle" type="button" aria-label={showPassword ? "Hide password" : "Show password"} onClick={() => setShowPassword((value) => !value)}>
              {showPassword ? "Hide" : "Show"}
            </button>
          </div>
          {errors.password && <span className="field-error">{errors.password.message}</span>}
        </div>
        <label className="remember-me"><input type="checkbox" {...register("rememberMe")} />Remember me</label>
        <button className="primary-button" type="submit" disabled={submitting}>{submitting ? "Signing in…" : "Sign in"}</button>
        <span className="auth-switch">Don't have an account? <Link to="/register">Sign Up</Link></span>
      </form>
    </div>
  );
}
