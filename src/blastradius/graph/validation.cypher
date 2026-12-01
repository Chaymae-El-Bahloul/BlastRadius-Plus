// 1. Auto-dépendances : attendu 0
MATCH (p:Package)-[r:DEPENDS_ON]->(p) RETURN count(r);

// 2. Relations en double : attendu 0
MATCH (a:Package)-[r:DEPENDS_ON]->(b:Package)
WITH a, b, count(r) AS n WHERE n > 1
RETURN count(*);

// 3. Nœuds incomplets ou hors npm : attendu 0
MATCH (p:Package)
WHERE p.package_id IS NULL OR p.name IS NULL
   OR p.ecosystem IS NULL OR p.ecosystem <> 'npm'
RETURN count(p);

// 4. Paquets isolés : comparer au calcul sur les Parquet
MATCH (p:Package) WHERE NOT (p)-[:DEPENDS_ON]-() RETURN count(p);
