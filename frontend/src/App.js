import React from "react";
import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";
import Dashboard from "./pages/Dashboard";
import DbExplorerPage from "./pages/DbExplorerPage";
import DoublonsPage from "./pages/DoublonsPage";
import FamiliesPage from "./pages/FamiliesPage";
import GenealogyPage from "./pages/GenealogyPage";
import PatrimoinePage from "./pages/PatrimoinePage";
import SearchPersons from "./pages/SearchPersons";
import "./App.css";

function App() {
  const navClass = ({ isActive }) => (isActive ? "nav-link active" : "nav-link");

  return (
    <BrowserRouter>
      <div className="app-shell">
        <header className="topbar">
          <div className="brand">
            <span className="brand-title">P19 · Généalogie &amp; Patrimoine Oral</span>
            <span className="brand-sub">Laravel · MongoDB Replica Set · Neo4j 5</span>
          </div>
          <nav className="nav-links">
            <NavLink to="/" end className={navClass}>
              Tableau de bord
            </NavLink>
            <NavLink to="/familles" className={navClass}>
              Familles
            </NavLink>
            <NavLink to="/personnes" className={navClass}>
              Personnes
            </NavLink>
            <NavLink to="/genealogie" className={navClass}>
              Arbre &amp; Graphe
            </NavLink>
            <NavLink to="/patrimoine" className={navClass}>
              Patrimoine oral
            </NavLink>
            <NavLink to="/doublons" className={navClass}>
              Doublons
            </NavLink>
            <NavLink to="/explorateur" className={navClass}>
              Base MongoDB
            </NavLink>
          </nav>
        </header>

        <main className="main-content">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/familles" element={<FamiliesPage />} />
            <Route path="/personnes" element={<SearchPersons />} />
            <Route path="/search" element={<SearchPersons />} />
            <Route path="/genealogie" element={<GenealogyPage />} />
            <Route path="/patrimoine" element={<PatrimoinePage />} />
            <Route path="/doublons" element={<DoublonsPage />} />
            <Route path="/explorateur" element={<DbExplorerPage />} />
          </Routes>
        </main>

        <footer className="footer">
          Projet P19 – IFT533 NoSQL · Interface React servie par l&apos;API Laravel
        </footer>
      </div>
    </BrowserRouter>
  );
}

export default App;
