
from flask import Flask, render_template, request, redirect, url_for, send_file, abort
import psycopg2
from decimal import Decimal
import datetime
import psycopg2.extras
import io
from xhtml2pdf import pisa
from datetime import datetime

app = Flask(__name__)


@app.route('/')
def index():
    return render_template('index.html')

def get_connection():
    conn = psycopg2.connect(
        host="localhost",
        database="gestion_restaurant",
 
        user="postgres",         
        password="123" ,         
        port=5434
    )
    return conn


# ---------- Ajouter facture ----------




@app.route('/produits')
def afficher_produits():
    conn = get_connection()
    cur = conn.cursor()
    # Sélection de toutes les colonnes nécessaires
    cur.execute("""
        SELECT id, code, nom, prix_unitaire, stock, id_fournisseur, code_produit
        FROM produit
        ORDER BY id
    """)
    produits = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('produits.html', produits=produits)




@app.route('/ajouter_produit', methods=['GET', 'POST'])
def ajouter_produit():
    conn = get_connection()
    cur = conn.cursor()
    if request.method == 'POST':
        code = request.form['code']
        nom = request.form['nom']
        prix = request.form['prix']
        fournisseur = request.form['fournisseur']
        cur.execute("INSERT INTO produit (code_produit, nom, prix_unitaire, id_fournisseur) VALUES (%s, %s, %s, %s)",
                    (code, nom, prix, fournisseur))
        conn.commit()
        cur.close()
        conn.close()
        return redirect(url_for('afficher_produits'))

    cur.execute("SELECT id, nom FROM fournisseur ORDER BY nom")
    fournisseurs = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('ajouter_produit.html', fournisseurs=fournisseurs)


@app.route('/modifier_produit/<code>', methods=['GET', 'POST'])
def modifier_produit(code):
    conn = get_connection()
    cur = conn.cursor()
    if request.method == 'POST':
        nom = request.form['nom']
        prix = request.form['prix']
        cur.execute("UPDATE produit SET nom=%s, prix_unitaire=%s WHERE code_produit=%s",
                    (nom, prix, code))
        conn.commit()
        cur.close()
        conn.close()
        return redirect(url_for('afficher_produits'))
    else:
        cur.execute("SELECT code_produit, nom, prix_unitaire FROM produit WHERE code_produit=%s", (code,))
        produit = cur.fetchone()
        cur.close()
        conn.close()
        if produit is None:
            abort(404)
        return render_template('modifier_produit.html', produit=produit)


@app.route('/supprimer_produit/<code>', methods=['GET'])
def supprimer_produit(code):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM produit WHERE code_produit=%s", (code,))
    conn.commit()
    cur.close()
    conn.close()
    return redirect(url_for('afficher_produits'))





@app.route('/facture')
def facture():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT f.id, f.numero_facture, f.date, p.nom, f.quantite, f.prix, f.montant
        FROM facture f
        JOIN produit p ON f.codeProduit = p.codeProduit
        ORDER BY f.date DESC
    """)
    factures = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('facture.html', factures=factures)










@app.route('/ajouter_detail_facture/<int:id_facture>', methods=['POST'])
def ajouter_detail_facture(id_facture):
    conn = get_connection()
    cur = conn.cursor()

    # Récupère tous les produits
    cur.execute("SELECT id, prix_unitaire FROM produit ORDER BY code_produit LIMIT 10;")
    produits = cur.fetchall()

    montant_total = 0
    total_produits = 0

    for produit in produits:
        id_produit = produit[0]
        prix_unitaire = produit[1]
        quantite = int(request.form.get(f"quantite_{id_produit}", 0))

        if quantite > 0:
            prix_total = quantite * prix_unitaire
            montant_total += prix_total
            total_produits += quantite

            cur.execute("""
                INSERT INTO detail_facture (id_facture, id_produit, quantite, prix_unitaire, prix_total)
                VALUES (%s, %s, %s, %s, %s)
            """, (id_facture, id_produit, quantite, prix_unitaire, prix_total))

    # Mise à jour facture
    cur.execute("""
        UPDATE facture SET montant_total = %s, total_produits = %s
        WHERE id = %s
    """, (montant_total, total_produits, id_facture))

    conn.commit()
    cur.close()
    conn.close()

    return redirect(url_for('detail_facture', id_facture=id_facture))








@app.route('/factures')
def afficher_factures():
    conn = get_connection()
    cur = conn.cursor()

    # Récupérer toutes les factures
    cur.execute("""
        SELECT id, numero_facture, date_facture, montant_total, total_produits, id_client
        FROM facture
        ORDER BY id
    """)
    factures = cur.fetchall()

    cur.close()
    conn.close()

    return render_template("afficher_factures.html", factures=factures)
















# ---------- Export PDF (produits) ----------
@app.route("/export_pdf/produits")
def export_pdf_produits():
    conn = psycopg2.connect(
        host="localhost",
        database="gestion_restaurant",
        user="postgres",
        password="123",
        port=5434
    )
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    cur.execute("SELECT code_produit, nom, prix_unitaire, stock FROM produit ORDER BY code_produit")
    produits = cur.fetchall()
    conn.close()

    html = render_template("produits_pdf.html", produits=produits)
    result = io.BytesIO()
    pisa_status = pisa.CreatePDF(html, dest=result)
    if pisa_status.err:
        return "Erreur création PDF", 500

    result.seek(0)
    return send_file(result, mimetype="application/pdf", download_name="produits.pdf")








@app.route('/detail_facture/<int:id_facture>')
def detail_facture(id_facture):
    conn = get_connection()
    cur = conn.cursor()

    # Infos facture + client
    cur.execute("""
        SELECT f.id, f.date_facture, f.montant_total, f.total_produits, c.nom
        FROM facture f
        JOIN client c ON f.id_client = c.id
        WHERE f.id = %s
    """, (id_facture,))
    facture = cur.fetchone()

    # Produits de la facture
    cur.execute("""
        SELECT p.code_produit, p.nom, d.quantite, d.prix_unitaire, d.prix_total
        FROM detail_facture d
        JOIN produit p ON d.id_produit = p.id
        WHERE d.id_facture = %s
    """, (id_facture,))
    details = cur.fetchall()

    cur.close()
    conn.close()

    return render_template("detail_facture.html", facture=facture, details=details)




@app.route("/ajouter_facture", methods=["GET", "POST"])
def ajouter_facture():
    conn = get_connection()
    cur = conn.cursor()

    # Récupérer les clients et produits
    cur.execute("SELECT id, nom FROM client ORDER BY nom")
    clients = cur.fetchall()
    cur.execute("SELECT id, code_produit, nom, prix_unitaire FROM produit ORDER BY code_produit")
    produits = cur.fetchall()

    if request.method == "POST":
        id_client = request.form.get("id_client")
        if not id_client:
            cur.close()
            conn.close()
            return "Erreur : aucun client sélectionné"

        # Insérer la facture et récupérer l'ID généré
        cur.execute("""
            INSERT INTO facture (id_client, date_facture, montant_total, total_produits)
            VALUES (%s, CURRENT_DATE, 0, 0)
            RETURNING id
        """, (id_client,))
        id_facture = cur.fetchone()[0]

        montant_total = 0
        total_produits = 0

        # Boucle sur les 10 produits
        for i in range(1, 11):
            code_produit = request.form.get(f"code_produit_{i}")
            quantite = request.form.get(f"quantite_{i}")
            if code_produit and quantite:
                cur.execute("SELECT id, prix_unitaire FROM produit WHERE code_produit = %s", (code_produit,))
                produit = cur.fetchone()
                if produit:
                    id_produit, prix_unitaire = produit
                    prix_total = int(quantite) * prix_unitaire
                    montant_total += prix_total
                    total_produits += int(quantite)

                    # Insérer le détail
                    cur.execute("""
                        INSERT INTO detail_facture (id_facture, id_produit, quantite, prix_unitaire, prix_total)
                        VALUES (%s, %s, %s, %s, %s)
                    """, (id_facture, id_produit, quantite, prix_unitaire, prix_total))

        # Mettre à jour la facture avec total et nombre de produits
        cur.execute("""
            UPDATE facture SET montant_total=%s, total_produits=%s WHERE id=%s
        """, (montant_total, total_produits, id_facture))

        conn.commit()
        cur.close()
        conn.close()

        return redirect(url_for("detail_facture", id_facture=id_facture))

    cur.close()
    conn.close()
    return render_template("ajouter_facture.html", clients=clients, produits=produits)









# ---------- Main ----------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)



