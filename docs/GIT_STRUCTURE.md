# Structure Git : qui crée et possède quoi

Chaque dossier a **une propriétaire**. Elle seule le modifie. Une autre personne ne touche à un dossier qui n'est pas le sien que par Pull Request relue par sa propriétaire.

## 1. Propriété des dossiers

| Dossier / fichier | Propriétaire | Relue par |
|---|---|---|
| `src/blastradius/ingestion/` | Khadija | Samah |
| `src/blastradius/processing/` | Khadija | Samah |
| `data/` (+ `data/README.md`) | Khadija | Samah |
| `notebooks/01_exploration_donnees/` | Khadija | Samah |
| `tests/ingestion/`, `tests/processing/` | Khadija | Samah |
| `scripts/` (téléchargements, utilitaires) | Khadija | Samah |
| `src/blastradius/__init__.py` | Samah | Khadija |
| `src/blastradius/graph/` | Samah | Chaymae |
| `src/blastradius/strategies/` | Samah | Chaymae |
| `src/blastradius/simulation/` | Samah | Chaymae |
| `notebooks/02_graphe_metriques/`, `notebooks/03_simulations/` | Samah | Chaymae |
| `tests/graph/`, `tests/strategies/`, `tests/simulation/` | Samah | Chaymae |
| `results/` | Samah | Chaymae |
| `docker-compose.yml`, `requirements.txt`, `.env.example` | Samah | Khadija |
| `src/blastradius/api/` | Chaymae | Khadija |
| `frontend/` | Chaymae | Khadija |
| `tests/api/` | Chaymae | Khadija |
| `docs/demo/`, `docs/dashboard/` | Chaymae | Khadija |
| `README.md`, `docs/TASKS.md`, `docs/GIT_STRUCTURE.md`, `docs/images/` | Toutes (petites PR) | Une autre personne |

Circuit de relecture : Khadija → Samah → Chaymae → Khadija.

## 2. Arborescence complète annotée

```
blastradius-plus/
├── .github/
│   ├── CODEOWNERS                      # relectrices automatiques
│   └── pull_request_template.md
├── data/                               # Khadija
│   ├── raw/                            # non versionné
│   ├── processed/                      # non versionné
│   └── README.md
├── src/blastradius/
│   ├── __init__.py                     # Samah
│   ├── ingestion/                      # Khadija : osv.py, depsdev.py, scorecard.py
│   ├── processing/                     # Khadija : clean.py, schema.py, to_parquet.py
│   ├── graph/                          # Samah : loader.py, metrics.py, queries.cypher
│   ├── strategies/                     # Samah : centrality.py, popularity.py, risk.py, random_pick.py
│   ├── simulation/                     # Samah : cascade.py, patch.py, montecarlo.py
│   └── api/                            # Chaymae : main.py, schemas.py, routes/
├── frontend/                           # Chaymae : src/, public/, package.json
├── notebooks/
│   ├── 01_exploration_donnees/         # Khadija
│   ├── 02_graphe_metriques/            # Samah
│   └── 03_simulations/                 # Samah
├── tests/
│   ├── ingestion/  processing/         # Khadija
│   ├── graph/  strategies/  simulation/   # Samah
│   └── api/                            # Chaymae
├── results/                            # Samah : JSON des simulations
├── scripts/                            # Khadija
├── docs/
│   ├── TASKS.md  GIT_STRUCTURE.md
│   ├── images/                         # schémas SVG et figures
│   ├── dashboard/index.html            # tableau de bord interactif (GitHub Pages)
│   └── demo/                           # Chaymae : captures, vidéo de secours
├── docker-compose.yml  requirements.txt  .env.example  .gitignore
├── README.md  LICENSE
```

## 3. Commandes de création (Git Bash, Linux, macOS)

À lancer **à la racine du dépôt**, sur sa propre branche.

**Khadija**
```bash
mkdir -p src/blastradius/ingestion src/blastradius/processing data/raw data/processed \
  notebooks/01_exploration_donnees tests/ingestion tests/processing scripts
touch src/blastradius/ingestion/__init__.py src/blastradius/processing/__init__.py \
  data/raw/.gitkeep data/processed/.gitkeep
```

**Samah**
```bash
mkdir -p src/blastradius/graph src/blastradius/strategies src/blastradius/simulation \
  notebooks/02_graphe_metriques notebooks/03_simulations \
  tests/graph tests/strategies tests/simulation results
touch src/blastradius/__init__.py src/blastradius/graph/__init__.py \
  src/blastradius/strategies/__init__.py src/blastradius/simulation/__init__.py results/.gitkeep
```

**Chaymae**
```bash
mkdir -p src/blastradius/api/routes frontend/src frontend/public tests/api docs/demo
touch src/blastradius/api/__init__.py src/blastradius/api/routes/__init__.py docs/demo/.gitkeep
```

> Sous PowerShell, utilisez Git Bash ou créez les dossiers à la main. Git ne suit pas les dossiers vides : le `.gitkeep` ou le `__init__.py` est obligatoire.

## 4. Mise en route (une seule fois)

1. **Samah** copie le kit dans le dépôt, puis :
   ```bash
   git checkout -b develop
   git add .
   git commit -m "chore: kit de départ (README, docs, docker, structure)"
   git push -u origin develop
   ```
2. Sur GitHub : protéger `main` (Settings → Branches → exiger une Pull Request).
3. **Khadija** et **Chaymae** récupèrent `develop` :
   ```bash
   git fetch && git checkout develop && git pull
   ```
4. Chacune crée sa branche de travail :
   ```bash
   git checkout -b feature/ingestion      # Khadija
   git checkout -b feature/graph          # Samah
   git checkout -b feature/api            # Chaymae
   ```

## 5. Cycle de travail quotidien

```bash
git checkout develop && git pull                 # se mettre à jour
git checkout feature/<nom> && git merge develop  # récupérer le travail des autres
# ... travailler dans SES dossiers ...
git add src/blastradius/ingestion/
git commit -m "feat(ingestion): lecture du dump OSV npm"
git push -u origin feature/<nom>
# puis ouvrir une Pull Request vers develop sur GitHub
```

Messages de commit : `feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, avec un périmètre facultatif (`feat(graph): ...`).

`develop` est fusionné dans `main` uniquement aux jalons : J1, J2, J3 et le rendu final.

## 6. Relectures automatiques : `.github/CODEOWNERS`

Remplacez les pseudos par les vrais comptes GitHub. Ici, le « propriétaire » du fichier est la **relectrice** du dossier.

```
# Relecture du code de Khadija par Samah
/src/blastradius/ingestion/    @pseudo-samah
/src/blastradius/processing/   @pseudo-samah
/data/                         @pseudo-samah
/scripts/                      @pseudo-samah

# Relecture du code de Samah par Chaymae
/src/blastradius/graph/        @pseudo-chaymae
/src/blastradius/strategies/   @pseudo-chaymae
/src/blastradius/simulation/   @pseudo-chaymae
/results/                      @pseudo-chaymae

# Relecture du code de Chaymae par Khadija
/src/blastradius/api/          @pseudo-khadija
/frontend/                     @pseudo-khadija
```

## 7. Éviter les conflits

- Une branche = une fonctionnalité courte (quelques jours). Les longues branches créent les conflits.
- `git merge develop` dans sa branche **avant** d'ouvrir une PR.
- Les formats d'échange (Parquet, JSON de simulation, endpoints) sont dans [`TASKS.md`](TASKS.md) §2 : on ne les change qu'après accord de l'équipe, en prévenant dans le groupe.
- Jamais de `git push --force` sur `develop` ou `main`.
- Jamais de données, de mots de passe ni de fichier `.env` dans Git.
