
import { Link } from "react-router-dom";

function Unauthorized() {
  return (
    <div className="unauthorized-page">
      <div className="unauthorized-card">
        <h1>403</h1>
        <h2>Access Denied</h2>
        <p>
          You don't have permission to access this page.
          Please return to your dashboard.
        </p>
        <Link to="/" className="back-home">
          Go to Home
        </Link>
      </div>
    </div>
  );
}

export default Unauthorized;
