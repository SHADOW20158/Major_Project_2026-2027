import Logo from "./Logo.jsx";
import "./Landing.css";

// Landing page: logo, short intro and buttons that navigate to the app.
export default function Landing() {
  return (
    <div className="landing">
      <header className="landing-nav">
        <div className="landing-brand">
          <Logo size={32} />
          <span>Healthcare CDSS</span>
        </div>
        <a href="#/dashboard" className="nav-link">Dashboard</a>
      </header>

      <main className="hero">
        <Logo size={150} />
        <h1>Clinical decision support with tamper-evident records</h1>
        <p>
          Record patient symptoms, get a preliminary AI suggestion, and verify every record
          against an integrity ledger and blockchain anchor.
        </p>
        <div className="hero-actions">
          <a href="#/dashboard" className="btn btn-primary">Open dashboard</a>
          <a href="#/dashboard" className="btn btn-accent">Verify records</a>
        </div>
      </main>

      <footer className="landing-foot">
        Decision-support prototype. Not a medical diagnosis.
      </footer>
    </div>
  );
}
