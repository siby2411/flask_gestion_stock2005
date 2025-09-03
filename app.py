from flask import Flask, render_template, request, redirect, url_for, flash , send_file, abort
from collections import defaultdict


import psycopg2
from decimal import Decimal
import datetime
import psycopg2.extras
import io
from xhtml2pdf import pisa
from datetime import datetime

from flask import send_file
from io import BytesIO
from reportlab.pdfgen import canvas


app = Flask(__name__)
app.secret_key = "supersecret"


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


@app.route('/ajouter_client', methods=['GET', 'POST'])
def ajouter_client():
    if request.method == 'POST':
        nom = request.form.get('nom')
        adresse = request.form.get('adresse')
        telephone = request.form.get('telephone')
        code_client = request.form.get('code_client')

        if not nom or not adresse or not telephone or not code_client:
            flash("Veuillez remplir tous les champs.", "error")
            return redirect(url_for('ajouter_client'))

        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO client (nom, adresse, telephone, code_client)
                VALUES (%s, %s, %s, %s)
            """, (nom, adresse, telephone, code_client))
            conn.commit()
            flash("Client ajouté avec succès ✅", "success")
        except Exception as e:
            conn.rollback()
            flash(f"Erreur lors de l'ajout : {str(e)}", "error")
        finally:
            cur.close()
            conn.close()

        return redirect(url_for('afficher_clients'))
    else:
        return render_template('ajouter_client.html')






# Afficher tous les clients
@app.route('/clients')
def afficher_clients():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, nom, adresse, telephone, code_client
        FROM client
        ORDER BY id
    """)
    clients = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('clients.html', clients=clients)

# Supprimer un client
@app.route('/supprimer_client/<int:client_id>')
def supprimer_client(client_id):
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM client WHERE id = %s", (client_id,))
        conn.commit()
        flash("Client supprimé avec succès ✅", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Erreur lors de la suppression : {str(e)}", "error")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for('afficher_clients'))

# Modifier un client
@app.route('/modifier_client/<int:client_id>', methods=['GET', 'POST'])
def modifier_client(client_id):
    conn = get_connection()
    cur = conn.cursor()
    if request.method == 'POST':
        nom = request.form.get('nom')
        adresse = request.form.get('adresse')
        telephone = request.form.get('telephone')
        if not nom or not adresse or not telephone:
            flash("Veuillez remplir tous les champs.", "error")
            return redirect(url_for('modifier_client', client_id=client_id))
        try:
            cur.execute("""
                UPDATE client SET nom=%s, adresse=%s, telephone=%s WHERE id=%s
            """, (nom, adresse, telephone, client_id))
            conn.commit()
            flash("Client modifié avec succès ✅", "success")
        except Exception as e:
            conn.rollback()
            flash(f"Erreur lors de la modification : {str(e)}", "error")
        finally:
            cur.close()
            conn.close()
        return redirect(url_for('afficher_clients'))
    else:
        cur.execute("SELECT id, nom, adresse, telephone, code_client FROM client WHERE id=%s", (client_id,))
        client = cur.fetchone()
        cur.close()
        conn.close()
        if not client:
            abort(404)
        return render_template('modifier_client.html', client=client)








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
        nom = request.form['nom']
        prix = request.form['prix']
        fournisseur = request.form['fournisseur']

        # Générer un code produit unique automatique (ex: PRD001, PRD002...)
        cur.execute("SELECT COALESCE(MAX(id),0)+1 FROM produit")
        next_id = cur.fetchone()[0]
        code = f"PRD{next_id:03d}"  # PRD001, PRD002, etc.

        # Insérer le produit
        cur.execute("""
            INSERT INTO produit (code_produit, nom, prix_unitaire, id_fournisseur)
            VALUES (%s, %s, %s, %s)
        """, (code, nom, prix, fournisseur))
        
        conn.commit()
        cur.close()
        conn.close()
        flash(f"Produit ajouté avec succès (Code: {code})", "success")
        return redirect(url_for('afficher_produits'))

    # GET: récupérer la liste des fournisseurs
    cur.execute("SELECT id, nom FROM fournisseur ORDER BY nom")
    fournisseurs = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('ajouter_produit.html', fournisseurs=fournisseurs)














@app.route('/modifier_produit/<string:code>', methods=['GET', 'POST'])
def modifier_produit(code):
    conn = get_connection()
    cur = conn.cursor()

    # Récupérer le produit actuel
    cur.execute("SELECT id, code, nom, prix_unitaire, stock FROM produit WHERE code = %s OR code_produit = %s", (code, code))
    produit = cur.fetchone()

    if not produit:
        cur.close()
        conn.close()
        return "Produit introuvable"

    if request.method == 'POST':
        nom = request.form['nom']
        prix_unitaire = request.form['prix_unitaire']
        stock = request.form['stock']

        # UPDATE avec nom et prix inclus
        cur.execute("""
            UPDATE produit
            SET nom = %s,
                prix_unitaire = %s,
                stock = %s
            WHERE code = %s OR code_produit = %s
        """, (nom, prix_unitaire, stock, code, code))

        conn.commit()
        cur.close()
        conn.close()
        return redirect(url_for('afficher_produits'))

    cur.close()
    conn.close()
    return render_template('modifier_produit.html', produit=produit)















@app.route('/supprimer_produit/<code>', methods=['POST'])
def supprimer_produit(code):
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute("DELETE FROM produit WHERE code = %s", (code,))
        conn.commit()
    except Exception as e:
        conn.rollback()
        return f"Erreur suppression : {e}"
    finally:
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



@app.route('/export_pdf')
def export_pdf():
    buffer = BytesIO()
    p = canvas.Canvas(buffer)
    p.drawString(100, 800, "Liste des Produits")
    
    # Exemple : récupérer les produits depuis la base
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT code_produit, nom, prix_unitaire FROM produit ORDER BY id")
    produits = cur.fetchall()
    cur.close()
    conn.close()
    
    y = 750
    for prod in produits:
        p.drawString(100, y, f"{prod[0]} - {prod[1]} : {prod[2]} FCFA")
        y -= 20
    
    p.showPage()
    p.save()
    
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name="produits.pdf", mimetype='application/pdf')








# Afficher fournisseurs





# Afficher tous les fournisseurs
@app.route('/fournisseurs')
def afficher_fournisseurs():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    cur.execute("SELECT id, code_fournisseur, nom, adresse, telephone FROM fournisseur ORDER BY id")
    fournisseurs = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('fournisseurs.html', fournisseurs=fournisseurs)

# Ajouter un fournisseur
@app.route('/ajouter_fournisseur', methods=['GET', 'POST'])
def ajouter_fournisseur():
    if request.method == 'POST':
        nom = request.form['nom']
        adresse = request.form['adresse']
        telephone = request.form['telephone']
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO fournisseur (nom, adresse, telephone) VALUES (%s, %s, %s)",
                    (nom, adresse, telephone))
        conn.commit()
        cur.close()
        conn.close()
        return redirect(url_for('afficher_fournisseurs'))
    return render_template('ajouter_fournisseur.html')

# Modifier un fournisseur
@app.route('/modifier_fournisseur/<id>', methods=['GET', 'POST'])
def modifier_fournisseur(id):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    if request.method == 'POST':
        nom = request.form['nom']
        adresse = request.form['adresse']
        telephone = request.form['telephone']
        cur.execute("UPDATE fournisseur SET nom=%s, adresse=%s, telephone=%s WHERE id=%s",
                    (nom, adresse, telephone, id))
        conn.commit()
        cur.close()
        conn.close()
        return redirect(url_for('afficher_fournisseurs'))
    else:
        cur.execute("SELECT id, code_fournisseur, nom, adresse, telephone FROM fournisseur WHERE id=%s", (id,))
        fournisseur = cur.fetchone()
        cur.close()
        conn.close()
        if fournisseur is None:
            abort(404)
        return render_template('modifier_fournisseur.html', fournisseur=fournisseur)

# Supprimer un fournisseur
@app.route('/supprimer_fournisseur/<id>', methods=['GET'])
def supprimer_fournisseur(id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM fournisseur WHERE id=%s", (id,))
    conn.commit()
    cur.close()
    conn.close()
    return redirect(url_for('afficher_fournisseurs'))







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



@app.route("/etat_factures", methods=["GET", "POST"])
def etat_factures():
    conn = get_connection()
    cur = conn.cursor()

    factures = []
    filtre = None

    if request.method == "POST":
        type_etat = request.form.get("type_etat")

        if type_etat == "jour":
            jour = request.form.get("jour")
            filtre = f"Factures du {jour}"
            cur.execute("""
                SELECT numero_facture, date_facture, SUM(montant_total) 
                FROM facture 
                WHERE date_facture = %s 
                GROUP BY numero_facture, date_facture
            """, (jour,))
            factures = cur.fetchall()

        elif type_etat == "mois":
            mois = request.form.get("mois")
            annee = request.form.get("annee")
            filtre = f"Factures du mois {mois}/{annee}"
            cur.execute("""
                SELECT numero_facture, date_facture, SUM(montant_total) 
                FROM facture 
                WHERE EXTRACT(MONTH FROM date_facture) = %s 
                  AND EXTRACT(YEAR FROM date_facture) = %s 
                GROUP BY numero_facture, date_facture
            """, (mois, annee))
            factures = cur.fetchall()

        elif type_etat == "annee":
            annee = request.form.get("annee")
            filtre = f"Factures de l'année {annee}"
            cur.execute("""
                SELECT numero_facture, date_facture, SUM(montant_total) 
                FROM facture 
                WHERE EXTRACT(YEAR FROM date_facture) = %s 
                GROUP BY numero_facture, date_facture
            """, (annee,))
            factures = cur.fetchall()

        elif type_etat == "periode":
            debut = request.form.get("debut")
            fin = request.form.get("fin")
            filtre = f"Factures du {debut} au {fin}"
            cur.execute("""
                SELECT numero_facture, date_facture, SUM(montant_total) 
                FROM facture 
                WHERE date_facture BETWEEN %s AND %s 
                GROUP BY numero_facture, date_facture
            """, (debut, fin))
            factures = cur.fetchall()

    cur.close()
    conn.close()

    return render_template("etat_factures.html", factures=factures, filtre=filtre)















# --- 📌 SUIVI CLIENTS (factures + créances) ---
# --- 📌 SUIVI CLIENTS (factures + créances) ---
@app.route("/suivi_clients")
def suivi_clients():
    conn = get_connection()  # Utilise ta fonction de connexion
    cur = conn.cursor()

    # Récupérer les factures groupées par client
    cur.execute("""
        SELECT 
            c.id, 
            c.nom, 
            c.adresse,
            COALESCE(SUM(f.montant_total), 0) AS total_factures,
            0 AS total_paye,
            COALESCE(SUM(f.montant_total), 0) AS creance
        FROM client c
        LEFT JOIN facture f ON f.id_client = c.id
        GROUP BY c.id, c.nom, c.adresse
        ORDER BY c.nom;
    """)
    clients = cur.fetchall()

    cur.close()
    conn.close()

    return render_template("suivi_clients.html", clients=clients)













# --- 📌 SUIVI FOURNISSEURS (factures + dettes) ---
@app.route("/suivi_fournisseurs")
def suivi_fournisseurs():
    conn = get_connection()
    cur = conn.cursor()

    # Récupérer les factures groupées par fournisseur
    cur.execute("""
        SELECT f.id, f.nom,
               SUM(a.montant) as total_factures,
               COALESCE(SUM(a.paye),0) as total_paye,
               SUM(a.montant) - COALESCE(SUM(a.paye),0) as dette
        FROM fournisseur f
        LEFT JOIN approvisionnement a ON a.codefournisseur = f.code
        GROUP BY f.id, f.nom
        ORDER BY f.nom;
    """)
    fournisseurs = cur.fetchall()




@app.route("/ajouter_approvisionnement", methods=["GET", "POST"])
def ajouter_approvisionnement():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)

    # 🔹 Récupérer code, nom et prix pour le template
    cur.execute("SELECT code_produit, nom, prix_unitaire FROM produit ORDER BY nom")
    produits = cur.fetchall()

    if request.method == "POST":
        numero_appro = int(datetime.now().timestamp())

        # Insérer entête
        cur.execute("""
            INSERT INTO approvisionnement_entete (numero_appro, date)
            VALUES (%s, CURRENT_DATE)
        """, (numero_appro,))

        erreurs = []
        for i in range(10):
            codeproduit = request.form.get(f"codeproduit_{i}")
            quantite = request.form.get(f"quantite_{i}")
            prix = request.form.get(f"prix_{i}")

            if codeproduit and quantite and prix:
                try:
                    # Vérifier que le code existe bien
                    cur.execute("SELECT 1 FROM produit WHERE code_produit = %s", (codeproduit.strip(),))
                    if not cur.fetchone():
                        erreurs.append(f"Ligne {i+1}: Produit '{codeproduit}' inexistant")
                        continue

                    quantite = int(quantite)
                    prix = Decimal(prix)
                    if quantite > 0 and prix > 0:
                        cur.execute("""
                            INSERT INTO approvisionnement (numero_appro, codeproduit, quantite, prix)
                            VALUES (%s, %s, %s, %s)
                        """, (numero_appro, codeproduit.strip(), quantite, prix))
                    else:
                        erreurs.append(f"Ligne {i+1}: Quantité ou prix invalide")
                except Exception as e:
                    erreurs.append(f"Ligne {i+1}: erreur SQL ({str(e)})")
                    continue

        conn.commit()
        cur.close()
        conn.close()

        if erreurs:
            for e in erreurs:
                flash(e, "danger")
            return redirect(url_for("ajouter_approvisionnement"))

        return redirect(url_for("detail_approvisionnement", numero_appro=numero_appro))

    cur.close()
    conn.close()
    return render_template("ajouter_approvisionnement.html", produits=produits)













@app.route('/liste_approvisionnements')
def liste_approvisionnements():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)

    # Requête correcte : compter les lignes et sommer les montants
    cur.execute("""
        SELECT numero_appro,
               date,
               COUNT(*) AS nb_lignes,
               SUM(montant) AS total_montant
        FROM approvisionnement
        GROUP BY numero_appro, date
        ORDER BY date DESC
    """)

    approvisionnements = cur.fetchall()
    cur.close()
    conn.close()

    return render_template(
        'liste_approvisionnements.html',
        approvisionnements=approvisionnements
    )


























@app.route('/detail_approvisionnement/<int:numero_appro>')
def detail_approvisionnement(numero_appro):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)

    # Récupérer l'entête
    cur.execute("""
        SELECT numero_appro, date, COUNT(*) AS nb_lignes, SUM(montant) AS total_montant
        FROM approvisionnement
        WHERE numero_appro = %s
        GROUP BY numero_appro, date
    """, (numero_appro,))
    appro = cur.fetchone()

    # Récupérer les détails
    cur.execute("""
        SELECT a.codeproduit, p.nom, a.quantite, a.prix, a.montant
        FROM approvisionnement a
        JOIN produit p ON p.code_produit = a.codeproduit
        WHERE a.numero_appro = %s
    """, (numero_appro,))
    details = cur.fetchall()

    cur.close()
    conn.close()

    return render_template("detail_approvisionnement.html", appro=appro, details=details)

















# ---------- Vue stock et alertes ----------







@app.route('/suivi_stock')
def suivi_stock():
    conn = get_connection()
    cur = conn.cursor()

    # Récupération des produits et stock de base
    cur.execute("""
        SELECT p.code_produit, p.nom, p.stock_initial,
            COALESCE(SUM(a.quantite), 0) AS total_appro,
            COALESCE(SUM(a.montant), 0) AS montant_appro,
            COALESCE(SUM(df.quantite), 0) AS total_ventes,
            (p.stock_initial + COALESCE(SUM(a.quantite),0) - COALESCE(SUM(df.quantite),0)) AS stock_reel_calcul
        FROM produit p
        LEFT JOIN approvisionnement a ON a.codeproduit = p.code_produit
        LEFT JOIN detail_facture df ON df.id_produit = p.id
        LEFT JOIN facture f ON df.id_facture = f.id
        GROUP BY p.code_produit, p.nom, p.stock_initial
        ORDER BY p.code_produit
    """)
    produits = cur.fetchall()

    produits_data = []
    for row in produits:
        produits_data.append({
            "code_produit": row[0],
            "nom": row[1],
            "stock_initial": row[2],
            "total_appro": row[3],
            "montant_appro": row[4],
            "total_ventes": row[5],
            "stock_reel_calcul": row[6]
        })

    # Historique approvisionnements
    cur.execute("""
        SELECT p.code_produit, ae.date, SUM(a.quantite) AS qte_appro
        FROM approvisionnement a
        JOIN produit p ON a.codeproduit = p.code_produit
        JOIN approvisionnement_entete ae ON a.numero_appro = ae.numero_appro
        GROUP BY p.code_produit, ae.date
        ORDER BY ae.date
    """)
    historique_appro = cur.fetchall()

    # Historique ventes
    cur.execute("""
        SELECT p.code_produit, f.date_facture, SUM(df.quantite) AS qte_vente
        FROM detail_facture df
        JOIN produit p ON df.id_produit = p.id
        JOIN facture f ON df.id_facture = f.id
        GROUP BY p.code_produit, f.date_facture
        ORDER BY f.date_facture
    """)
    historique_ventes = cur.fetchall()

    # Préparer les données pour le graphique
    historique = defaultdict(lambda: {"appro": [], "ventes": []})
    dates_set = set()

    for code, date, qte in historique_appro:
        historique[code]["appro"].append({"date": date.strftime("%Y-%m-%d"), "qte": qte})
        dates_set.add(date.strftime("%Y-%m-%d"))

    for code, date, qte in historique_ventes:
        historique[code]["ventes"].append({"date": date.strftime("%Y-%m-%d"), "qte": qte})
        dates_set.add(date.strftime("%Y-%m-%d"))

    dates_sorted = sorted(list(dates_set))

    cur.close()
    conn.close()

    return render_template(
        "suivi_stock.html",
        produits=produits_data,
        historique=historique,
        dates=dates_sorted
    )









@app.route("/etat_approvisionnements")
def etat_approvisionnements():
    conn = get_connection()
    cur = conn.cursor()
    
    cur.execute("""
        SELECT numero_appro, date, SUM(montant) as total_montant
        FROM approvisionnement
        GROUP BY numero_appro, date
        ORDER BY date DESC
    """)
    approvisionnements = cur.fetchall()
    
    cur.close()
    conn.close()
    
    # Convertir les tuples en dictionnaires pour utiliser dans Jinja2
    approvisionnements = [
        {"numero_appro": row[0], "date": row[1], "total_montant": row[2]} 
        for row in approvisionnements
    ]
    
    return render_template("etat_approvisionnements.html", approvisionnements=approvisionnements)




@app.route('/top_produits', methods=['GET', 'POST'])
def top_produits():
    produits = []
    if request.method == 'POST':
        date_debut = request.form['date_debut']
        date_fin = request.form['date_fin']
        try:
            conn = get_connection()
            cur = conn.cursor()
            query = """
                SELECT p.code,
                       p.nom,
                       SUM(df.quantite) AS total_vendu,
                       SUM(df.quantite * df.prix_unitaire) AS chiffre_affaire,
                       p.stock_reel
                FROM detail_facture df
                JOIN produit p ON df.id_produit = p.id
                JOIN facture f ON df.id_facture = f.id
                WHERE f.date_facture BETWEEN %s AND %s
                GROUP BY p.code, p.nom, p.stock_reel
                ORDER BY total_vendu DESC
                LIMIT 10;
            """
            cur.execute(query, (date_debut, date_fin))
            produits = cur.fetchall()
        except Exception as e:
            flash(f"Erreur lors de la récupération : {str(e)}", "error")
        finally:
            cur.close()
            conn.close()
    return render_template("top_produits.html", produits=produits)






@app.route('/stock_seuil', methods=['GET', 'POST'])
def stock_seuil():
    produits = []
    if request.method == 'POST':
        seuil = int(request.form['seuil'])
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute("""
                SELECT code, nom, stock_reel, prix_unitaire
                FROM produit
                WHERE stock_reel < %s
            """, (seuil,))
            produits = cur.fetchall()
        except Exception as e:
            flash(f"Erreur lors de la récupération : {str(e)}", "error")
        finally:
            cur.close()
            conn.close()
    return render_template("stock_seuil.html", produits=produits)












# ---------- Main ----------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)



