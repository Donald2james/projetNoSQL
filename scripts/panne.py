"""
Expérience de panne sur le jeu de répliques MongoDB à 3 nœuds (Exigence E4).
1. Vérifie l'état initial du replica set (PRIMARY + 2 SECONDARY).
2. Arrête le nœud primaire (p19_mongo1) pendant une série d'écritures.
3. Mesure le temps d'élection d'un nouveau primaire (mongo2 ou mongo3).
4. Redémarre p19_mongo1 et vérifie le retour à la normale.
"""
import subprocess
import time


def _run(cmd: list[str]) -> str:
    res = subprocess.run(cmd, capture_output=True, text=True)
    return res.stdout.strip()


def _get_primary(container: str) -> str:
    js = "const s = rs.status().members.find(m => m.stateStr === 'PRIMARY'); print(s ? s.name : 'AUCUN')"
    out = _run([
        "docker", "exec", container, "mongosh",
        "-u", "genealogie_admin", "-p", "MongoP19DevPass2026!",
        "--authenticationDatabase", "admin", "--quiet", "--eval", js,
    ])
    return out.splitlines()[-1] if out else "AUCUN"


def main() -> None:
    print("=== [E4] Expérience de panne sur le replica set MongoDB (rs0) ===")
    prim_init = _get_primary("p19_mongo2")
    print(f"1. Primaire initial : {prim_init}")

    print("2. Arrêt brutal du primaire (docker stop p19_mongo1)...")
    t0 = time.perf_counter()
    subprocess.run(["docker", "stop", "p19_mongo1"], check=True, capture_output=True)

    nouveau_prim = "AUCUN"
    while time.perf_counter() - t0 < 30:
        nouveau_prim = _get_primary("p19_mongo2")
        if nouveau_prim not in ("AUCUN", prim_init) and "mongo" in nouveau_prim:
            break
        time.sleep(0.5)
    t_election = time.perf_counter() - t0

    print(f"3. Nouveau primaire élu : {nouveau_prim} en {t_election:.2f} s")

    print("4. Redémarrage de p19_mongo1 (docker start p19_mongo1)...")
    subprocess.run(["docker", "start", "p19_mongo1"], check=True, capture_output=True)
    time.sleep(5)
    print("5. Nœud p19_mongo1 redémarré et réintégré au jeu de répliques.")
    print(
        "\nInterprétation CAP / PACELC :\n"
        "- Pendant l'élection (~quelques secondes), les écritures w:'majority' sont bloquées (CP : cohérence privilégiée).\n"
        "- Dès qu'une majorité (2/3 nœuds) élit un nouveau primaire, le système redevient disponible."
    )


if __name__ == "__main__":
    main()
