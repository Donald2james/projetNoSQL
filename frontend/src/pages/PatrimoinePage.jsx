import React, { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { apiRequest, buildQuery } from "../api";

export default function PatrimoinePage() {
  const [searchParams] = useSearchParams();
  const [tab, setTab] = useState("recits");

  const [filters, setFilters] = useState({
    q: "",
    famille_id: searchParams.get("famille_id") || "",
    type: "",
    region: "",
  });
  const [skip, setSkip] = useState(0);
  const limit = 12;
  const [recitsData, setRecitsData] = useState({ total: 0, items: [] });
  const [selectedRecit, setSelectedRecit] = useState(null);
  const [newRecit, setNewRecit] = useState({
    titre: "",
    type: "recit",
    langue: "français",
    region: "",
    famille_id: "",
    auteur_id: "",
    contenu: "",
  });

  const [docsData, setDocsData] = useState({ total: 0, items: [] });
  const [docFilters, setDocFilters] = useState({ personne_id: "", famille_id: "" });
  const [newDoc, setNewDoc] = useState({
    nom: "",
    type: "acte",
    chemin_fichier: "",
    personne_id: "",
    famille_id: "",
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);

  const loadRecits = useCallback(
    async (customSkip = skip) => {
      setLoading(true);
      setError(null);
      try {
        const res = await apiRequest(
          `/api/patrimoine/recits${buildQuery({ ...filters, limit, skip: customSkip })}`
        );
        setRecitsData(res);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    },
    [filters, skip]
  );

  const loadDocuments = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest(
        `/api/patrimoine/documents${buildQuery({ ...docFilters, limit: 20 })}`
      );
      setDocsData(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [docFilters]);

  useEffect(() => {
    if (tab === "recits") loadRecits(skip);
    else loadDocuments();
  }, [tab, loadRecits, loadDocuments, skip]);

  const inspectRecit = async (recitId) => {
    setError(null);
    try {
      const detail = await apiRequest(`/api/patrimoine/recits/${encodeURIComponent(recitId)}`);
      setSelectedRecit(detail);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCreateRecit = async (e) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      const created = await apiRequest("/api/patrimoine/recits", {
        method: "POST",
        body: JSON.stringify(newRecit),
      });
      setNotice(`Récit "${created.titre}" (${created._id}) enregistré.`);
      setNewRecit({
        titre: "",
        type: "recit",
        langue: "français",
        region: "",
        famille_id: "",
        auteur_id: "",
        contenu: "",
      });
      setSkip(0);
      loadRecits(0);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCreateDoc = async (e) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      const created = await apiRequest("/api/patrimoine/documents", {
        method: "POST",
        body: JSON.stringify(newDoc),
      });
      setNotice(`Document "${created.nom}" (${created._id}) enregistré.`);
      setNewDoc({ nom: "", type: "acte", chemin_fichier: "", personne_id: "", famille_id: "" });
      loadDocuments();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Patrimoine oral &amp; Archives (Q5)</h1>
          <p className="page-desc">
            Consultez et enrichissez les récits, contes, chants, témoignages et documents liés aux familles.
          </p>
        </div>
      </div>

      <div className="tabs">
        <button className={`tab-btn ${tab === "recits" ? "active" : ""}`} onClick={() => setTab("recits")}>
          Récits oraux ({recitsData.total})
        </button>
        <button className={`tab-btn ${tab === "documents" ? "active" : ""}`} onClick={() => setTab("documents")}>
          Documents d&apos;archives
        </button>
      </div>

      {error && <div className="alert alert-err">Erreur : {error}</div>}
      {notice && <div className="alert alert-ok">{notice}</div>}

      {tab === "recits" ? (
        <>
          <div className="card">
            <h3>Rechercher un récit (index plein texte MongoDB)</h3>
            <form
              className="form-grid"
              onSubmit={(e) => {
                e.preventDefault();
                setSkip(0);
                loadRecits(0);
              }}
            >
              <div className="field">
                <label>Mots-clés (plein texte)</label>
                <input
                  placeholder="Ex. baobab, ancêtre…"
                  value={filters.q}
                  onChange={(e) => setFilters((p) => ({ ...p, q: e.target.value }))}
                />
              </div>
              <div className="field">
                <label>Famille (ID)</label>
                <input
                  placeholder="Ex. F0001"
                  value={filters.famille_id}
                  onChange={(e) => setFilters((p) => ({ ...p, famille_id: e.target.value }))}
                />
              </div>
              <div className="field">
                <label>Type</label>
                <select value={filters.type} onChange={(e) => setFilters((p) => ({ ...p, type: e.target.value }))}>
                  <option value="">Tous</option>
                  <option value="recit">Récit</option>
                  <option value="conte">Conte</option>
                  <option value="chant">Chant</option>
                  <option value="temoignage">Témoignage</option>
                </select>
              </div>
              <div className="field">
                <label>Région</label>
                <input
                  value={filters.region}
                  onChange={(e) => setFilters((p) => ({ ...p, region: e.target.value }))}
                />
              </div>
              <button type="submit" className="btn" disabled={loading}>
                {loading ? "Recherche…" : "Filtrer"}
              </button>
            </form>
          </div>

          {selectedRecit && (
            <div className="card" style={{ borderColor: "var(--accent)" }}>
              <div className="page-header" style={{ marginBottom: "0.5rem" }}>
                <h2 style={{ margin: 0 }}>
                  {selectedRecit.titre} <span className="badge badge-neutral">{selectedRecit.type}</span>
                </h2>
                <button className="btn btn-sm btn-secondary" onClick={() => setSelectedRecit(null)}>
                  Fermer
                </button>
              </div>
              <p className="page-desc">
                Langue : <strong>{selectedRecit.langue}</strong> | Région :{" "}
                <strong>{selectedRecit.region || "–"}</strong> | Famille :{" "}
                <strong>{selectedRecit.famille_id || "–"}</strong>
              </p>
              <p style={{ whiteSpace: "pre-line", lineHeight: 1.55 }}>{selectedRecit.contenu}</p>
              {selectedRecit.personnes_details && selectedRecit.personnes_details.length > 0 && (
                <div>
                  <strong>Personnes associées :</strong>{" "}
                  {selectedRecit.personnes_details.map((p) => `${p.prenom} ${p.nom} (${p._id})`).join(", ")}
                </div>
              )}
            </div>
          )}

          <div className="card">
            <h3>Récits trouvés ({recitsData.total})</h3>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Titre</th>
                    <th>Type</th>
                    <th>Langue</th>
                    <th>Région</th>
                    <th>Famille</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {recitsData.items.map((r) => (
                    <tr key={r._id}>
                      <td>
                        <code>{r._id}</code>
                      </td>
                      <td>
                        <strong>{r.titre}</strong>
                      </td>
                      <td>
                        <span className="badge badge-neutral">{r.type}</span>
                      </td>
                      <td>{r.langue}</td>
                      <td>{r.region || "–"}</td>
                      <td>
                        <code>{r.famille_id || "–"}</code>
                      </td>
                      <td>
                        <button className="btn btn-sm btn-secondary" onClick={() => inspectRecit(r._id)}>
                          Lire
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="pagination">
              <span>
                Affichage {recitsData.total === 0 ? 0 : skip + 1}–{Math.min(skip + limit, recitsData.total)} sur{" "}
                {recitsData.total}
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
                  disabled={skip + limit >= recitsData.total}
                  onClick={() => setSkip((s) => s + limit)}
                >
                  Suivant
                </button>
              </div>
            </div>
          </div>

          <div className="card">
            <h3>Enregistrer un nouveau récit oral</h3>
            <form onSubmit={handleCreateRecit}>
              <div className="form-grid">
                <div className="field">
                  <label>Titre *</label>
                  <input
                    required
                    value={newRecit.titre}
                    onChange={(e) => setNewRecit((p) => ({ ...p, titre: e.target.value }))}
                  />
                </div>
                <div className="field">
                  <label>Type</label>
                  <select
                    value={newRecit.type}
                    onChange={(e) => setNewRecit((p) => ({ ...p, type: e.target.value }))}
                  >
                    <option value="recit">Récit</option>
                    <option value="conte">Conte</option>
                    <option value="chant">Chant</option>
                    <option value="temoignage">Témoignage</option>
                  </select>
                </div>
                <div className="field">
                  <label>Langue</label>
                  <input
                    value={newRecit.langue}
                    onChange={(e) => setNewRecit((p) => ({ ...p, langue: e.target.value }))}
                  />
                </div>
                <div className="field">
                  <label>Région</label>
                  <input
                    value={newRecit.region}
                    onChange={(e) => setNewRecit((p) => ({ ...p, region: e.target.value }))}
                  />
                </div>
                <div className="field">
                  <label>Famille (ID)</label>
                  <input
                    placeholder="Ex. F0001"
                    value={newRecit.famille_id}
                    onChange={(e) => setNewRecit((p) => ({ ...p, famille_id: e.target.value }))}
                  />
                </div>
                <div className="field">
                  <label>Auteur (ID Personne)</label>
                  <input
                    placeholder="Ex. P000001"
                    value={newRecit.auteur_id}
                    onChange={(e) => setNewRecit((p) => ({ ...p, auteur_id: e.target.value }))}
                  />
                </div>
              </div>
              <div className="field" style={{ marginTop: "0.75rem" }}>
                <label>Contenu du récit *</label>
                <textarea
                  required
                  rows={3}
                  value={newRecit.contenu}
                  onChange={(e) => setNewRecit((p) => ({ ...p, contenu: e.target.value }))}
                />
              </div>
              <button type="submit" className="btn btn-accent" style={{ marginTop: "0.75rem" }}>
                Enregistrer le récit
              </button>
            </form>
          </div>
        </>
      ) : (
        <>
          <div className="grid-2">
            <div className="card">
              <h3>Filtrer les documents</h3>
              <form
                className="form-grid"
                onSubmit={(e) => {
                  e.preventDefault();
                  loadDocuments();
                }}
              >
                <div className="field">
                  <label>ID Personne</label>
                  <input
                    value={docFilters.personne_id}
                    onChange={(e) => setDocFilters((p) => ({ ...p, personne_id: e.target.value }))}
                  />
                </div>
                <div className="field">
                  <label>ID Famille</label>
                  <input
                    value={docFilters.famille_id}
                    onChange={(e) => setDocFilters((p) => ({ ...p, famille_id: e.target.value }))}
                  />
                </div>
                <button type="submit" className="btn">
                  Filtrer
                </button>
              </form>
            </div>

            <div className="card">
              <h3>Ajouter un document</h3>
              <form className="form-grid" onSubmit={handleCreateDoc}>
                <div className="field">
                  <label>Nom *</label>
                  <input
                    required
                    value={newDoc.nom}
                    onChange={(e) => setNewDoc((p) => ({ ...p, nom: e.target.value }))}
                  />
                </div>
                <div className="field">
                  <label>Type</label>
                  <input
                    value={newDoc.type}
                    onChange={(e) => setNewDoc((p) => ({ ...p, type: e.target.value }))}
                  />
                </div>
                <div className="field">
                  <label>Chemin / URL *</label>
                  <input
                    required
                    placeholder="/archives/acte.pdf"
                    value={newDoc.chemin_fichier}
                    onChange={(e) => setNewDoc((p) => ({ ...p, chemin_fichier: e.target.value }))}
                  />
                </div>
                <div className="field">
                  <label>Famille ID</label>
                  <input
                    value={newDoc.famille_id}
                    onChange={(e) => setNewDoc((p) => ({ ...p, famille_id: e.target.value }))}
                  />
                </div>
                <button type="submit" className="btn btn-accent">
                  Ajouter
                </button>
              </form>
            </div>
          </div>

          <div className="card">
            <h3>Documents enregistrés ({docsData.total})</h3>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Nom</th>
                    <th>Type</th>
                    <th>Chemin</th>
                    <th>Famille</th>
                    <th>Personne</th>
                  </tr>
                </thead>
                <tbody>
                  {docsData.items.map((d) => (
                    <tr key={d._id}>
                      <td>
                        <code>{d._id}</code>
                      </td>
                      <td>{d.nom}</td>
                      <td>{d.type}</td>
                      <td>
                        <code>{d.chemin_fichier}</code>
                      </td>
                      <td>{d.famille_id || "–"}</td>
                      <td>{d.personne_id || "–"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
