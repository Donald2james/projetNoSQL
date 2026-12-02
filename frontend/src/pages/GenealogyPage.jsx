import React, { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { apiRequest, buildQuery } from "../api";

function LayeredTreeSvg({ rootId, items, mode }) {
  if (!items || items.length === 0) return null;

  const isAsc = mode === "ascendants";
  const levelsMap = new Map();
  levelsMap.set(0, [{ id: rootId, nom: "Cible", prenom: rootId, isRoot: true }]);

  items.forEach((item) => {
    const gen = item.generation || 1;
    if (!levelsMap.has(gen)) levelsMap.set(gen, []);
    levelsMap.get(gen).push(item);
  });

  const sortedGens = Array.from(levelsMap.keys()).sort((a, b) => (isAsc ? b - a : a - b));
  const rowHeight = 95;
  const colWidth = 175;
  const maxCols = Math.max(...sortedGens.map((g) => levelsMap.get(g).length), 1);
  const width = Math.max(720, maxCols * colWidth + 60);
  const height = sortedGens.length * rowHeight + 40;

  const positions = [];
  sortedGens.forEach((gen, rowIdx) => {
    const rowItems = levelsMap.get(gen);
    const totalW = rowItems.length * colWidth;
    const startX = (width - totalW) / 2 + colWidth / 2;
    rowItems.forEach((node, idx) => {
      positions.push({
        ...node,
        gen,
        x: startX + idx * colWidth,
        y: 50 + rowIdx * rowHeight,
      });
    });
  });

  const rootPos = positions.find((p) => p.isRoot);

  return (
    <div className="graph-box">
      <svg width={width} height={height} role="img" aria-label="Graphe généalogique">
        <defs>
          <marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto">
            <path d="M0,0 L0,6 L7,3 z" fill="#b86b2b" />
          </marker>
        </defs>

        {rootPos &&
          positions
            .filter((p) => !p.isRoot && p.gen === 1)
            .map((p) => (
              <line
                key={`edge-${p.id}`}
                x1={isAsc ? p.x : rootPos.x}
                y1={isAsc ? p.y + 22 : rootPos.y + 22}
                x2={isAsc ? rootPos.x : p.x}
                y2={isAsc ? rootPos.y - 22 : p.y - 22}
                stroke="#b86b2b"
                strokeWidth="1.8"
                markerEnd="url(#arrow)"
              />
            ))}

        {positions.map((node, i) => (
          <g key={`${node.id}-${i}`} transform={`translate(${node.x}, ${node.y})`}>
            <rect
              x="-76"
              y="-22"
              width="152"
              height="44"
              rx="10"
              fill={node.isRoot ? "#1f4e43" : "#ffffff"}
              stroke={node.isRoot ? "#1f4e43" : "#b86b2b"}
              strokeWidth={node.isRoot ? "2" : "1.5"}
            />
            <text
              x="0"
              y="-3"
              textAnchor="middle"
              fontSize="12"
              fontWeight="700"
              fill={node.isRoot ? "#ffffff" : "#1f2933"}
            >
              {node.isRoot ? node.id : `${node.prenom || ""} ${node.nom || ""}`.trim().slice(0, 20)}
            </text>
            <text
              x="0"
              y="13"
              textAnchor="middle"
              fontSize="10.5"
              fill={node.isRoot ? "#d8ebe5" : "#5b6770"}
            >
              {node.isRoot
                ? "Personne sélectionnée"
                : `${node.id} · Gén. ${node.gen}${node.annee_naissance ? ` (${node.annee_naissance})` : ""}`}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}

function PathSvg({ noeuds, relations }) {
  if (!noeuds || noeuds.length === 0) return null;
  const stepX = 195;
  const width = Math.max(700, noeuds.length * stepX + 40);
  const height = 140;

  return (
    <div className="graph-box">
      <svg width={width} height={height} role="img" aria-label="Chemin de parenté">
        {noeuds.map((n, idx) => {
          const x = 110 + idx * stepX;
          const y = 70;
          const rel = relations[idx];
          return (
            <g key={n.id}>
              {idx < noeuds.length - 1 && (
                <>
                  <line
                    x1={x + 76}
                    y1={y}
                    x2={x + stepX - 76}
                    y2={y}
                    stroke="#b86b2b"
                    strokeWidth="2"
                  />
                  <text
                    x={x + stepX / 2}
                    y={y - 10}
                    textAnchor="middle"
                    fontSize="10"
                    fontWeight="700"
                    fill="#b86b2b"
                  >
                    {rel}
                  </text>
                </>
              )}
              <rect
                x={x - 76}
                y={y - 24}
                width="152"
                height="48"
                rx="10"
                fill={idx === 0 || idx === noeuds.length - 1 ? "#1f4e43" : "#ffffff"}
                stroke="#1f4e43"
                strokeWidth="1.6"
              />
              <text
                x={x}
                y={y - 4}
                textAnchor="middle"
                fontSize="12"
                fontWeight="700"
                fill={idx === 0 || idx === noeuds.length - 1 ? "#fff" : "#1f2933"}
              >
                {`${n.prenom || ""} ${n.nom || ""}`.trim().slice(0, 20)}
              </text>
              <text
                x={x}
                y={y + 13}
                textAnchor="middle"
                fontSize="10.5"
                fill={idx === 0 || idx === noeuds.length - 1 ? "#d8ebe5" : "#5b6770"}
              >
                {n.id}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export default function GenealogyPage() {
  const [searchParams] = useSearchParams();
  const [mode, setMode] = useState("ascendants");
  const [personId, setPersonId] = useState(searchParams.get("id") || "P000090");
  const [p2Id, setP2Id] = useState("P000095");
  const [depth, setDepth] = useState(4);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const runQuery = useCallback(
    async (targetMode = mode, targetP1 = personId, targetP2 = p2Id, targetDepth = depth) => {
      setLoading(true);
      setError(null);
      try {
        let data;
        if (targetMode === "ascendants") {
          data = await apiRequest(
            `/api/genealogie/${encodeURIComponent(targetP1)}/ascendants${buildQuery({ generations: targetDepth })}`
          );
        } else if (targetMode === "descendants") {
          data = await apiRequest(
            `/api/genealogie/${encodeURIComponent(targetP1)}/descendants${buildQuery({ generations: targetDepth })}`
          );
        } else if (targetMode === "cousins") {
          data = await apiRequest(
            `/api/genealogie/${encodeURIComponent(targetP1)}/cousins${buildQuery({ degre: targetDepth })}`
          );
        } else if (targetMode === "ancetre") {
          data = await apiRequest(
            `/api/genealogie/ancetre-commun${buildQuery({ p1: targetP1, p2: targetP2 })}`
          );
        } else {
          data = await apiRequest(
            `/api/genealogie/lien${buildQuery({ p1: targetP1, p2: targetP2 })}`
          );
        }
        setResult(data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    },
    [mode, personId, p2Id, depth]
  );

  useEffect(() => {
    runQuery("ascendants", personId, p2Id, 4);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const switchMode = (newMode) => {
    setMode(newMode);
    const defaultDepth = newMode === "descendants" ? 6 : newMode === "cousins" ? 1 : 4;
    setDepth(defaultDepth);
    setResult(null);
    runQuery(newMode, personId, p2Id, defaultDepth);
  };

  const needsTwoPersons = mode === "ancetre" || mode === "lien";

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Arbre généalogique &amp; Graphe Neo4j (Q1–Q4, Q8)</h1>
          <p className="page-desc">
            Explorez visuellement les ascendants, descendants, cousins, ancêtres communs et plus courts chemins de parenté.
          </p>
        </div>
      </div>

      <div className="tabs">
        <button className={`tab-btn ${mode === "ascendants" ? "active" : ""}`} onClick={() => switchMode("ascendants")}>
          Q1 – Ascendants
        </button>
        <button className={`tab-btn ${mode === "descendants" ? "active" : ""}`} onClick={() => switchMode("descendants")}>
          Q2 – Descendants
        </button>
        <button className={`tab-btn ${mode === "cousins" ? "active" : ""}`} onClick={() => switchMode("cousins")}>
          Q3 – Cousins
        </button>
        <button className={`tab-btn ${mode === "ancetre" ? "active" : ""}`} onClick={() => switchMode("ancetre")}>
          Q4 – Ancêtre commun
        </button>
        <button className={`tab-btn ${mode === "lien" ? "active" : ""}`} onClick={() => switchMode("lien")}>
          Q8 – Lien de parenté
        </button>
      </div>

      <div className="card">
        <form
          className="form-grid"
          onSubmit={(e) => {
            e.preventDefault();
            runQuery(mode, personId, p2Id, depth);
          }}
        >
          <div className="field">
            <label>{needsTwoPersons ? "Personne 1 (ID)" : "ID Personne"}</label>
            <input required value={personId} onChange={(e) => setPersonId(e.target.value)} placeholder="Ex. P000090" />
          </div>

          {needsTwoPersons ? (
            <div className="field">
              <label>Personne 2 (ID)</label>
              <input required value={p2Id} onChange={(e) => setP2Id(e.target.value)} placeholder="Ex. P000095" />
            </div>
          ) : (
            <div className="field">
              <label>{mode === "cousins" ? "Degré (1–5)" : "Générations (1–10)"}</label>
              <input
                type="number"
                min={1}
                max={mode === "cousins" ? 5 : 10}
                value={depth}
                onChange={(e) => setDepth(Number(e.target.value))}
              />
            </div>
          )}

          <button type="submit" className="btn" disabled={loading}>
            {loading ? "Calcul Neo4j…" : "Exécuter la requête"}
          </button>
        </form>
      </div>

      {error && <div className="alert alert-err">Erreur : {error}</div>}

      {result && (mode === "ascendants" || mode === "descendants") && (
        <div className="card">
          <h3>
            {mode === "ascendants" ? "Ascendants" : "Descendants"} de {result.personne_id} ({result.total})
          </h3>
          <LayeredTreeSvg rootId={result.personne_id} items={result.items} mode={mode} />
          <div className="table-wrap" style={{ marginTop: "1rem" }}>
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Nom &amp; Prénom</th>
                  <th>Sexe</th>
                  <th>Année naiss.</th>
                  <th>Génération</th>
                </tr>
              </thead>
              <tbody>
                {result.items.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <code>{item.id}</code>
                    </td>
                    <td>
                      {item.prenom} {item.nom}
                    </td>
                    <td>{item.sexe}</td>
                    <td>{item.annee_naissance || "–"}</td>
                    <td>
                      <span className="badge badge-neutral">Gén. {item.generation}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {result && mode === "cousins" && (
        <div className="card">
          <h3>
            Cousins au degré {result.degre} de {result.personne_id} ({result.total})
          </h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Nom &amp; Prénom</th>
                  <th>Sexe</th>
                  <th>Année naiss.</th>
                </tr>
              </thead>
              <tbody>
                {result.items.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <code>{item.id}</code>
                    </td>
                    <td>
                      {item.prenom} {item.nom}
                    </td>
                    <td>{item.sexe}</td>
                    <td>{item.annee_naissance || "–"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {result && mode === "ancetre" && (
        <div className="card">
          <h3>
            Ancêtres communs entre {result.p1} et {result.p2}
          </h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Nom &amp; Prénom</th>
                  <th>Année naiss.</th>
                  <th>Distance à {result.p1}</th>
                  <th>Distance à {result.p2}</th>
                  <th>Distance totale</th>
                </tr>
              </thead>
              <tbody>
                {(result.ancetres_communs || []).map((a) => (
                  <tr key={a.id}>
                    <td>
                      <code>{a.id}</code>
                    </td>
                    <td>
                      {a.prenom} {a.nom}
                    </td>
                    <td>{a.annee_naissance || "–"}</td>
                    <td>{a.dist1}</td>
                    <td>{a.dist2}</td>
                    <td>
                      <span className="badge badge-ok">{a.distance_totale} saut(s)</span>
                    </td>
                  </tr>
                ))}
                {(result.ancetres_communs || []).length === 0 && (
                  <tr>
                    <td colSpan={6} style={{ color: "var(--muted)" }}>
                      Aucun ancêtre commun trouvé.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {result && mode === "lien" && (
        <div className="card">
          <h3>
            Chemin le plus court entre {result.p1} et {result.p2}
          </h3>
          {result.trouve ? (
            <>
              <p className="page-desc" style={{ marginBottom: "0.75rem" }}>
                Lien trouvé avec une distance de <strong>{result.distance}</strong> relation(s).
              </p>
              <PathSvg noeuds={result.noeuds} relations={result.relations} />
            </>
          ) : (
            <p className="stat-label">Aucun chemin de parenté trouvé dans un rayon de 12 sauts.</p>
          )}
        </div>
      )}
    </div>
  );
}
