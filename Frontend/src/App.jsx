import { NavLink, Route, Routes, Navigate } from "react-router-dom";
import Dashboard from "./pages/Dashboard.jsx";
import Customers from "./pages/Customers.jsx";
import Orders from "./pages/Orders.jsx";
import Sales from "./pages/Sales.jsx";
import Insights from "./pages/Insights.jsx";
import Models from "./pages/Models.jsx";

const links = [["/dashboard", "Dashboard"], ["/customers", "Customers"], ["/orders", "Orders"], ["/sales", "Sales analytics"], ["/insights", "AI insights"], ["/models", "Model performance"]];

export default function App() {
  return (
    <div className="shell">
      <aside>
        <div className="brand">SellPilot<span>AI</span></div>
        <nav>{links.map(([to, label]) => <NavLink key={to} to={to}>{label}</NavLink>)}</nav>
        <p className="side-foot">Forecasts come from the PyTorch MLP trained on delivered Olist orders.</p>
      </aside>
      <main>
        <Routes>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/customers" element={<Customers />} />
          <Route path="/orders" element={<Orders />} />
          <Route path="/sales" element={<Sales />} />
          <Route path="/insights" element={<Insights />} />
          <Route path="/models" element={<Models />} />
        </Routes>
      </main>
    </div>
  );
}
