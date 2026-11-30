-- Query 1: dependency edges (0.1 % sample of npm versions)
SELECT DISTINCT r.Name AS source_name, d.Name AS target_name
FROM `bigquery-public-data.deps_dev_v1.NPMRequirementsLatest` AS r TABLESAMPLE SYSTEM (0.1 PERCENT)
CROSS JOIN UNNEST(r.Dependencies) AS d;

-- Query 2: npm vulnerabilities
SELECT a.SourceID AS advisory_id, p.Name AS name, a.Severity AS severity,
       a.CVSS3Score AS cvss3_score, a.Disclosed AS disclosed
FROM `bigquery-public-data.deps_dev_v1.AdvisoriesLatest` AS a
CROSS JOIN UNNEST(a.Packages) AS p
WHERE p.System = 'NPM';