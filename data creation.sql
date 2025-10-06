-- Migrations will appear here as you chat with AI

create table dim_produit (
  id_produit bigint primary key generated always as identity,
  nom text,
  categorie text,
  prix numeric
);

create table dim_client (
  id_client bigint primary key generated always as identity,
  nom text,
  ville text,
  segment text
);

create table dim_temps (
  id_temps bigint primary key generated always as identity,
  jour int,
  mois int,
  annee int,
  unique (jour, mois, annee)
);

create table faits_ventes (
  id_vente bigint primary key generated always as identity,
  id_temps bigint references dim_temps (id_temps),
  id_produit bigint references dim_produit (id_produit),
  id_client bigint references dim_client (id_client),
  quantite int
);