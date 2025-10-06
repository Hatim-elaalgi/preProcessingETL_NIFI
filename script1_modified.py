import pandas as pd
from datetime import datetime

# Chargement des fichiers CSV
clients = pd.read_csv("clients - clients.csv", encoding='latin1')
produits = pd.read_csv("produits - produits.csv", encoding='latin1')
ventes = pd.read_csv("ventes - ventes.csv", encoding='latin1')

# Nettoyage de base
clients.drop_duplicates(inplace=True)
produits.drop_duplicates(inplace=True)
ventes.drop_duplicates(inplace=True)

clients.dropna(inplace=True)
produits.dropna(inplace=True)
ventes.dropna(inplace=True)

# Création de la dimension temps
ventes['date'] = pd.to_datetime(ventes['date'])
dim_temps = ventes[['date']].drop_duplicates().copy()
dim_temps['jour'] = dim_temps['date'].dt.day
dim_temps['mois'] = dim_temps['date'].dt.month
dim_temps['annee'] = dim_temps['date'].dt.year
dim_temps.reset_index(drop=True, inplace=True)
dim_temps['id_temps'] = dim_temps.index + 1

# Fusion pour ajouter id_temps dans ventes
ventes = ventes.merge(dim_temps, on='date')
ventes_etl = ventes[['id_vente', 'id_temps', 'id_produit', 'id_client', 'quantite']]

# Renommage des colonnes si besoin
clients.columns = ['id_client', 'nom', 'ville', 'segment']
produits.columns = ['id_produit', 'nom', 'categorie', 'prix']

# Sauvegarde des résultats en CSV au lieu de les charger dans PostgreSQL
clients.to_csv('dim_client.csv', index=False, encoding='utf-8')
produits.to_csv('dim_produit.csv', index=False, encoding='utf-8')
dim_temps[['id_temps', 'jour', 'mois', 'annee']].to_csv('dim_temps.csv', index=False, encoding='utf-8')
ventes_etl.to_csv('faits_ventes.csv', index=False, encoding='utf-8')

print("Données transformées et sauvegardées en CSV avec succès.")
print("Note: La connexion PostgreSQL a été désactivée dans cette version modifiée.")
