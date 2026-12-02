import React, { useCallback, useEffect, useState } from "react";
import { apiRequest, buildQuery } from "../api";

export default function DoublonsPage() {
  const [statut, setStatut] = useState("en_attente");
  const [data, setData] = useState({ total: 0, items: [] });
  const [detectInfo, setDetectInfo] = useState(null);
  const [loading, setLoading] = useState(false);
  const [detecting, setDetecting] = useState(false);
  const [mergingId, setMergingId] = useState(null);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);

  const loadDoublons = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest(`/api/doublons${buildQuery({ statut, limit: 30 })}`);
      setData(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [statut]);

  useEffect(() => {
    loadDoublons();
  }, [loadDoublons]);

  const handleDetect = async () => {
    setDetecting(true);
    setError(null);
    setNotice(null);
    try {
      const res = await apiRequest("/api/doublons/detecter", { method: "POST" });
      setDetectInfo(res);
      setNotice(
        `Analyse terminée : ${res.paires_analysees} paire(s) analysée(s), ${res.doublons_enregistres} doublon(s) enregistré(s).`
      );
      loadDoublons();
    } catch (err) {
      setError(err.message);
    } finally {
      setDetecting(false);
    }
  };

  const handleMerge = async (d) => {
    setMergingId(d._id);
    setError(null);
    setNotice(null);
    try {
      // Récupère la version courante de la personne source pour appliquer le verrouillage optimiste E5
      const sourceDetail = await apiRequest(`/api/personnes/${encodeURIComponent(d.personne_2_id)}`);
      const res = await apiRequest("/api/doublons/fusionner", {
        method: "POST",
        body: JSON.stringify({
          source_id: d.personne_2_id,
          cible_id: d.personne_1_id,
          version_source: sourceDetail.version ?? 1,
        }),
      });
      setNotice(
        `Fusion réussie : ${res.source_id} → ${res.cible_id} (nouvelle version source : ${res.nouvelle_version_source}).`
      );
      loadDoublons();
    } catch (err) {
      setError(err.message);
    } finally {
      setMergingId(null);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Détection &amp; Fusion des doublons (Q7 + E5)</h1>
          <p className="page-desc">
            Détectez les doublons probables (MongoDB + parents communs Neo4j) et fusionnez-les avec contrôle de version optimiste.
          </p>
        </div>
        <button className="btn btn-accent" onClick={handleDetect} disabled={detecting}>
          {detecting ? "Analyse MongoDB + Neo4j…" : "Lancer la détection (Q7)"}
        </button>
      </div>

      {error && <div className="alert alert-err">Erreur : {error}</div>}
      {notice && <div className="alert alert-ok">{notice}</div>}
      {detectInfo && (
        <div className="card">
          <strong>Dernière exécution :</strong> {detectInfo.paires_analysees} paire(s) analysée(s),{" "}
          {detectInfo.doublons_enregistres} doublon(s) enregistrés ou mis à jour.
        </div>
      )}

      <div className="tabs">
        <button
          className={`tab-btn ${statut === "en_attente" ? "active" : ""}`}
          onClick={() => setStatut("en_attente")}
        >
          En attente
        </button>
        <button
          className={`tab-btn ${statut === "fusionne" ? "active" : ""}`}
          onClick={() => setStatut("fusionne")}
        >
          Fusionnés
        </button>
        <button className={`tab-btn ${statut === "" ? "active" : ""}`} onClick={() => setStatut("")}>
          Tous
        </button>
      </div>

      <div className="card">
        <h3>Doublons détectés ({data.total})</h3>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Personne cible (1)</th>
                <th>Personne source (2)</th>
                <th>Score</th>
                <th>Critères</th>
                <th>Statut</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((d) => (
                <tr key={d._id}>
                  <td>
                    <code>{d._id}</code>
                  </td>
                  <td>
                    <code>{d.personne_1_id}</code>
                  </td>
                  <td>
                    <code>{d.personne_2_id}</code>
                  </td>
                  <td>
                    <span className={`badge ${d.score_similarite >= 0.9 ? "badge-err" : "badge-warn"}`}>
                      {Math.round((d.score_similarite || 0) * 100)} %
                    </span>
                  </td>
                  <td>{(d.criteres || []).join(", ")}</td>
                  <td>
                    <span className={`badge ${d.statut === "fusionne" ? "badge-ok" : "badge-warn"}`}>
                      {d.statut}
                    </span>
                  </td>
                  <td>
                    {d.statut === "en_attente" ? (
                      <button
                        className="btn btn-sm"
                        disabled={mergingId === d._id}
                        onClick={() => handleMerge(d)}
                      >
                        {mergingId === d._id ? "Fusion…" : "Fusionner (E5)"}
                      </button>
                    ) : (
                      <span className="stat-label">Déjà fusionné</span>
                    )}
                  </td>
                </tr>
              ))}
              {data.items.length === 0 && !loading && (
                <tr>
                  <td colSpan={7} style={{ textAlign: "center", color: "var(--muted)" }}>
                    Aucun doublon pour ce filtre.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
