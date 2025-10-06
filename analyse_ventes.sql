-- Analyse des ventes - Requêtes SQL

-- 1. Quels sont les produits les plus vendus ? (par quantité totale)
SELECT 
    p.id_produit,
    p.nom AS nom_produit,
    p.categorie,
    SUM(v.quantite) AS quantite_totale
FROM 
    faits_ventes v
    JOIN dim_produit p ON v.id_produit = p.id_produit
GROUP BY 
    p.id_produit, p.nom, p.categorie
ORDER BY 
    quantite_totale DESC;

-- 2. Quels sont les produits les plus rentables ? (montant total = quantité * prix)
SELECT 
    p.id_produit,
    p.nom AS nom_produit,
    p.categorie,
    SUM(v.quantite) AS quantite_totale,
    p.prix AS prix_unitaire,
    SUM(v.quantite * p.prix) AS montant_total
FROM 
    faits_ventes v
    JOIN dim_produit p ON v.id_produit = p.id_produit
GROUP BY 
    p.id_produit, p.nom, p.categorie, p.prix
ORDER BY 
    montant_total DESC;

-- 3. Quelle est la répartition des ventes par catégorie de produit ?
SELECT 
    p.categorie,
    SUM(v.quantite) AS quantite_totale,
    SUM(v.quantite * p.prix) AS montant_total,
    COUNT(DISTINCT v.id_vente) AS nombre_de_ventes,
    ROUND(100.0 * SUM(v.quantite) / (SELECT SUM(quantite) FROM faits_ventes), 2) AS pourcentage_quantite
FROM 
    faits_ventes v
    JOIN dim_produit p ON v.id_produit = p.id_produit
GROUP BY 
    p.categorie
ORDER BY 
    quantite_totale DESC;

-- 4. Comment évoluent les ventes dans le temps ? (par mois)
SELECT 
    t.annee,
    t.mois,
    SUM(v.quantite) AS quantite_totale,
    COUNT(DISTINCT v.id_vente) AS nombre_de_ventes,
    SUM(v.quantite * p.prix) AS montant_total,
    COUNT(DISTINCT v.id_client) AS nombre_clients_uniques
FROM 
    faits_ventes v
    JOIN dim_temps t ON v.id_temps = t.id_temps
    JOIN dim_produit p ON v.id_produit = p.id_produit
GROUP BY 
    t.annee, t.mois
ORDER BY 
    t.annee, t.mois;

-- 5. Quels sont les clients les plus importants ? (par volume d'achat)
SELECT 
    c.id_client,
    c.nom AS nom_client,
    c.ville,
    c.segment,
    SUM(v.quantite) AS quantite_totale,
    COUNT(DISTINCT v.id_vente) AS nombre_achats,
    SUM(v.quantite * p.prix) AS montant_total
FROM 
    faits_ventes v
    JOIN dim_client c ON v.id_client = c.id_client
    JOIN dim_produit p ON v.id_produit = p.id_produit
GROUP BY 
    c.id_client, c.nom, c.ville, c.segment
ORDER BY 
    montant_total DESC;

-- 6. Quelle est la répartition des ventes par jour de la semaine ?
-- Note: PostgreSQL EXTRACT(DOW FROM ...) retourne 0 pour dimanche, 1 pour lundi, etc.
WITH dates_ventes AS (
    SELECT 
        v.id_vente,
        v.quantite,
        v.id_produit,
        TO_DATE(t.annee || '-' || t.mois || '-' || t.jour, 'YYYY-MM-DD') AS date_complete
    FROM 
        faits_ventes v
        JOIN dim_temps t ON v.id_temps = t.id_temps
)
SELECT 
    EXTRACT(DOW FROM date_complete) AS jour_semaine,
    CASE EXTRACT(DOW FROM date_complete)
        WHEN 0 THEN 'Dimanche'
        WHEN 1 THEN 'Lundi'
        WHEN 2 THEN 'Mardi'
        WHEN 3 THEN 'Mercredi'
        WHEN 4 THEN 'Jeudi'
        WHEN 5 THEN 'Vendredi'
        WHEN 6 THEN 'Samedi'
    END AS nom_jour,
    SUM(d.quantite) AS quantite_totale,
    COUNT(DISTINCT d.id_vente) AS nombre_ventes,
    SUM(d.quantite * p.prix) AS montant_total
FROM 
    dates_ventes d
    JOIN dim_produit p ON d.id_produit = p.id_produit
GROUP BY 
    jour_semaine, nom_jour
ORDER BY 
    jour_semaine;
