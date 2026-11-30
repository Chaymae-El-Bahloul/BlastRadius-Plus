from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F

spark = SparkSession.builder.appName("blastradius-qualite").master("local[*]").getOrCreate()
spark.sparkContext.setLogLevel("WARN")
D = "data/processed/"

# 1. Profilage des fichiers bruts, en une seule passe (comme au TP 4)
raw_e = spark.read.csv("data/raw/edges_sample.csv", header=True)
raw_v = spark.read.csv("data/raw/vulns_npm.csv", header=True)

print("=== Profil des arêtes brutes ===")
raw_e.agg(
    F.count("*").alias("lignes"),
    F.sum(F.col("source_name").isNull().cast("int")).alias("source_nulle"),
    F.sum(F.col("target_name").isNull().cast("int")).alias("cible_nulle"),
    F.sum((F.col("source_name") == F.col("target_name")).cast("int")).alias("auto_boucles"),
    F.countDistinct("source_name", "target_name").alias("aretes_distinctes"),
).show()

print("=== Profil des vulnérabilités brutes ===")
raw_v.agg(
    F.count("*").alias("lignes"),
    F.sum((F.col("severity") == "UNKNOWN").cast("int")).alias("severite_inconnue"),
    F.sum(F.col("cvss3_score").isNull().cast("int")).alias("cvss_manquant"),
    F.countDistinct("advisory_id").alias("avis_distincts"),
    F.countDistinct("name").alias("paquets_touches"),
).show()

# 2. Tables nettoyées (produites par make_dev_sample.py)
edges = spark.read.parquet(D + "edges.parquet")
packages = spark.read.parquet(D + "packages.parquet")
vulns = spark.read.parquet(D + "vulnerabilities.parquet")

# 3. Agrégations puis jointures
dependents = (edges.groupBy("target_id")
              .agg(F.count("*").alias("dependents_direct"))
              .withColumnRenamed("target_id", "package_id"))
nvulns = vulns.groupBy("package_id").agg(F.countDistinct("advisory_id").alias("n_vulns"))

enriched = (packages
            .join(dependents, "package_id", "left")
            .join(nvulns, "package_id", "left")
            .fillna({"dependents_direct": 0, "n_vulns": 0})
            .withColumn("popularite",
                        F.when(F.col("dependents_direct") >= 100, "elevee")
                         .when(F.col("dependents_direct") >= 10, "moyenne")
                         .otherwise("faible")))

# 4. Fonction de fenêtre : top 3 par catégorie de popularité (API DataFrame)
w = Window.partitionBy("popularite").orderBy(F.desc("n_vulns"), F.desc("dependents_direct"))
(enriched.withColumn("rang", F.rank().over(w))
 .filter("rang <= 3").orderBy("popularite", "rang")
 .select("popularite", "name", "n_vulns", "dependents_direct", "rang")
 .show(truncate=False))

# 5. Même calcul en Spark SQL
enriched.createOrReplaceTempView("paquets")
spark.sql("""
SELECT * FROM (
  SELECT popularite, name, n_vulns, dependents_direct,
         RANK() OVER (PARTITION BY popularite
                      ORDER BY n_vulns DESC, dependents_direct DESC) AS rang
  FROM paquets) t
WHERE rang <= 3 ORDER BY popularite, rang
""").show(truncate=False)

# 6. Table enrichie (colonne dependents_direct promise dans le cahier)
enriched.write.mode("overwrite").parquet(D + "packages_enriched")
print("packages_enriched écrit")
spark.stop()