import React, { useCallback, useEffect, useState } from "react";
import { apiRequest } from "../api";

export default function Dashboard() {
  const [health, setHealth] = useState(null);
  const [sync, setSync] = useState(null);
  const [analytique, setAnalytique] = useState(null);
  const [syncResult, setSyncResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [runningSync, setRunningSync] = useState(false);
  const [error, setError] = useState(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [h, s, a] = await Promise.all([
        apiRequest("/api/health"),
        apiRequest("/api/synchronisation/status"),
        apiRequest("/api/analytique"),
      ]);
      setHealth(h);
      setSync(s);
      setAnalytique(a);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleRunSync = async () => {
    setRunningSync(true);
    setSyncResult(null);
    setError(null);
    try {
      const res = await apiRequest("/api/synchronisation/run", { method: "POST" });
      setSyncResult(res);
      const updatedSync = await apiRequest("/api/synchronisation/status");
      setSync(updatedSync);
    } catch (err) {
      setError(err.message);
    } finally {
      setRunningSync(false);
    }
  };

  const genList = analytique?.A1_taille_moyenne_par_generation || [];
  const maxGenPersonnes = Math.max(1, ...genList.map((g) => g.total_personnes || 0));
  const regionsList = analytique?.A3_recits_par_region || [];
  const maxRegionRecits = Math.max(1, ...regionsList.map((r) => r.nombre_recits || 0));
  const depth = analytique?.A2_profondeur_arbres_neo4j || {};

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Tableau de bord &amp; Analytique (E6)</h1>
          <p className="page-desc">
            État en direct de Laravel, du replica set MongoDB, du graphe Neo4j et des statistiques patrimoniales.
          </p>
        </div>
        <button className="btn btn-secondary" onClick={loadAll} disabled={loading}>
          {loading ? "Actualisation…" : "Actualiser"}
        </button>
      </div>

      {error && <div className="alert alert-err">Erreur : {error}</div>}
      {syncResult && (
        <div className="alert alert-ok">
          Synchronisation exécutée : {syncResult.traites} traités, {syncResult.erreurs} erreur(s) sur{" "}
          {syncResult.total_lus} événement(s).
        </div>
      )}

      <div className="grid-3">
        <div className="card">
          <h3>Santé des services</h3>
          {health ? (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
              <div>
                Backend Laravel :{" "}
                <span className={`badge ${health.laravel?.ok ? "badge-ok" : "badge-err"}`}>
                  {health.laravel?.ok ? "Opérationnel" : "Hors service"}
                </span>
              </div>
              <div>
                MongoDB ({health.mongodb?.setName || "rs0"}) :{" "}
                <span className={`badge ${health.mongodb?.ok ? "badge-ok" : "badge-err"}`}>
                  {health.mongodb?.ok ? "Primaire actif" : "Erreur"}
                </span>
              </div>
              <div>
                Neo4j 5 :{" "}
                <span className={`badge ${health.neo4j?.ok ? "badge-ok" : "badge-err"}`}>
                  {health.neo4j?.ok ? "Connecté" : "Erreur"}
                </span>
              </div>
              {Array.isArray(health.mongodb?.hosts) && (
                <div className="stat-label">Nœuds : {health.mongodb.hosts.join(", ")}</div>
              )}
            </div>
          ) : (
            <p className="stat-label">Chargement…</p>
          )}
        </div>

        <div className="card">
          <h3>File Outbox (MongoDB → Neo4j)</h3>
          {sync ? (
            <div>
              <div style={{ display: "flex", gap: "0.6rem", flexWrap: "wrap", marginBottom: "0.85rem" }}>
                <span className="badge badge-warn">En attente : {sync.en_attente}</span>
                <span className="badge badge-ok">Traités : {sync.traite}</span>
                <span className="badge badge-err">Erreurs : {sync.erreur}</span>
              </div>
              <button className="btn btn-sm" onClick={handleRunSync} disabled={runningSync}>
                {runningSync ? "Reprise en cours…" : "Relancer la synchronisation"}
              </button>
            </div>
          ) : (
            <p className="stat-label">Chargement…</p>
          )}
        </div>

        <div className="card">
          <h3>A2 — Profondeur des arbres (Neo4j)</h3>
          {analytique ? (
            <div>
              <div className="stat-value">
                {depth.profondeur_moyenne ?? "–"} <span style={{ fontSize: "1rem" }}>générations (moy.)</span>
              </div>
              <div className="stat-label">
                Min : {depth.profondeur_min ?? "–"} | Max : {depth.profondeur_max ?? "–"} | Familles analysées :{" "}
                {depth.familles_analysees ?? 0}
              </div>
            </div>
          ) : (
            <p className="stat-label">Chargement…</p>
          )}
        </div>
      </div>

      {analytique && (
        <div className="grid-2">
          <div className="card">
            <h3>A1 — Personnes &amp; taille moyenne par génération</h3>
            {genList.map((g) => (
              <div key={g.generation} className="bar-row">
                <span className="bar-label">{g.generation}</span>
                <div className="bar-track">
                  <div
                    className="bar-fill"
                    style={{ width: `${Math.round((g.total_personnes / maxGenPersonnes) * 100)}%` }}
                  />
                </div>
                <span style={{ minWidth: "120px", textAlign: "right" }}>
                  {g.total_personnes} pers. (moy. {g.taille_moyenne_famille})
                </span>
              </div>
            ))}
          </div>

          <div className="card">
            <h3>A3 — Récits par région</h3>
            {regionsList.map((r) => (
              <div key={r.region} className="bar-row">
                <span className="bar-label">{r.region}</span>
                <div className="bar-track">
                  <div
                    className="bar-fill"
                    style={{
                      width: `${Math.round((r.nombre_recits / maxRegionRecits) * 100)}%`,
                      background: "var(--accent)",
                    }}
                  />
                </div>
                <span style={{ minWidth: "70px", textAlign: "right" }}>{r.nombre_recits} récits</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {analytique?.A4_recits_par_type_et_langue && (
        <div className="card">
          <h3>A4 — Répartition des récits par type et langue</h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Type</th>
                  <th>Langue</th>
                  <th>Nombre de récits</th>
                </tr>
              </thead>
              <tbody>
                {analytique.A4_recits_par_type_et_langue.map((item, idx) => (
                  <tr key={idx}>
                    <td>
                      <span className="badge badge-neutral">{item.type || "–"}</span>
                    </td>
                    <td>{item.langue || "Non précisée"}</td>
                    <td>{item.nombre}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
