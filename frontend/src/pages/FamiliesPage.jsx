import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiRequest, buildQuery } from "../api";

export default function FamiliesPage() {
  const navigate = useNavigate();
  const [filters, setFilters] = useState({ nom: "", region: "" });
  const [skip, setSkip] = useState(0);
  const limit = 12;
  const [data, setData] = useState({ total: 0, items: [] });
  const [selected, setSelected] = useState(null);
  const [createForm, setCreateForm] = useState({ nom: "", region: "", origine: "", description: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);

  const fetchFamilies = useCallback(
    async (customSkip = skip) => {
      setLoading(true);
      setError(null);
      try {
        const res = await apiRequest(
          `/api/familles${buildQuery({ ...filters, limit, skip: customSkip })}`
        );
        setData(res);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    },
    [filters, skip]
  );

  useEffect(() => {
    fetchFamilies(skip);
  }, [fetchFamilies, skip]);

  const handleInspect = async (familleId) => {
    setError(null);
    try {
      const detail = await apiRequest(`/api/familles/${encodeURIComponent(familleId)}`);
      setSelected(detail);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      const created = await apiRequest("/api/familles", {
        method: "POST",
        body: JSON.stringify(createForm),
      });
      setNotice(`Famille "${created.nom}" (${created._id}) créée et synchronisée avec Neo4j.`);
      setCreateForm({ nom: "", region: "", origine: "", description: "" });
      setSkip(0);
      fetchFamilies(0);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Familles &amp; Lignées</h1>
          <p className="page-desc">
            Parcourez les familles enregistrées, consultez leurs compteurs (membres et récits) ou créez une nouvelle lignée.
          </p>
        </div>
      </div>

      {error && <div className="alert alert-err">Erreur : {error}</div>}
      {notice && <div className="alert alert-ok">{notice}</div>}

      <div className="grid-2">
        <div className="card">
          <h3>Rechercher une famille</h3>
          <form
            className="form-grid"
            onSubmit={(e) => {
              e.preventDefault();
              setSkip(0);
              fetchFamilies(0);
            }}
          >
            <div className="field">
              <label>Nom de famille</label>
              <input
                placeholder="Ex. Ndongo…"
                value={filters.nom}
                onChange={(e) => setFilters((p) => ({ ...p, nom: e.target.value }))}
              />
            </div>
            <div className="field">
              <label>Région</label>
              <input
                placeholder="Ex. Centre, Littoral…"
                value={filters.region}
                onChange={(e) => setFilters((p) => ({ ...p, region: e.target.value }))}
              />
            </div>
            <button type="submit" className="btn" disabled={loading}>
              {loading ? "Chargement…" : "Filtrer"}
            </button>
          </form>
        </div>

        <div className="card">
          <h3>Nouvelle famille</h3>
          <form className="form-grid" onSubmit={handleCreate}>
            <div className="field">
              <label>Nom *</label>
              <input
                required
                value={createForm.nom}
                onChange={(e) => setCreateForm((p) => ({ ...p, nom: e.target.value }))}
              />
            </div>
            <div className="field">
              <label>Région</label>
              <input
                value={createForm.region}
                onChange={(e) => setCreateForm((p) => ({ ...p, region: e.target.value }))}
              />
            </div>
            <div className="field">
              <label>Origine</label>
              <input
                value={createForm.origine}
                onChange={(e) => setCreateForm((p) => ({ ...p, origine: e.target.value }))}
              />
            </div>
            <button type="submit" className="btn btn-accent">
              Créer
            </button>
          </form>
        </div>
      </div>

      {selected && (
        <div className="card" style={{ borderColor: "var(--primary)" }}>
          <div className="page-header" style={{ marginBottom: "0.5rem" }}>
            <h2 style={{ margin: 0 }}>
              Famille {selected.nom} <span className="badge badge-neutral">{selected._id}</span>
            </h2>
            <button className="btn btn-secondary btn-sm" onClick={() => setSelected(null)}>
              Fermer
            </button>
          </div>
          <p className="page-desc">
            Région : <strong>{selected.region || "Non précisée"}</strong> — Origine :{" "}
            <strong>{selected.origine || "Non précisée"}</strong>
          </p>
          {selected.description && <p>{selected.description}</p>}
          <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", marginTop: "0.75rem" }}>
            <span className="badge badge-ok">{selected.nb_membres} membre(s) actif(s)</span>
            <span className="badge badge-warn">{selected.nb_recits} récit(s) oraux</span>
            <button
              className="btn btn-sm"
              onClick={() => navigate(`/personnes?famille_id=${encodeURIComponent(selected._id)}`)}
            >
              Voir les membres
            </button>
            <button
              className="btn btn-sm btn-accent"
              onClick={() => navigate(`/patrimoine?famille_id=${encodeURIComponent(selected._id)}`)}
            >
              Voir les récits
            </button>
          </div>
        </div>
      )}

      <div className="card">
        <h3>Liste des familles ({data.total})</h3>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Nom</th>
                <th>Région</th>
                <th>Origine</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((f) => (
                <tr key={f._id}>
                  <td>
                    <code>{f._id}</code>
                  </td>
                  <td>
                    <strong>{f.nom}</strong>
                  </td>
                  <td>{f.region || "–"}</td>
                  <td>{f.origine || "–"}</td>
                  <td>
                    <button className="btn btn-sm btn-secondary" onClick={() => handleInspect(f._id)}>
                      Détails
                    </button>
                  </td>
                </tr>
              ))}
              {data.items.length === 0 && !loading && (
                <tr>
                  <td colSpan={5} style={{ textAlign: "center", color: "var(--muted)" }}>
                    Aucune famille trouvée.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        <div className="pagination">
          <span>
            Affichage {data.total === 0 ? 0 : skip + 1}–{Math.min(skip + limit, data.total)} sur {data.total}
          </span>
          <div style={{ display: "flex", gap: "0.5rem" }}>
            <button
              className="btn btn-sm btn-secondary"
              disabled={skip === 0}
              onClick={() => setSkip((s) => Math.max(0, s - limit))}
            >
              Précédent
            </button>
            <button
              className="btn btn-sm btn-secondary"
              disabled={skip + limit >= data.total}
              onClick={() => setSkip((s) => s + limit)}
            >
              Suivant
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
