-- Création de la base (exécuter sous postgres si besoin)
-- CREATE DATABASE gestion_restaurant;

-- Utilisation de la base
\c gestion_restaurant;

-- Table des fournisseurs
CREATE TABLE fournisseur (
    id SERIAL PRIMARY KEY,
    nom VARCHAR(100) NOT NULL,
    adresse TEXT,
    telephone VARCHAR(20)
);

-- Table des produits
CREATE TABLE produit (
    id SERIAL PRIMARY KEY,
    code VARCHAR(50) UNIQUE NOT NULL,
    nom VARCHAR(100) NOT NULL,
    prix_unitaire NUMERIC(10,2) NOT NULL,
    stock INT DEFAULT 0,
    id_fournisseur INT REFERENCES fournisseur(id) ON DELETE SET NULL
);

-- Table des factures
CREATE TABLE facture (
    id SERIAL PRIMARY KEY,
    numero_facture VARCHAR(20) UNIQUE NOT NULL,
    date_facture TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    montant_total NUMERIC(12,2) DEFAULT 0
);

-- Table des détails de facture
CREATE TABLE detail_facture (
    id SERIAL PRIMARY KEY,
    id_facture INT REFERENCES facture(id) ON DELETE CASCADE,
    id_produit INT REFERENCES produit(id) ON DELETE CASCADE,
    quantite INT NOT NULL,
    prix_total NUMERIC(12,2) NOT NULL
);

-- Index pour accélérer les recherches
CREATE INDEX idx_produit_code ON produit(code);
CREATE INDEX idx_facture_numero ON facture(numero_facture);

