--
-- PostgreSQL database dump
--

-- Dumped from database version 16.9 (Ubuntu 16.9-1.pgdg22.04+1)
-- Dumped by pg_dump version 16.9 (Ubuntu 16.9-1.pgdg22.04+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: generer_code(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.generer_code() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    NEW.code := 'C' || LPAD(NEW.id::text, 4, '0');
    RETURN NEW;
END;
$$;


ALTER FUNCTION public.generer_code() OWNER TO postgres;

--
-- Name: generer_code_client(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.generer_code_client() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE
    dernier_id INT;
BEGIN
    -- Récupérer l'ID qui vient d'être inséré
    dernier_id := NEW.id;

    -- Générer le code client : exemple "CLT-0001", "CLT-0002", ...
    NEW.code_client := 'CLT-' || LPAD(dernier_id::TEXT, 4, '0');

    RETURN NEW;
END;
$$;


ALTER FUNCTION public.generer_code_client() OWNER TO postgres;

--
-- Name: generer_code_fournisseur(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.generer_code_fournisseur() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    NEW.code_fournisseur := 'FRN-' || LPAD(NEW.id::text, 4, '0');
    RETURN NEW;
END;
$$;


ALTER FUNCTION public.generer_code_fournisseur() OWNER TO postgres;

--
-- Name: generer_code_produit(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.generer_code_produit() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
  IF NEW.code_produit IS NULL OR NEW.code_produit = '' THEN
    NEW.code_produit := 'PRD-' || LPAD(NEW.id::text, 4, '0');
  END IF;
  RETURN NEW;
END;
$$;


ALTER FUNCTION public.generer_code_produit() OWNER TO postgres;

--
-- Name: generer_numero_facture(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.generer_numero_facture() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    NEW.numero_facture := 'FAC-' || LPAD(nextval('facture_num_seq')::text, 4, '0');
    RETURN NEW;
END;
$$;


ALTER FUNCTION public.generer_numero_facture() OWNER TO postgres;

--
-- Name: maj_stock_apres_appro(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.maj_stock_apres_appro() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    -- Met à jour le stock réel dans produit
    UPDATE produit
    SET stock = stock + NEW.quantite,
        stock_reel = stock_reel + NEW.quantite
    WHERE code_produit = NEW.codeproduit;
    RETURN NEW;
END;
$$;


ALTER FUNCTION public.maj_stock_apres_appro() OWNER TO postgres;

--
-- Name: maj_stock_apres_facture(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.maj_stock_apres_facture() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    UPDATE produit
    SET stock = stock - NEW.quantite
    WHERE code_produit = NEW.code_produit;
    RETURN NEW;
END;
$$;


ALTER FUNCTION public.maj_stock_apres_facture() OWNER TO postgres;

--
-- Name: maj_stock_facture(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.maj_stock_facture() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    UPDATE produit
    SET stock = stock - NEW.quantite
    WHERE id = NEW.id_produit;   -- correspondance avec detail_facture.id_produit

    RETURN NEW;
END;
$$;


ALTER FUNCTION public.maj_stock_facture() OWNER TO postgres;

--
-- Name: maj_stock_produit(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.maj_stock_produit() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        UPDATE produit
        SET stock = stock - NEW.quantite
        WHERE id = NEW.id_produit;

    ELSIF TG_OP = 'DELETE' THEN
        UPDATE produit
        SET stock = stock + OLD.quantite
        WHERE id = OLD.id_produit;

    ELSIF TG_OP = 'UPDATE' THEN
        -- On remet l’ancien stock avant de retirer la nouvelle quantité
        UPDATE produit
        SET stock = stock + OLD.quantite - NEW.quantite
        WHERE id = NEW.id_produit;
    END IF;

    RETURN NEW;
END;
$$;


ALTER FUNCTION public.maj_stock_produit() OWNER TO postgres;

--
-- Name: maj_totaux_facture(); Type: FUNCTION; Schema: public; Owner: postgres
--

CREATE FUNCTION public.maj_totaux_facture() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    UPDATE facture
    SET total_produits = (
            SELECT SUM(quantite) 
            FROM detail_facture 
            WHERE id_facture = NEW.id_facture
        ),
        montant_total = (
            SELECT SUM(quantite * prix_unitaire) 
            FROM detail_facture 
            WHERE id_facture = NEW.id_facture
        )
    WHERE id = NEW.id_facture;

    RETURN NEW;
END;
$$;


ALTER FUNCTION public.maj_totaux_facture() OWNER TO postgres;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: approvisionnement; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.approvisionnement (
    id integer NOT NULL,
    codeproduit character varying(50),
    quantite integer NOT NULL,
    prix numeric(10,2) NOT NULL,
    montant numeric(10,2) GENERATED ALWAYS AS (((quantite)::numeric * prix)) STORED,
    date date DEFAULT CURRENT_DATE,
    mois integer GENERATED ALWAYS AS (EXTRACT(month FROM date)) STORED,
    annee integer GENERATED ALWAYS AS (EXTRACT(year FROM date)) STORED,
    numero_appro bigint
);


ALTER TABLE public.approvisionnement OWNER TO postgres;

--
-- Name: approvisionnement_entete; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.approvisionnement_entete (
    numero_appro bigint NOT NULL,
    date date DEFAULT CURRENT_DATE,
    total_montant numeric(12,2),
    total_lignes integer
);


ALTER TABLE public.approvisionnement_entete OWNER TO postgres;

--
-- Name: approvisionnement_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.approvisionnement_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.approvisionnement_id_seq OWNER TO postgres;

--
-- Name: approvisionnement_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.approvisionnement_id_seq OWNED BY public.approvisionnement.id;


--
-- Name: client; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.client (
    id integer NOT NULL,
    nom character varying(100) NOT NULL,
    adresse text,
    telephone character varying(20),
    code_client character varying(100)
);


ALTER TABLE public.client OWNER TO postgres;

--
-- Name: client_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.client_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.client_id_seq OWNER TO postgres;

--
-- Name: client_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.client_id_seq OWNED BY public.client.id;


--
-- Name: detail_facture; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.detail_facture (
    id integer NOT NULL,
    id_facture integer,
    id_produit integer,
    quantite integer NOT NULL,
    prix_total numeric(12,2) NOT NULL,
    prix_unitaire numeric(10,2)
);


ALTER TABLE public.detail_facture OWNER TO postgres;

--
-- Name: detail_facture_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.detail_facture_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.detail_facture_id_seq OWNER TO postgres;

--
-- Name: detail_facture_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.detail_facture_id_seq OWNED BY public.detail_facture.id;


--
-- Name: facture; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.facture (
    id integer NOT NULL,
    numero_facture character varying(20) NOT NULL,
    date_facture timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    montant_total numeric(12,2) DEFAULT 0,
    total_produits integer DEFAULT 0,
    id_client integer,
    mois integer,
    annee integer,
    paye numeric DEFAULT 0
);


ALTER TABLE public.facture OWNER TO postgres;

--
-- Name: facture_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.facture_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.facture_id_seq OWNER TO postgres;

--
-- Name: facture_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.facture_id_seq OWNED BY public.facture.id;


--
-- Name: facture_num_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.facture_num_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.facture_num_seq OWNER TO postgres;

--
-- Name: fournisseur; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.fournisseur (
    id integer NOT NULL,
    nom character varying(100) NOT NULL,
    adresse text,
    telephone character varying(20),
    code_fournisseur character varying(100)
);


ALTER TABLE public.fournisseur OWNER TO postgres;

--
-- Name: fournisseur_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.fournisseur_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.fournisseur_id_seq OWNER TO postgres;

--
-- Name: fournisseur_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.fournisseur_id_seq OWNED BY public.fournisseur.id;


--
-- Name: produit; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.produit (
    id integer NOT NULL,
    code character varying(50) NOT NULL,
    nom character varying(100) NOT NULL,
    prix_unitaire numeric(10,2) NOT NULL,
    stock integer DEFAULT 0,
    id_fournisseur integer,
    code_produit text,
    stock_initial integer DEFAULT 0,
    stock_reel integer DEFAULT 0
);


ALTER TABLE public.produit OWNER TO postgres;

--
-- Name: produit_code_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.produit_code_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.produit_code_seq OWNER TO postgres;

--
-- Name: produit_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.produit_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.produit_id_seq OWNER TO postgres;

--
-- Name: produit_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.produit_id_seq OWNED BY public.produit.id;


--
-- Name: vue_stock; Type: VIEW; Schema: public; Owner: postgres
--

CREATE VIEW public.vue_stock AS
 SELECT p.id AS id_produit,
    p.code_produit,
    p.nom,
    COALESCE(sum(a.quantite), (0)::bigint) AS total_appro,
    COALESCE(sum(df.quantite), (0)::bigint) AS total_vendu,
    (COALESCE(sum(a.quantite), (0)::bigint) - COALESCE(sum(df.quantite), (0)::bigint)) AS stock_reel
   FROM ((public.produit p
     LEFT JOIN public.approvisionnement a ON (((a.codeproduit)::text = p.code_produit)))
     LEFT JOIN public.detail_facture df ON ((df.id_produit = p.id)))
  GROUP BY p.id, p.code_produit, p.nom;


ALTER VIEW public.vue_stock OWNER TO postgres;

--
-- Name: approvisionnement id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.approvisionnement ALTER COLUMN id SET DEFAULT nextval('public.approvisionnement_id_seq'::regclass);


--
-- Name: client id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.client ALTER COLUMN id SET DEFAULT nextval('public.client_id_seq'::regclass);


--
-- Name: detail_facture id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.detail_facture ALTER COLUMN id SET DEFAULT nextval('public.detail_facture_id_seq'::regclass);


--
-- Name: facture id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.facture ALTER COLUMN id SET DEFAULT nextval('public.facture_id_seq'::regclass);


--
-- Name: fournisseur id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.fournisseur ALTER COLUMN id SET DEFAULT nextval('public.fournisseur_id_seq'::regclass);


--
-- Name: produit id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.produit ALTER COLUMN id SET DEFAULT nextval('public.produit_id_seq'::regclass);


--
-- Data for Name: approvisionnement; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.approvisionnement (id, codeproduit, quantite, prix, date, numero_appro) FROM stdin;
1	PRD-0003	10	5000.00	2025-08-28	1
2	PRD-0007	3	50000.00	2025-08-28	1756372816
3	PRD-0003	56	25000.00	2025-08-28	1756375540
4	iphone x	10	250000.00	2025-08-28	1756375645
\.


--
-- Data for Name: approvisionnement_entete; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.approvisionnement_entete (numero_appro, date, total_montant, total_lignes) FROM stdin;
1	2025-08-28	\N	\N
1756372816	2025-08-28	\N	\N
1756375540	2025-08-28	\N	\N
1756375645	2025-08-28	\N	\N
\.


--
-- Data for Name: client; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.client (id, nom, adresse, telephone, code_client) FROM stdin;
1	Alice Dupont	Paris	0600000001	\N
2	Karim Ndiaye	Dakar	770000002	\N
3	Fatou Sy	Bamako	760000003	\N
4	Jean Mbaye	Abidjan	750000004	\N
5	Awa Diallo	Ouagadougou	740000005	\N
6	Momo	dakar	77652803	ms
7	omega  info	dakar	221776542803	CLT-0007
\.


--
-- Data for Name: detail_facture; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.detail_facture (id, id_facture, id_produit, quantite, prix_total, prix_unitaire) FROM stdin;
1	1	1	2	10000.00	5000.00
2	2	1	1	5000.00	5000.00
3	3	1	1	5000.00	5000.00
4	4	1	1	5000.00	5000.00
5	5	1	1	5000.00	5000.00
6	6	1	2	10000.00	5000.00
7	7	1	1	5000.00	5000.00
8	8	1	1	5000.00	5000.00
9	9	1	1	5000.00	5000.00
10	10	1	11	55000.00	5000.00
11	11	1	11	55000.00	5000.00
12	12	1	11	55000.00	5000.00
13	13	1	11	55000.00	5000.00
14	14	1	11	55000.00	5000.00
15	15	8	4	600000.00	150000.00
\.


--
-- Data for Name: facture; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.facture (id, numero_facture, date_facture, montant_total, total_produits, id_client, mois, annee, paye) FROM stdin;
1	FAC-0050	2025-08-28 00:00:00	10000.00	2	1	\N	\N	0
2	FAC-0051	2025-08-28 00:00:00	5000.00	1	4	\N	\N	0
3	FAC-0052	2025-08-28 00:00:00	5000.00	1	5	\N	\N	0
4	FAC-0053	2025-08-28 00:00:00	5000.00	1	5	\N	\N	0
5	FAC-0054	2025-08-28 00:00:00	5000.00	1	5	\N	\N	0
6	FAC-0055	2025-08-28 00:00:00	10000.00	2	1	\N	\N	0
7	FAC-0056	2025-08-28 00:00:00	5000.00	1	5	\N	\N	0
8	FAC-0057	2025-08-28 00:00:00	5000.00	1	5	\N	\N	0
9	FAC-0058	2025-08-28 00:00:00	5000.00	1	5	\N	\N	0
10	FAC-0059	2025-08-28 00:00:00	55000.00	11	5	\N	\N	0
11	FAC-0060	2025-08-28 00:00:00	55000.00	11	5	\N	\N	0
12	FAC-0061	2025-08-28 00:00:00	55000.00	11	5	\N	\N	0
13	FAC-0062	2025-08-28 00:00:00	55000.00	11	5	\N	\N	0
14	FAC-0063	2025-08-28 00:00:00	55000.00	11	5	\N	\N	0
15	FAC-0064	2025-08-28 00:00:00	600000.00	4	5	\N	\N	0
\.


--
-- Data for Name: fournisseur; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.fournisseur (id, nom, adresse, telephone, code_fournisseur) FROM stdin;
1	A	C	D	\N
4	cisco	dk	0034751500	FRN-0004
3	cisco  resealler	south africa	4234751500	FRN-0003
\.


--
-- Data for Name: produit; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.produit (id, code, nom, prix_unitaire, stock, id_fournisseur, code_produit, stock_initial, stock_reel) FROM stdin;
2	C0002	processeur i7	150000.00	0	\N	PRD-0004	0	0
3	C0003	corei9	200000.00	0	\N	PRD-0005	0	0
4	C0004	corei9	250000.00	0	\N	PRD-0006	0	0
6	C0006	uc hp	40000.00	0	\N	PRD-0008	0	0
7	C0007	routeur wifi	12000.00	0	\N	PRD-0010	0	0
9	C0009	uc core i5	35000.00	0	\N	uc core i5	0	0
5	C0005	laptop hp	50000.00	3	\N	PRD-0007	0	3
1	C0001	ddr4	5000.00	-132	\N	PRD-0003	0	66
8	C0008	iphone x	150000.00	-2	\N	iphone x	0	10
\.


--
-- Name: approvisionnement_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.approvisionnement_id_seq', 4, true);


--
-- Name: client_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.client_id_seq', 7, true);


--
-- Name: detail_facture_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.detail_facture_id_seq', 15, true);


--
-- Name: facture_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.facture_id_seq', 15, true);


--
-- Name: facture_num_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.facture_num_seq', 64, true);


--
-- Name: fournisseur_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.fournisseur_id_seq', 4, true);


--
-- Name: produit_code_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.produit_code_seq', 8, true);


--
-- Name: produit_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.produit_id_seq', 9, true);


--
-- Name: approvisionnement_entete approvisionnement_entete_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.approvisionnement_entete
    ADD CONSTRAINT approvisionnement_entete_pkey PRIMARY KEY (numero_appro);


--
-- Name: approvisionnement approvisionnement_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.approvisionnement
    ADD CONSTRAINT approvisionnement_pkey PRIMARY KEY (id);


--
-- Name: client client_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.client
    ADD CONSTRAINT client_pkey PRIMARY KEY (id);


--
-- Name: detail_facture detail_facture_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.detail_facture
    ADD CONSTRAINT detail_facture_pkey PRIMARY KEY (id);


--
-- Name: facture facture_numero_facture_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.facture
    ADD CONSTRAINT facture_numero_facture_key UNIQUE (numero_facture);


--
-- Name: facture facture_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.facture
    ADD CONSTRAINT facture_pkey PRIMARY KEY (id);


--
-- Name: fournisseur fournisseur_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.fournisseur
    ADD CONSTRAINT fournisseur_pkey PRIMARY KEY (id);


--
-- Name: produit produit_code_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.produit
    ADD CONSTRAINT produit_code_key UNIQUE (code);


--
-- Name: produit produit_code_produit_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.produit
    ADD CONSTRAINT produit_code_produit_key UNIQUE (code_produit);


--
-- Name: produit produit_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.produit
    ADD CONSTRAINT produit_pkey PRIMARY KEY (id);


--
-- Name: idx_facture_numero; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX idx_facture_numero ON public.facture USING btree (numero_facture);


--
-- Name: idx_produit_code; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX idx_produit_code ON public.produit USING btree (code);


--
-- Name: produit trg_code; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_code BEFORE INSERT ON public.produit FOR EACH ROW EXECUTE FUNCTION public.generer_code();


--
-- Name: fournisseur trg_code_fournisseur; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_code_fournisseur BEFORE INSERT ON public.fournisseur FOR EACH ROW EXECUTE FUNCTION public.generer_code_fournisseur();


--
-- Name: produit trg_code_produit; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_code_produit BEFORE INSERT ON public.produit FOR EACH ROW EXECUTE FUNCTION public.generer_code_produit();


--
-- Name: produit trg_gener_code; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_gener_code BEFORE INSERT ON public.produit FOR EACH ROW EXECUTE FUNCTION public.generer_code_produit();


--
-- Name: approvisionnement trg_maj_stock_appro; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_maj_stock_appro AFTER INSERT ON public.approvisionnement FOR EACH ROW EXECUTE FUNCTION public.maj_stock_apres_appro();


--
-- Name: detail_facture trg_maj_stock_facture; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_maj_stock_facture AFTER INSERT ON public.detail_facture FOR EACH ROW EXECUTE FUNCTION public.maj_stock_facture();


--
-- Name: detail_facture trg_maj_stock_produit; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_maj_stock_produit AFTER INSERT OR DELETE OR UPDATE ON public.detail_facture FOR EACH ROW EXECUTE FUNCTION public.maj_stock_produit();


--
-- Name: detail_facture trg_maj_stock_produit2; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_maj_stock_produit2 AFTER INSERT OR DELETE OR UPDATE ON public.detail_facture FOR EACH ROW EXECUTE FUNCTION public.maj_stock_produit();


--
-- Name: detail_facture trg_maj_totaux_facture; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_maj_totaux_facture AFTER INSERT OR DELETE OR UPDATE ON public.detail_facture FOR EACH ROW EXECUTE FUNCTION public.maj_totaux_facture();


--
-- Name: facture trg_numero_facture; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trg_numero_facture BEFORE INSERT ON public.facture FOR EACH ROW EXECUTE FUNCTION public.generer_numero_facture();


--
-- Name: client trigger_code_client; Type: TRIGGER; Schema: public; Owner: postgres
--

CREATE TRIGGER trigger_code_client BEFORE INSERT ON public.client FOR EACH ROW EXECUTE FUNCTION public.generer_code_client();


--
-- Name: approvisionnement approvisionnement_codeproduit_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.approvisionnement
    ADD CONSTRAINT approvisionnement_codeproduit_fkey FOREIGN KEY (codeproduit) REFERENCES public.produit(code_produit);


--
-- Name: approvisionnement approvisionnement_entete_fk; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.approvisionnement
    ADD CONSTRAINT approvisionnement_entete_fk FOREIGN KEY (numero_appro) REFERENCES public.approvisionnement_entete(numero_appro);


--
-- Name: detail_facture detail_facture_id_facture_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.detail_facture
    ADD CONSTRAINT detail_facture_id_facture_fkey FOREIGN KEY (id_facture) REFERENCES public.facture(id) ON DELETE CASCADE;


--
-- Name: detail_facture detail_facture_id_produit_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.detail_facture
    ADD CONSTRAINT detail_facture_id_produit_fkey FOREIGN KEY (id_produit) REFERENCES public.produit(id) ON DELETE CASCADE;


--
-- Name: facture facture_id_client_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.facture
    ADD CONSTRAINT facture_id_client_fkey FOREIGN KEY (id_client) REFERENCES public.client(id);


--
-- Name: produit produit_id_fournisseur_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.produit
    ADD CONSTRAINT produit_id_fournisseur_fkey FOREIGN KEY (id_fournisseur) REFERENCES public.fournisseur(id) ON DELETE SET NULL;


--
-- PostgreSQL database dump complete
--

