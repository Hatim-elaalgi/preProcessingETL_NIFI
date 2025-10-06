import streamlit as st
import pandas as pd
import psycopg2
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# Configuration de la page
st.set_page_config(
    page_title="Tableau de Bord des Ventes",
    page_icon="📊",
    layout="wide"
)

# Fonction pour se connecter à PostgreSQL
@st.cache_resource
def init_connection():
    return psycopg2.connect(
        dbname="project1",
        user="postgres",
        password="hatim120@",
        host="localhost",
        port="5432"
    )

# Fonction pour exécuter une requête et obtenir un dataframe
@st.cache_data
def run_query(query):
    with init_connection() as conn:
        return pd.read_sql_query(query, conn)

# Titre principal
st.title("📊 Tableau de Bord des Ventes")
st.markdown("---")

try:
    # Section 1: Statistiques générales
    st.header("Statistiques Générales")
    
    col1, col2, col3, col4 = st.columns(4)
    
    # Total des ventes
    query_total_ventes = """
    SELECT COUNT(*) as total_ventes, SUM(v.quantite) as total_quantite,
           SUM(v.quantite * p.prix) as montant_total
    FROM faits_ventes v
    JOIN dim_produit p ON v.id_produit = p.id_produit
    """
    df_total = run_query(query_total_ventes)
    
    col1.metric("Nombre de Ventes", f"{df_total['total_ventes'].iloc[0]:,}")
    col2.metric("Quantité Totale", f"{df_total['total_quantite'].iloc[0]:,}")
    col3.metric("Montant Total", f"{df_total['montant_total'].iloc[0]:,.2f} €")
    
    # Nombre de clients
    query_clients = "SELECT COUNT(*) as total_clients FROM dim_client"
    df_clients = run_query(query_clients)
    col4.metric("Nombre de Clients", f"{df_clients['total_clients'].iloc[0]:,}")
    
    st.markdown("---")
    
    # Section 2: Graphique des ventes par mois
    st.header("Évolution des Ventes par Mois")
    
    query_ventes_mois = """
    SELECT t.annee, t.mois, 
           SUM(v.quantite) AS quantite_totale,
           SUM(v.quantite * p.prix) AS montant_total
    FROM faits_ventes v
    JOIN dim_temps t ON v.id_temps = t.id_temps
    JOIN dim_produit p ON v.id_produit = p.id_produit
    GROUP BY t.annee, t.mois
    ORDER BY t.annee, t.mois
    """
    df_ventes_mois = run_query(query_ventes_mois)
    
    # Créer une colonne date pour un affichage correct
    df_ventes_mois['date'] = df_ventes_mois.apply(
        lambda row: datetime(int(row['annee']), int(row['mois']), 1), 
        axis=1
    )
    df_ventes_mois['mois_annee'] = df_ventes_mois['date'].dt.strftime('%b %Y')
    
    tab1, tab2 = st.tabs(["Montant des Ventes", "Quantité Vendue"])
    
    with tab1:
        fig_montant = px.bar(
            df_ventes_mois,
            x='mois_annee',
            y='montant_total',
            title="Montant des Ventes par Mois",
            labels={'montant_total': 'Montant Total (€)', 'mois_annee': 'Mois'},
            color='montant_total',
            color_continuous_scale=px.colors.sequential.Blues
        )
        fig_montant.update_layout(xaxis={'categoryorder':'array', 'categoryarray':df_ventes_mois['mois_annee']})
        st.plotly_chart(fig_montant, use_container_width=True)
    
    with tab2:
        fig_quantite = px.line(
            df_ventes_mois,
            x='mois_annee',
            y='quantite_totale',
            title="Quantité Vendue par Mois",
            labels={'quantite_totale': 'Quantité Totale', 'mois_annee': 'Mois'},
            markers=True,
        )
        fig_quantite.update_layout(xaxis={'categoryorder':'array', 'categoryarray':df_ventes_mois['mois_annee']})
        st.plotly_chart(fig_quantite, use_container_width=True)
    
    # Section 3: Camembert des ventes par catégorie
    st.header("Répartition des Ventes par Catégorie")
    
    col1, col2 = st.columns(2)
    
    query_ventes_categorie = """
    SELECT 
        p.categorie,
        SUM(v.quantite) AS quantite_totale,
        SUM(v.quantite * p.prix) AS montant_total,
        COUNT(DISTINCT v.id_vente) AS nombre_ventes
    FROM faits_ventes v
    JOIN dim_produit p ON v.id_produit = p.id_produit
    GROUP BY p.categorie
    ORDER BY montant_total DESC
    """
    df_ventes_categorie = run_query(query_ventes_categorie)
    
    with col1:
        fig_camembert = px.pie(
            df_ventes_categorie,
            values='montant_total',
            names='categorie',
            title="Répartition du Montant des Ventes par Catégorie",
            hole=0.4,
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        fig_camembert.update_traces(
            textposition='inside', 
            textinfo='percent+label',
            hovertemplate='<b>%{label}</b><br>Montant: %{value:.2f} €<br>Pourcentage: %{percent}'
        )
        st.plotly_chart(fig_camembert, use_container_width=True)
    
    with col2:
        fig_bar = px.bar(
            df_ventes_categorie,
            x='categorie',
            y=['quantite_totale', 'nombre_ventes'],
            title="Quantité et Nombre de Ventes par Catégorie",
            barmode='group',
            labels={
                'value': 'Valeur', 
                'variable': 'Métrique', 
                'categorie': 'Catégorie'
            }
        )
        st.plotly_chart(fig_bar, use_container_width=True)
    
    # Section 4: Tableau des meilleurs clients
    st.header("Top 10 des Meilleurs Clients")
    
    query_top_clients = """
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
        montant_total DESC
    LIMIT 10
    """
    df_top_clients = run_query(query_top_clients)
    
    # Formater le montant pour l'affichage
    df_top_clients['montant_total'] = df_top_clients['montant_total'].apply(lambda x: f"{x:,.2f} €")
    
    # Créer un tableau interactif
    st.dataframe(
        df_top_clients,
        column_config={
            "id_client": "ID",
            "nom_client": "Nom du Client",
            "ville": "Ville",
            "segment": "Segment",
            "quantite_totale": "Quantité Totale",
            "nombre_achats": "Nombre d'Achats",
            "montant_total": "Montant Total"
        },
        use_container_width=True,
        hide_index=True
    )
    
    # Section 5: Produits les plus vendus
    st.header("Top 5 des Produits les Plus Vendus")
    
    query_top_produits = """
    SELECT 
        p.id_produit,
        p.nom AS nom_produit,
        p.categorie,
        SUM(v.quantite) AS quantite_totale,
        SUM(v.quantite * p.prix) AS montant_total
    FROM 
        faits_ventes v
        JOIN dim_produit p ON v.id_produit = p.id_produit
    GROUP BY 
        p.id_produit, p.nom, p.categorie
    ORDER BY 
        quantite_totale DESC
    LIMIT 5
    """
    df_top_produits = run_query(query_top_produits)
    
    fig_produits = px.bar(
        df_top_produits,
        x='nom_produit',
        y='quantite_totale',
        color='categorie',
        title="Top 5 des Produits par Quantité Vendue",
        labels={'nom_produit': 'Nom du Produit', 'quantite_totale': 'Quantité Vendue', 'categorie': 'Catégorie'},
        text='quantite_totale'
    )
    fig_produits.update_traces(texttemplate='%{text}', textposition='outside')
    st.plotly_chart(fig_produits, use_container_width=True)

except Exception as e:
    st.error(f"Une erreur s'est produite: {e}")
    st.error("Vérifiez que le serveur PostgreSQL est en marche et que la base de données contient les tables nécessaires.")
    st.info("Rappel des tables requises: dim_client, dim_produit, dim_temps, faits_ventes")
