# Décisions de simulation (22 décembre 2026)

## 1. Poids alpha de la stratégie « risque »
**Décision** : on conserve la formule du cahier (0,5·PageRank + 0,3·vulnérabilité + 0,2·sécurité) dans
`selectors.py`. Alpha = 0,9 (tune_risk.py) est présenté comme **analyse de sensibilité**, pas adopté.
**Raisons**
- La sécurité est constante : son terme ne change aucun classement, donc la formule du cahier
  équivaut à alpha = 0,625.
- Alpha a été choisi sur une seule graine (7) : 57,2 % pour alpha = 0,6 et 62,2 % pour alpha = 0,7,
  contre 67,0 % pour 0,9.
- À l'évaluation (graine 42), les IC à 95 % de risque, centralité et popularité se chevauchent à tous les
  budgets : aucun gain démontré.
- Le contrat API / interface fixe quatre stratégies.
**À rouvrir** si les scores Scorecard deviennent disponibles.

## 2. Métrique de protection
**Décision** : métrique principale = protection **en aval** (origine exclue) ; protection totale en complément.
**Raison** : environ 90 % des cascades ne contiennent que l'origine (mesure du 20 déc.) ; compter l'origine
elle-même domine la protection totale et favorise artificiellement la stratégie « risque » (origine auditée
à 22,6 % à 5 % de budget, contre 3,8 % à 4,4 % pour les autres).

## 3. Critère de « traîne longue » du correctif
**Décision** : traîne longue si p90 ≥ 2 × médiane. **Critère fixé après observation des résultats.**
Observé (npm:@types/node, 1 638 dépendants) : p90 / médiane = 3,1 (q = 0,1), 2,3 (q = 0,3), 2,0 (q = 0,5).
Le modèle (q constant, sans dates de publication) montre la forme induite par le graphe, pas des délais réels.

## Limites à présenter
popularité = proxy (dépendants directs bruités) ; sécurité constante (pas de Scorecard) ;
échantillon partiel et non connecté ; modèle de correctif à probabilité constante.
