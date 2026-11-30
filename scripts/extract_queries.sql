-- Requête 1 : arêtes de dépendances npm (échantillon de développement)
-- L'export CSV de la console est plafonné : 151 698 lignes sur 1 217 765.
SELECT DISTINCT r.Name AS source_name, d.Name AS target_name
FROM `bigquery-public-data.deps_dev_v1.NPMRequirements` AS r TABLESAMPLE SYSTEM (0.1 PERCENT)
CROSS JOIN UNNEST(r.Dependencies) AS d;

-- Requête 2 : avis GitHub (GHSA) npm, 8 502 lignes, avec la gravité GitHub
SELECT a.SourceID AS advisory_id, p.Name AS name, a.GitHubSeverity AS severity,
       a.CVSS3Score AS cvss3_score, a.Disclosed AS disclosed
FROM `bigquery-public-data.deps_dev_v1.AdvisoriesLatest` AS a
CROSS JOIN UNNEST(a.Packages) AS p
WHERE p.System = 'NPM' AND a.SourceID LIKE 'GHSA-%';