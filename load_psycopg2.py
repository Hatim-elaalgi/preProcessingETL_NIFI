import pandas as pd
import psycopg2

print("Chargement des données dans PostgreSQL...")

# Paramètres de connexion
db_name = "project1"
db_user = "postgres"
db_password = "hatim120@"
db_host = "localhost"
db_port = "5432"

try:
    # Connexion à PostgreSQL
    conn = psycopg2.connect(
        dbname=db_name,
        user=db_user,
        password=db_password,
        host=db_host,
        port=db_port
    )
    cursor = conn.cursor()
    
    # Chargement des fichiers CSV
    print("Chargement des fichiers CSV...")
    clients = pd.read_csv("dim_client.csv")
    produits = pd.read_csv("dim_produit.csv")
    dim_temps = pd.read_csv("dim_temps.csv")
    ventes = pd.read_csv("faits_ventes.csv")
    
    # Fonction pour insérer les données
    def insert_data(table_name, df):
        print(f"Chargement de la table {table_name}...")
        columns = df.columns.tolist()
        placeholders = ','.join(['%s'] * len(columns))
        column_names = ','.join(columns)
        query = f"INSERT INTO {table_name} ({column_names}) VALUES ({placeholders})"
        
        # Convertir les données en liste de tuples
        records = [tuple(x) for x in df.to_numpy()]
        
        # Exécuter la requête
        cursor.executemany(query, records)
        conn.commit()
        print(f"Table {table_name} chargée avec succès")
    
    # Insérer les données dans les tables
    insert_data("dim_client", clients)
    insert_data("dim_produit", produits)
    insert_data("dim_temps", dim_temps)
    insert_data("faits_ventes", ventes)
    
    print("SUCCÈS: Toutes les données ont été chargées dans PostgreSQL!")
    
except Exception as e:
    print(f"ERREUR: {e}")
    print("Vérifiez que:")
    print("1. Le serveur PostgreSQL est bien en cours d'exécution")
    print("2. La base de données 'project1' existe")
    print("3. L'utilisateur 'postgres' a les droits d'accès")
    print("4. Le mot de passe est correct")
    print("5. Les tables existent déjà dans la base de données")
    
finally:
    if conn:
        cursor.close()
        conn.close()
