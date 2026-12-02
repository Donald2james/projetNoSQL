import React, { useCallback, useEffect, useState } from "react";
import { apiRequest, buildQuery } from "../api";

export default function DbExplorerPage() {
  const [dbName, setDbName] = useState("genealogie_db");
  const [collections, setCollections] = useState([]);
  const [selectedCol, setSelectedCol] = useState("");
  const [filterText, setFilterText] = useState("");
  const [appliedFilter, setAppliedFilter] = useState("");
  const [skip, setSkip] = useState(0);
  const limit = 15;
  const [docsData, setDocsData] = useState({ total: 0, items: [] });
  const [expandedId, setExpandedId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const loadCollections = useCallback(async () => {
    setError(null);
    try {
      const res = await apiRequest("/api/explorer/collections");
      setDbName(res.database || "genealogie_db");
      setCollections(res.collections || []);
      if (res.collections?.length > 0) {
        setSelectedCol((prev) => prev || res.collections[0].name);
      }
    } catch (err) {
      setError(err.message);
    }
  }, []);

  const loadDocuments = useCallback(
    async (colName, customSkip = skip, filterVal = appliedFilter) => {
      if (!colName) return;
      setLoading(true);
      setError(null);
      try {
        const res = await apiRequest(
          `/api/explorer/collections/${encodeURIComponent(colName)}${buildQuery({
            filter: filterVal,
            limit,
            skip: customSkip,
          })}`
        );
        setDocsData(res);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    },
    [skip, appliedFilter]
  );

  useEffect(() => {
    loadCollections();
  }, [loadCollections]);

  useEffect(() => {
    if (selectedCol) {
      loadDocuments(selectedCol, skip, appliedFilter);
    }
  }, [selectedCol, skip, appliedFilter, loadDocuments]);

  const currentColMeta = collections.find((c) => c.name === selectedCol);
  const columns = Array.from(
    new Set(
      (docsData.items || []).flatMap((doc) => Object.keys(doc || {})).slice(0, 24)
    )
  ).slice(0, 7);

  const formatCell = (val) => {
    if (val === null || val === undefined) return "–";
    if (typeof val === "object") {
      const str = JSON.stringify(val);
      return str.length > 48 ? `${str.slice(0, 48)}…` : str;
    }
    const str = String(val);
    return str.length > 48 ? `${str.slice(0, 48)}…` : str;
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Explorateur NoSQL ({dbName})</h1>
          <p className="page-desc">
            Interface visuelle type phpMyAdmin pour parcourir les collections MongoDB, leurs index et leurs documents JSON.
          </p>
        </div>
        <a
          href="http://localhost:7474/"
          target="_blank"
          rel="noopener noreferrer"
          className="btn btn-accent"
          style={{ textDecoration: "none" }}
        >
          Ouvrir Neo4j Browser (Graphe) ↗
        </a>
      </div>

      {error && <div className="alert alert-err">Erreur : {error}</div>}

      <div className="tabs">
        {collections.map((c) => (
          <button
            key={c.name}
            className={`tab-btn ${selectedCol === c.name ? "active" : ""}`}
            onClick={() => {
              setSelectedCol(c.name);
              setSkip(0);
              setExpandedId(null);
            }}
          >
            {c.name} ({c.count})
          </button>
        ))}
      </div>

      {currentColMeta && (
        <div className="card">
          <div className="page-header" style={{ marginBottom: "0.65rem" }}>
            <h3 style={{ margin: 0 }}>
              Collection <code>{currentColMeta.name}</code> — {currentColMeta.count} document(s)
            </h3>
            <span className="stat-label">
              Index : {currentColMeta.indexes.map((i) => i.name).join(", ")}
            </span>
          </div>

          <form
            className="form-grid"
            onSubmit={(e) => {
              e.preventDefault();
              setSkip(0);
              setAppliedFilter(filterText);
            }}
          >
            <div className="field" style={{ gridColumn: "1 / span 2" }}>
              <label>Filtre MongoDB JSON (optionnel)</label>
              <input
                placeholder='Ex. {"famille_id": "F0001"} ou {"statut": "en_attente"}'
                value={filterText}
                onChange={(e) => setFilterText(e.target.value)}
              />
            </div>
            <button type="submit" className="btn" disabled={loading}>
              {loading ? "Chargement…" : "Appliquer le filtre"}
            </button>
            {appliedFilter && (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => {
                  setFilterText("");
                  setAppliedFilter("");
                  setSkip(0);
                }}
              >
                Réinitialiser
              </button>
            )}
          </form>
        </div>
      )}

      <div className="card">
        <h3>Documents ({docsData.total})</h3>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                {columns.map((col) => (
                  <th key={col}>{col}</th>
                ))}
                <th>JSON</th>
              </tr>
            </thead>
            <tbody>
              {docsData.items.map((doc, idx) => {
                const rowId = doc._id ?? idx;
                const isExpanded = expandedId === rowId;
                return (
                  <React.Fragment key={rowId}>
                    <tr>
                      {columns.map((col) => (
                        <td key={col}>
                          {col === "_id" ? <code>{formatCell(doc[col])}</code> : formatCell(doc[col])}
                        </td>
                      ))}
                      <td>
                        <button
                          className="btn btn-sm btn-secondary"
                          onClick={() => setExpandedId(isExpanded ? null : rowId)}
                        >
                          {isExpanded ? "Masquer" : "Voir JSON"}
                        </button>
                      </td>
                    </tr>
                    {isExpanded && (
                      <tr>
                        <td colSpan={columns.length + 1} style={{ background: "#faf8f4" }}>
                          <pre
                            style={{
                              margin: 0,
                              fontSize: "0.82rem",
                              overflowX: "auto",
                              whiteSpace: "pre-wrap",
                            }}
                          >
                            {JSON.stringify(doc, null, 2)}
                          </pre>
                        </td>
                      </tr>
                    )}
                  </React.Fragment>
                );
              })}
              {docsData.items.length === 0 && !loading && (
                <tr>
                  <td colSpan={Math.max(columns.length + 1, 2)} style={{ color: "var(--muted)" }}>
                    Aucun document trouvé.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        <div className="pagination">
          <span>
            Affichage {docsData.total === 0 ? 0 : skip + 1}–{Math.min(skip + limit, docsData.total)} sur{" "}
            {docsData.total}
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
              disabled={skip + limit >= docsData.total}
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
