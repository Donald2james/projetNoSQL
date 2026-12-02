import React, { useCallback, useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { apiRequest, buildQuery } from "../api";

export default function SearchPersons() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    nom: "",
    prenom: "",
    lieu: "",
    famille_id: searchParams.get("famille_id") || "",
  });
  const [skip, setSkip] = useState(0);
  const limit = 15;
  const [data, setData] = useState({ total: 0, items: [] });
  const [selected, setSelected] = useState(null);
  const [editBio, setEditBio] = useState("");
  const [createForm, setCreateForm] = useState({
    nom: "",
    prenom: "",
    sexe: "M",
    date_naissance: "",
    lieu_naissance: "",
    famille_id: "",
  });
  const [relForm, setRelForm] = useState({
    type: "PARENT_DE",
    source_id: "",
    cible_id: "",
    date_union: "",
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);

  const loadPersons = useCallback(
    async (customSkip = skip) => {
      setLoading(true);
      setError(null);
      try {
        const res = await apiRequest(
          `/api/personnes${buildQuery({ ...form, limit, skip: customSkip })}`
        );
        setData(res);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    },
    [form, skip]
  );

  useEffect(() => {
    loadPersons(skip);
  }, [loadPersons, skip]);

  const inspectPerson = async (personId) => {
    setError(null);
    try {
      const detail = await apiRequest(`/api/personnes/${encodeURIComponent(personId)}`);
      setSelected(detail);
      setEditBio(detail.biographie || "");
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCreatePerson = async (e) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      const created = await apiRequest("/api/personnes", {
        method: "POST",
        body: JSON.stringify(createForm),
      });
      setNotice(`Personne ${created.prenom} ${created.nom} (${created._id}) créée et synchronisée.`);
      setCreateForm({ nom: "", prenom: "", sexe: "M", date_naissance: "", lieu_naissance: "", famille_id: "" });
      loadPersons(0);
      setSkip(0);
    } catch (err) {
      setError(err.message);
    }
  };

  const handlePatchBio = async (e) => {
    e.preventDefault();
    if (!selected) return;
    setError(null);
    setNotice(null);
    try {
      const updated = await apiRequest(`/api/personnes/${encodeURIComponent(selected._id)}`, {
        method: "PATCH",
        body: JSON.stringify({ biographie: editBio, version: selected.version }),
      });
      setNotice(`Fiche mise à jour (version ${updated.version}).`);
      await inspectPerson(selected._id);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCreateRelation = async (e) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      await apiRequest("/api/personnes/relations", {
        method: "POST",
        body: JSON.stringify(relForm),
      });
      setNotice(`Relation ${relForm.type} créée (${relForm.source_id} → ${relForm.cible_id}).`);
      if (selected && (selected._id === relForm.source_id || selected._id === relForm.cible_id)) {
        inspectPerson(selected._id);
      }
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Personnes &amp; Recherche multicritère (Q6)</h1>
          <p className="page-desc">
            Recherchez dans les 50 000+ personnes indexées, consultez leurs liens Neo4j ou modifiez une fiche (E5).
          </p>
        </div>
      </div>

      {error && <div className="alert alert-err">Erreur : {error}</div>}
      {notice && <div className="alert alert-ok">{notice}</div>}

      <div className="card">
        <h3>Recherche multicritère</h3>
        <form
          className="form-grid"
          onSubmit={(e) => {
            e.preventDefault();
            setSkip(0);
            loadPersons(0);
          }}
        >
          <div className="field">
            <label>Nom</label>
            <input
              placeholder="Préfixe (ex. Ndi…)"
              value={form.nom}
              onChange={(e) => setForm((p) => ({ ...p, nom: e.target.value }))}
            />
          </div>
          <div className="field">
            <label>Prénom</label>
            <input
              placeholder="Préfixe…"
              value={form.prenom}
              onChange={(e) => setForm((p) => ({ ...p, prenom: e.target.value }))}
            />
          </div>
          <div className="field">
            <label>Lieu de naissance</label>
            <input
              placeholder="Ex. Yaoundé…"
              value={form.lieu}
              onChange={(e) => setForm((p) => ({ ...p, lieu: e.target.value }))}
            />
          </div>
          <div className="field">
            <label>ID Famille</label>
            <input
              placeholder="Ex. F0001"
              value={form.famille_id}
              onChange={(e) => setForm((p) => ({ ...p, famille_id: e.target.value }))}
            />
          </div>
          <button type="submit" className="btn" disabled={loading}>
            {loading ? "Recherche…" : "Rechercher"}
          </button>
        </form>
      </div>

      {selected && (
        <div className="card" style={{ borderColor: "var(--primary)" }}>
          <div className="page-header" style={{ marginBottom: "0.5rem" }}>
            <h2 style={{ margin: 0 }}>
              {selected.prenom} {selected.nom}{" "}
              <span className="badge badge-neutral">{selected._id}</span>{" "}
              <span className="badge badge-ok">v{selected.version}</span>
            </h2>
            <div style={{ display: "flex", gap: "0.5rem" }}>
              <button
                className="btn btn-sm btn-accent"
                onClick={() => navigate(`/genealogie?id=${encodeURIComponent(selected._id)}`)}
              >
                Voir dans l&apos;arbre
              </button>
              <button className="btn btn-sm btn-secondary" onClick={() => setSelected(null)}>
                Fermer
              </button>
            </div>
          </div>

          <p className="page-desc">
            Sexe : <strong>{selected.sexe}</strong> | Naissance :{" "}
            <strong>{selected.date_naissance || selected.annee_naissance || "–"}</strong> à{" "}
            <strong>{selected.lieu_naissance || "–"}</strong> | Famille :{" "}
            <strong>{selected.famille_id || "–"}</strong>
          </p>

          <div className="grid-3" style={{ marginTop: "0.85rem" }}>
            <div>
              <strong>Parents (Neo4j)</strong>
              <div className="pill-list" style={{ marginTop: "0.35rem" }}>
                {(selected.liens?.parents || []).map((p) => (
                  <button key={p.id} className="pill-btn" onClick={() => inspectPerson(p.id)}>
                    {p.prenom} {p.nom} ({p.id})
                  </button>
                ))}
                {(selected.liens?.parents || []).length === 0 && <span className="stat-label">Aucun</span>}
              </div>
            </div>
            <div>
              <strong>Enfants (Neo4j)</strong>
              <div className="pill-list" style={{ marginTop: "0.35rem" }}>
                {(selected.liens?.enfants || []).map((p) => (
                  <button key={p.id} className="pill-btn" onClick={() => inspectPerson(p.id)}>
                    {p.prenom} {p.nom} ({p.id})
                  </button>
                ))}
                {(selected.liens?.enfants || []).length === 0 && <span className="stat-label">Aucun</span>}
              </div>
            </div>
            <div>
              <strong>Conjoints (Neo4j)</strong>
              <div className="pill-list" style={{ marginTop: "0.35rem" }}>
                {(selected.liens?.conjoints || []).map((p) => (
                  <button key={p.id} className="pill-btn" onClick={() => inspectPerson(p.id)}>
                    {p.prenom} {p.nom} ({p.id})
                  </button>
                ))}
                {(selected.liens?.conjoints || []).length === 0 && <span className="stat-label">Aucun</span>}
              </div>
            </div>
          </div>

          <form onSubmit={handlePatchBio} style={{ marginTop: "1rem" }}>
            <div className="field">
              <label>Biographie (mise à jour avec verrouillage optimiste v{selected.version})</label>
              <textarea rows={2} value={editBio} onChange={(e) => setEditBio(e.target.value)} />
            </div>
            <button type="submit" className="btn btn-sm" style={{ marginTop: "0.5rem" }}>
              Enregistrer la biographie
            </button>
          </form>
        </div>
      )}

      <div className="card">
        <h3>Résultats ({data.total})</h3>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Nom &amp; Prénom</th>
                <th>Sexe</th>
                <th>Naissance</th>
                <th>Lieu</th>
                <th>Famille</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((p) => (
                <tr key={p._id}>
                  <td>
                    <code>{p._id}</code>
                  </td>
                  <td>
                    <strong>
                      {p.prenom} {p.nom}
                    </strong>
                  </td>
                  <td>{p.sexe}</td>
                  <td>{p.date_naissance || p.annee_naissance || "–"}</td>
                  <td>{p.lieu_naissance || "–"}</td>
                  <td>
                    <code>{p.famille_id || "–"}</code>
                  </td>
                  <td style={{ display: "flex", gap: "0.4rem" }}>
                    <button className="btn btn-sm btn-secondary" onClick={() => inspectPerson(p._id)}>
                      Fiche
                    </button>
                    <button
                      className="btn btn-sm"
                      onClick={() => navigate(`/genealogie?id=${encodeURIComponent(p._id)}`)}
                    >
                      Arbre
                    </button>
                  </td>
                </tr>
              ))}
              {data.items.length === 0 && !loading && (
                <tr>
                  <td colSpan={7} style={{ textAlign: "center", color: "var(--muted)" }}>
                    Aucune personne trouvée.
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

      <div className="grid-2">
        <div className="card">
          <h3>Créer une personne</h3>
          <form className="form-grid" onSubmit={handleCreatePerson}>
            <div className="field">
              <label>Nom *</label>
              <input
                required
                value={createForm.nom}
                onChange={(e) => setCreateForm((p) => ({ ...p, nom: e.target.value }))}
              />
            </div>
            <div className="field">
              <label>Prénom *</label>
              <input
                required
                value={createForm.prenom}
                onChange={(e) => setCreateForm((p) => ({ ...p, prenom: e.target.value }))}
              />
            </div>
            <div className="field">
              <label>Sexe</label>
              <select
                value={createForm.sexe}
                onChange={(e) => setCreateForm((p) => ({ ...p, sexe: e.target.value }))}
              >
                <option value="M">M</option>
                <option value="F">F</option>
              </select>
            </div>
            <div className="field">
              <label>Date de naissance</label>
              <input
                placeholder="YYYY-MM-DD"
                value={createForm.date_naissance}
                onChange={(e) => setCreateForm((p) => ({ ...p, date_naissance: e.target.value }))}
              />
            </div>
            <div className="field">
              <label>Lieu de naissance</label>
              <input
                value={createForm.lieu_naissance}
                onChange={(e) => setCreateForm((p) => ({ ...p, lieu_naissance: e.target.value }))}
              />
            </div>
            <div className="field">
              <label>Famille (ID)</label>
              <input
                placeholder="Ex. F0001"
                value={createForm.famille_id}
                onChange={(e) => setCreateForm((p) => ({ ...p, famille_id: e.target.value }))}
              />
            </div>
            <button type="submit" className="btn btn-accent">
              Ajouter la personne
            </button>
          </form>
        </div>

        <div className="card">
          <h3>Lier deux personnes (Neo4j)</h3>
          <form className="form-grid" onSubmit={handleCreateRelation}>
            <div className="field">
              <label>Type de relation</label>
              <select
                value={relForm.type}
                onChange={(e) => setRelForm((p) => ({ ...p, type: e.target.value }))}
              >
                <option value="PARENT_DE">PARENT_DE (Source est parent de Cible)</option>
                <option value="MARIE_A">MARIE_A (Union)</option>
              </select>
            </div>
            <div className="field">
              <label>Source ID *</label>
              <input
                required
                placeholder="Ex. P000001"
                value={relForm.source_id}
                onChange={(e) => setRelForm((p) => ({ ...p, source_id: e.target.value }))}
              />
            </div>
            <div className="field">
              <label>Cible ID *</label>
              <input
                required
                placeholder="Ex. P000090"
                value={relForm.cible_id}
                onChange={(e) => setRelForm((p) => ({ ...p, cible_id: e.target.value }))}
              />
            </div>
            {relForm.type === "MARIE_A" && (
              <div className="field">
                <label>Date d&apos;union</label>
                <input
                  placeholder="YYYY-MM-DD"
                  value={relForm.date_union}
                  onChange={(e) => setRelForm((p) => ({ ...p, date_union: e.target.value }))}
                />
              </div>
            )}
            <button type="submit" className="btn">
              Créer le lien
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
