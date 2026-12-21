# BlastRadius+ : audit API et frontend (tâche de Chaymae)

**Vu** : frontend (zip), `main.py`, `routes.py`, `data_source.py`, `real_source.py`, `mock_data.py`,
`test_real_source.py`. **Non vu** : `schemas.py`, `graph/`, `simulation/`, `strategies/`, les Parquet.

## 1. Les 10 vérifications (état d'origine, puis correction)

| Point | Constat | Correction |
|---|---|---|
| Routes et real_source.py | **Jamais importé** : mocks ou `results/*.json` | Utilisé si `BLASTRADIUS_DATA` est défini, sans repli |
| Chemins des Parquet | Configurables (`BLASTRADIUS_DATA`), défaut `data/processed_v2` relatif au dossier de lancement | Inchangé |
| Identifiants nœuds / arêtes | **Différents** : nœuds `npm:x`, arêtes `x` | `npm:x` des deux côtés |
| Identifiants frontend / API | Simulation en noms courts ; `npm:lodash` donnait 404 sur les mocks | Corrigé |
| Nulls et Pydantic | real_source produit des `null` ; `schemas.py` non vu | **À vérifier** |
| Format Top Risk | `main.py` masquait la route du routeur : objet `{rows}` au lieu d'un tableau si `metrics.parquet` existe | Déplacé vers `/api/top-risk/pagerank` |
| Endpoints avec données réelles | Non testés sur vos Parquet | À lancer |
| JSON statiques | Masquaient les erreurs de l'API | Démo seulement avec `VITE_DEMO=1` |
| Simulations | Calculées dans le navigateur | `POST /api/simulate` |
| Vues principales | Budgets réels 0,1 % affichés « 0 % » | Corrigé ; 6 vues OK sur un jeu d'essai |

## 2. À coordonner avant de fusionner

- **`/api/top-risk/pagerank`** : si quelqu'un lit l'ancien format `{rows, total, levels}`, adapter son appel.
- **`results/*.json`** : ils sont ignorés quand `BLASTRADIUS_DATA` est défini.
- **`schemas.py`** : `security`, `scorecard`, `latest_version`, `fixed_version`, `severity` doivent accepter
  `None` ; vérifier aussi `median_delay` et `p90_delay` (dépend de `simulation/patch.py`).
- « Compromis » inclut l'origine dans les mocks mais pas dans `real_source.py`.

## 3. Limites restantes

- La fiche API renvoie encore `dependencies` et `dependents` en noms courts (le frontend ne les utilise pas).
- `/api/graph` est un sous-graphe (top 40 + 3 dépendants) : les « directs » comptés à l'écran sur ce graphe sont partiels.
- Aucun test HTTP n'existait, d'où le branchement manquant non détecté.
- Une erreur sur un des 5 appels principaux bloque toutes les vues.
- Des valeurs de l'API sont insérées via `innerHTML` sans échappement.

## 4. Contrats attendus

`?` = peut être null (proposition à valider). Scores, probabilités et budgets entre 0 et 1.

| Endpoint | Réponse |
|---|---|
| `GET /api/graph` | `{nodes:[{id, name, risk_score?, dependents_transitive:int}], edges:[{source, target}]}` |
| `GET /api/top-risk?limit=5` | `[{id, name, risk_score, dependents_direct, dependents_transitive, vulnerability?, security?}]`, trié décroissant |
| `GET /api/strategies/compare?p=0.3&seed=42&runs=30` | `{p, seed, runs, curves:[{strategy, points:[{budget, protection, ci_low, ci_high}]}]}` avec `weighted_risk`, `centrality`, `popularity`, `random` |
| `GET /api/patch-diffusion?package=npm%3Alodash&q=0.3&seed=42` | `{package, q, seed, n_adopters, median_delay?, p90_delay?, delays:[number?]}` |
| `GET /api/vulnerabilities?limit=5` | `[{pkg, cve, severity, fix}]` (aussi acceptés : `package`, `vuln_id`, `fixed_version`) |
| `POST /api/simulate` avec `{strategy, budget, p, seed, runs, origin}` | `{audited:[id], mean_compromised_without_audit, mean_compromised_with_audit, protection, ci_low, ci_high, timeline:[[id]]}` |
| `GET /api/packages/{id}` | `{id, name, risk_score?, vulnerabilities:[{vuln_id, severity?, fixed_version?}]}` ; 404 si inconnu |

Règle commune : le même `id`, caractère pour caractère, dans tous les endpoints.

## 5. Lancer

```bash
# données réelles (Linux/macOS ; PowerShell : $env:BLASTRADIUS_DATA="data/processed_v2")
BLASTRADIUS_DATA=data/processed_v2 uvicorn blastradius.api.main:app --app-dir src --port 8001
cd frontend && npm install && npm run dev
BASE_URL=http://127.0.0.1:8001 pytest tests/api -v
```

Si `npm:lodash` n'existe pas dans vos données : définir `VITE_PATCH_PACKAGE` et `PATCH_PACKAGE`.

## 6. Ce qui a été exécuté

Les modules non fournis ont été remplacés par des doublures simplifiées, avec 5 paquets fictifs.
Cela vérifie le branchement et les formats, **pas** les calculs ni vos données.

- Mode réel : 9 tests de contrat passent, les 6 vues s'affichent.
- Mode démo de l'API : 8 passent, `test_no_mock_data` échoue (attendu).
- `test_real_source.py` : 4 passent ; `test_correctif` échoue à cause de la doublure de `simulation/patch.py`.

## 7. Validation sur donnees reelles (21/12/2026)

27 tests API reussis, dont les 9 tests de contrat sur les donnees reelles.
