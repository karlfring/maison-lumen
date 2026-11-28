#!/usr/bin/env python3
"""
Générateur de données e-commerce FICTIVES au format WooCommerce.

Marque imaginaire : "Maison Lumen", maison parisienne d'accessoires
(foulards en soie, mode, bijoux, parfums, maison, bain).

Toutes les données sont inventées. Aucune donnée réelle de client ou
de marque n'est utilisée. Les colonnes reprennent les champs d'un
export de commandes WooCommerce (avec les métadonnées natives
d'attribution _wc_order_attribution_*, disponibles depuis WooCommerce 8.5),
pour que le pipeline puisse ensuite recevoir un vrai export.

Usage :
    python scripts/generate_data.py --seed 42 --out data/raw
"""

import argparse
import calendar
import hashlib
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Paramètres généraux
# ---------------------------------------------------------------------------
START = date(2023, 1, 1)
END = date(2026, 10, 31)
# Les commandes passées avant cette date n'ont pas de données d'attribution
# (fonctionnalité arrivée avec WooCommerce 8.5, début 2024).
ATTRIBUTION_START = date(2024, 2, 1)
FREE_SHIPPING_THRESHOLD = 200.0
SITE = "https://www.maison-lumen.example"

# ---------------------------------------------------------------------------
# Catalogue
# (gamme, sous-catégorie): (nb produits, prix min, prix max, poids de base)
# ---------------------------------------------------------------------------
CATALOG = {
    ("Foulards", "Grands carrés"): (14, 160, 260, 1.00),
    ("Foulards", "Petits carrés"): (10, 85, 125, 0.90),
    ("Foulards", "Rubans"): (8, 45, 70, 0.70),
    ("Foulards", "Écharpes"): (8, 120, 220, 0.60),
    ("Mode", "Capes et ponchos"): (6, 260, 450, 0.25),
    ("Mode", "Robes"): (5, 290, 490, 0.15),
    ("Accessoires", "Bijoux"): (12, 55, 180, 0.60),
    ("Accessoires", "Sacs et pochettes"): (6, 130, 320, 0.30),
    ("Accessoires", "Accessoires cheveux"): (6, 35, 70, 0.35),
    ("Parfums", "Parfums"): (4, 95, 145, 0.25),
    ("Maison", "Bougies"): (6, 45, 75, 0.40),
    ("Maison", "Coussins"): (6, 85, 140, 0.25),
    ("Maison", "Art de la table"): (8, 40, 120, 0.20),
    ("Maison", "Affiches"): (5, 60, 120, 0.12),
    ("Bain", "Paréos et serviettes"): (6, 70, 150, 0.20),
}

NAME_TPL = {
    "Grands carrés": ["Carré de soie {c} 90"],
    "Petits carrés": ["Carré de soie {c} 55"],
    "Rubans": ["Ruban de soie {c}"],
    "Écharpes": ["Écharpe {c}"],
    "Capes et ponchos": ["Cape {c}", "Poncho {c}"],
    "Robes": ["Robe {c}"],
    "Bijoux": ["Boucle d'oreille {c} (à l'unité)", "Collier {c}", "Bracelet {c}", "Bague {c}"],
    "Sacs et pochettes": ["Pochette {c}", "Sac {c}"],
    "Accessoires cheveux": ["Chouchou {c}", "Barrette {c}"],
    "Parfums": ["Eau de parfum {c} femme", "Eau de parfum {c} homme"],
    "Bougies": ["Bougie parfumée {c}"],
    "Coussins": ["Coussin {c}"],
    "Art de la table": ["Assiette {c}", "Plateau {c}", "Serviettes de table {c}"],
    "Affiches": ["Affiche {c}"],
    "Paréos et serviettes": ["Paréo {c}", "Serviette de plage {c}"],
}

COLORS = ["Ivoire", "Corail", "Émeraude", "Indigo", "Sable", "Bordeaux", "Ocre", "Rose poudré"]

# Collections (motifs) et date de lancement
COLLECTIONS = [
    ("Jardin d'Hiver", date(2023, 1, 1)),
    ("Riviera", date(2023, 4, 1)),
    ("Art Déco", date(2023, 9, 1)),
    ("Safari Doré", date(2024, 3, 1)),
    ("Bleu Nuit", date(2024, 9, 15)),
    ("Mosaïque", date(2025, 3, 1)),
    ("Belle Époque", date(2025, 9, 15)),
    ("Lagune", date(2026, 3, 1)),
    ("Velours", date(2026, 9, 15)),
]

# Saisonnalité par gamme ou sous-catégorie (mois -> multiplicateur)
SEASON = {
    "Bain": {5: 1.8, 6: 2.4, 7: 2.2, 8: 1.3, 11: 0.4, 12: 0.4, 1: 0.3, 2: 0.4},
    "Maison": {11: 1.6, 12: 2.0},
    "Parfums": {11: 1.5, 12: 2.0, 5: 1.3},
    "Écharpes": {10: 1.6, 11: 1.8, 12: 1.8, 1: 1.6, 2: 1.3, 6: 0.3, 7: 0.3},
    "Foulards": {2: 1.2, 5: 1.3, 12: 1.3},
}

# Affinité gamme x canal d'acquisition
AFFINITY = {
    "instagram_ref": {"Foulards": 1.3, "Accessoires": 1.5, "Maison": 0.6, "Mode": 0.8},
    "instagram_utm": {"Accessoires": 1.8, "Foulards": 1.1, "Maison": 0.5, "Mode": 0.5},
    "organic": {"Maison": 1.8, "Parfums": 1.5, "Foulards": 0.9},
    "pinterest": {"Maison": 2.2, "Bain": 1.4, "Foulards": 0.8},
    "referral_blog": {"Foulards": 1.4, "Mode": 1.3},
    "salon": {"Foulards": 1.5, "Mode": 2.0, "Maison": 0.7},
    "typein": {},
    "newsletter": {"Foulards": 1.2},
    "pro": {"Foulards": 1.6, "Accessoires": 1.2, "Mode": 0.3, "Parfums": 0.5},
}

# Profil de fidélité selon le canal d'acquisition : (fidèle, régulier, unique)
LOYALTY = {
    "salon": (0.30, 0.35, 0.35),
    "typein": (0.22, 0.30, 0.48),
    "newsletter": (0.20, 0.30, 0.50),
    "referral_blog": (0.12, 0.28, 0.60),
    "organic": (0.12, 0.25, 0.63),
    "instagram_ref": (0.12, 0.25, 0.63),
    "pinterest": (0.08, 0.22, 0.70),
    "instagram_utm": (0.05, 0.15, 0.80),
}

# Mix des canaux pour les nouveaux clients "hors événements"
NEW_CHANNEL_MIX = {
    "instagram_ref": 0.24,
    "organic": 0.21,
    "typein": 0.20,
    "newsletter": 0.08,
    "referral_blog": 0.09,
    "pinterest": 0.06,
    "instagram_utm": 0.06,
    "salon": 0.06,
}

# Canal des commandes de rachat
REPEAT_CHANNEL_MIX = {
    "typein": 0.38,
    "newsletter": 0.30,
    "instagram_ref": 0.15,
    "organic": 0.10,
    "salon": 0.07,
}

# Campagnes Instagram (mois -> nom de campagne) et salons / pop-up stores
INSTA_CAMPAIGNS = {
    (2024, 5): "insta_fete_des_meres_2024",
    (2024, 11): "insta_noel_2024",
    (2025, 5): "insta_fete_des_meres_2025",
    (2025, 11): "insta_noel_2025",
    (2026, 5): "insta_fete_des_meres_2026",
    (2026, 9): "insta_lancement_velours",
}
SALONS = {
    (2023, 3): "paris", (2023, 10): "paris", (2023, 12): "paris",
    (2024, 3): "paris", (2024, 10): "paris", (2024, 12): "paris",
    (2025, 3): "paris", (2025, 10): "lyon", (2025, 12): "paris",
    (2026, 3): "paris", (2026, 10): "paris",
}

# Saisonnalité des nouveaux clients
NEW_CUSTOMER_SEASON = {1: 0.7, 2: 1.0, 3: 0.9, 4: 0.9, 5: 1.15, 6: 0.9,
                       7: 0.7, 8: 0.5, 9: 0.9, 10: 1.0, 11: 1.4, 12: 2.0}

# ---------------------------------------------------------------------------
# Géographie : (ville, code postal, pays, zone, poids)
# Seuls ville / code postal / pays apparaissent dans l'export, comme dans
# WooCommerce. Le code INSEE se retrouve ensuite dans le pipeline via la base
# officielle des codes postaux.
# ---------------------------------------------------------------------------
PARIS_W = {1: 1.2, 2: 1.0, 3: 1.6, 4: 1.4, 5: 1.4, 6: 2.2, 7: 2.4, 8: 1.8, 9: 1.6, 10: 1.0,
           11: 1.6, 12: 1.0, 13: 0.7, 14: 1.0, 15: 1.8, 16: 3.0, 17: 2.2, 18: 0.8, 19: 0.4, 20: 0.5}

GEO = [("Paris", f"750{a:02d}", "FR", "paris", w) for a, w in PARIS_W.items()] + [
    ("Neuilly-sur-Seine", "92200", "FR", "idf", 3.0),
    ("Boulogne-Billancourt", "92100", "FR", "idf", 3.0),
    ("Levallois-Perret", "92300", "FR", "idf", 2.0),
    ("Saint-Cloud", "92210", "FR", "idf", 1.2),
    ("Rueil-Malmaison", "92500", "FR", "idf", 1.2),
    ("Issy-les-Moulineaux", "92130", "FR", "idf", 1.0),
    ("Meudon", "92190", "FR", "idf", 0.8),
    ("Sceaux", "92330", "FR", "idf", 0.6),
    ("Versailles", "78000", "FR", "idf", 2.0),
    ("Saint-Germain-en-Laye", "78100", "FR", "idf", 1.8),
    ("Le Vésinet", "78110", "FR", "idf", 0.8),
    ("Le Chesnay-Rocquencourt", "78150", "FR", "idf", 0.6),
    ("Vincennes", "94300", "FR", "idf", 1.5),
    ("Saint-Mandé", "94160", "FR", "idf", 0.8),
    ("Nogent-sur-Marne", "94130", "FR", "idf", 0.7),
    ("Montreuil", "93100", "FR", "idf", 0.8),
    ("Fontainebleau", "77300", "FR", "idf", 0.5),
    ("Chantilly", "60500", "FR", "hors_idf", 0.4),
    ("Lyon", "69006", "FR", "grande_ville", 1.2),
    ("Lyon", "69002", "FR", "grande_ville", 0.6),
    ("Bordeaux", "33000", "FR", "grande_ville", 1.2),
    ("Marseille", "13008", "FR", "grande_ville", 0.8),
    ("Nice", "06000", "FR", "grande_ville", 0.9),
    ("Lille", "59000", "FR", "grande_ville", 0.7),
    ("Nantes", "44000", "FR", "grande_ville", 0.7),
    ("Toulouse", "31000", "FR", "grande_ville", 0.6),
    ("Strasbourg", "67000", "FR", "grande_ville", 0.5),
    ("Rennes", "35000", "FR", "grande_ville", 0.5),
    ("Montpellier", "34000", "FR", "grande_ville", 0.5),
    ("Aix-en-Provence", "13100", "FR", "grande_ville", 0.6),
    ("Cannes", "06400", "FR", "station", 0.5),
    ("Biarritz", "64200", "FR", "station", 0.5),
    ("Deauville", "14800", "FR", "station", 0.4),
    ("La Baule-Escoublac", "44500", "FR", "station", 0.4),
    ("Arcachon", "33120", "FR", "station", 0.3),
    ("Le Touquet-Paris-Plage", "62520", "FR", "station", 0.3),
    ("Saint-Tropez", "83990", "FR", "station", 0.2),
    ("Megève", "74120", "FR", "station", 0.2),
    ("Annecy", "74000", "FR", "station", 0.4),
    ("Dijon", "21000", "FR", "ville_moyenne", 0.25),
    ("Reims", "51100", "FR", "ville_moyenne", 0.25),
    ("Tours", "37000", "FR", "ville_moyenne", 0.25),
    ("Grenoble", "38000", "FR", "ville_moyenne", 0.25),
    ("Metz", "57000", "FR", "ville_moyenne", 0.25),
    ("Nancy", "54000", "FR", "ville_moyenne", 0.25),
    ("Rouen", "76000", "FR", "ville_moyenne", 0.25),
    ("Caen", "14000", "FR", "ville_moyenne", 0.25),
    ("Angers", "49000", "FR", "ville_moyenne", 0.25),
    ("Orléans", "45000", "FR", "ville_moyenne", 0.25),
    ("Bruxelles", "1050", "BE", "international", 1.5),
    ("Genève", "1204", "CH", "international", 1.0),
    ("Luxembourg", "L-2449", "LU", "international", 0.6),
    ("Monaco", "98000", "MC", "international", 0.5),
    ("London", "SW3 4LY", "GB", "international", 0.8),
    ("New York", "10021", "US", "international", 0.5),
    ("Milano", "20121", "IT", "international", 0.3),
    ("Madrid", "28001", "ES", "international", 0.2),
    ("Berlin", "10117", "DE", "international", 0.2),
]
EU = {"FR", "MC", "BE", "LU", "IT", "ES", "DE"}
SHIPPING = {"FR": 9.90, "MC": 9.90, "BE": 15.0, "LU": 15.0, "IT": 15.0, "ES": 15.0,
            "DE": 15.0, "CH": 25.0, "GB": 30.0, "US": 30.0}

PRO_CITIES = ["Biarritz", "Deauville", "La Baule-Escoublac", "Annecy", "Cannes", "Arcachon",
              "Le Touquet-Paris-Plage", "Bordeaux", "Lyon", "Aix-en-Provence", "Nantes", "Lille",
              "Bruxelles", "Genève", "Paris", "Saint-Germain-en-Laye", "Versailles", "Megève"]


def h(text: str) -> str:
    """Empreinte anonymisée d'un e-mail (comme un export où l'e-mail a été haché)."""
    return hashlib.sha256(text.encode()).hexdigest()[:16]


class Generator:
    def __init__(self, seed: int):
        self.rng = np.random.default_rng(seed)
        self.products = self._build_products()
        self.geo = pd.DataFrame(GEO, columns=["city", "postcode", "country", "zone", "w"])
        self.customers = []
        self.orders = []
        self.items = []
        self._order_id = 1000
        self._line_id = 1
        self._wc_customer_id = 1  # 1 = compte administrateur
        self._email_n = 0

    # ------------------------------------------------------------------ catalogue
    def _build_products(self) -> pd.DataFrame:
        rng = self.rng
        rows, pid, sku_n = [], 101, 1
        for (parent, child), (n, pmin, pmax, w) in CATALOG.items():
            tpls = NAME_TPL[child]
            offset = int(rng.integers(len(COLLECTIONS)))
            for i in range(n):
                coll, launch = COLLECTIONS[(i + offset) % len(COLLECTIONS)]
                tpl = tpls[i % len(tpls)]
                name = f"{tpl.format(c=coll)}, {COLORS[i % len(COLORS)]}"
                price = float(round(rng.uniform(pmin, pmax) / 5) * 5)
                rows.append({
                    "id": pid, "sku": f"ML-{parent[:3].upper()}-{sku_n:04d}", "name": name,
                    "parent": parent, "child": child, "collection": coll, "launch": launch,
                    "price": price, "pop": float(rng.lognormal(0, 0.6)) * w,
                    "stock": int(rng.integers(0, 40)),
                })
                pid += int(rng.integers(1, 4))
                sku_n += 1
        return pd.DataFrame(rows)

    def _product_weights(self, d: date, channel: str) -> np.ndarray:
        p = self.products
        avail = (p["launch"] <= d).to_numpy()
        days = np.array([(d - l).days for l in p["launch"]])
        recency = 1 + 1.5 * np.exp(-np.clip(days, 0, None) / 60)
        season = np.array([
            SEASON.get(par, {}).get(d.month, 1.0) * SEASON.get(ch, {}).get(d.month, 1.0)
            for par, ch in zip(p["parent"], p["child"])
        ])
        aff = np.array([AFFINITY.get(channel, {}).get(par, 1.0) for par in p["parent"]])
        w = p["pop"].to_numpy() * recency * season * aff * avail
        return w / w.sum()

    # ------------------------------------------------------------------ helpers
    def _sample_day(self, y: int, m: int) -> date:
        n = calendar.monthrange(y, m)[1]
        w = np.ones(n)
        if m == 12:
            w[:20], w[20:] = 3.0, 0.4
        elif m == 5:
            w[:26] *= 1.5
        elif m == 2:
            w[:14] *= 1.6
        return date(y, m, int(self.rng.choice(n, p=w / w.sum())) + 1)

    def _sample_time(self, d: date) -> datetime:
        hw = np.array([1, .5, .3, .2, .2, .3, .8, 1.5, 2, 2.2, 2.5, 2.6,
                       3, 2.8, 2.5, 2.4, 2.5, 2.8, 3.2, 3.8, 4.2, 4.4, 3.5, 2])
        hour = int(self.rng.choice(24, p=hw / hw.sum()))
        return datetime(d.year, d.month, d.day, hour, int(self.rng.integers(60)), int(self.rng.integers(60)))

    def _pick(self, mix: dict) -> str:
        keys = list(mix)
        p = np.array([mix[k] for k in keys], dtype=float)
        return keys[int(self.rng.choice(len(keys), p=p / p.sum()))]

    def _sample_geo(self, channel: str, salon_city: str | None = None) -> dict:
        g = self.geo
        w = g["w"].to_numpy().copy()
        if channel == "salon":
            if salon_city == "lyon":
                w = np.where(g["city"] == "Lyon", 30.0, w * 0.3)
            else:
                w = np.where(g["zone"].isin(["paris", "idf"]), w * 4, w * 0.4)
        if channel == "instagram_utm":
            w = np.where(g["zone"] == "international", w * 0.4, w)
        row = g.iloc[int(self.rng.choice(len(g), p=w / w.sum()))]
        return {"city": row["city"], "postcode": row["postcode"], "country": row["country"]}

    def _new_email(self) -> str:
        self._email_n += 1
        return h(f"client{self._email_n}@exemple.invalid")

    # ------------------------------------------------------------------ clients
    def _new_customer(self, d: date, channel: str, salon_city=None, is_pro=False) -> dict:
        rng = self.rng
        if is_pro:
            city = rng.choice(PRO_CITIES)
            geo_row = self.geo[self.geo["city"] == city].iloc[0]
            geo = {"city": geo_row["city"], "postcode": geo_row["postcode"], "country": geo_row["country"]}
            ltype, guest = "pro", False
        else:
            geo = self._sample_geo(channel, salon_city)
            ltype = ["fidele", "regulier", "unique"][int(rng.choice(3, p=LOYALTY[channel]))]
            guest = rng.random() < (0.20 if channel == "salon" else 0.38)
        wc_id = 0
        if not guest:
            self._wc_customer_id += int(rng.integers(1, 3))
            wc_id = self._wc_customer_id
        optin = channel == "newsletter" or rng.random() < (0.55 if channel == "salon" else 0.30)
        c = {
            "key": len(self.customers) + 1, "wc_customer_id": wc_id,
            "email_hash": self._new_email(), "acq_date": d, "channel": channel,
            "type": ltype, "is_pro": is_pro, "newsletter": optin,
            "company": f"Boutique partenaire fictive {len([x for x in self.customers if x['is_pro']]) + 1:02d}" if is_pro else "",
            **geo,
        }
        self.customers.append(c)
        return c

    # ------------------------------------------------------------------ commandes
    def _attribution(self, d: date, channel: str, is_pro: bool) -> dict:
        rng = self.rng
        keys = ["source_type", "utm_source", "utm_medium", "utm_campaign", "referrer",
                "device_type", "session_pages"]
        if d < ATTRIBUTION_START:
            return {k: "" for k in keys}
        mobile_p = {"instagram_ref": .85, "instagram_utm": .9, "pinterest": .75,
                    "organic": .55, "typein": .5, "newsletter": .62, "referral_blog": .6}.get(channel, .5)
        dev = "Mobile" if rng.random() < mobile_p else ("Tablet" if rng.random() < .08 else "Desktop")
        pages = int(rng.poisson(6) + 1)
        a = dict.fromkeys(keys, "")
        a.update(device_type=dev, session_pages=pages)
        if channel == "salon" or (is_pro and rng.random() < 0.4):
            return {k: ("admin" if k == "source_type" else "") for k in keys}
        if channel in ("typein", "pro"):
            a.update(source_type="typein", utm_source="(direct)", utm_medium="typein")
        elif channel == "organic":
            a.update(source_type="organic", utm_source="google", utm_medium="organic",
                     referrer="https://www.google.com/")
        elif channel == "instagram_ref":
            a.update(source_type="referral", utm_source="l.instagram.com", utm_medium="referral",
                     referrer="https://l.instagram.com/")
        elif channel == "pinterest":
            a.update(source_type="referral", utm_source="pinterest.com", utm_medium="referral",
                     referrer="https://www.pinterest.com/")
        elif channel == "referral_blog":
            src = rng.choice(["blog-mode-exemple.fr", "magazine-deco-exemple.fr", "guide-cadeaux-exemple.fr"])
            a.update(source_type="referral", utm_source=src, utm_medium="referral", referrer=f"https://{src}/")
        elif channel == "instagram_utm":
            camp = INSTA_CAMPAIGNS.get((d.year, d.month), "stories_shop")
            a.update(source_type="utm", utm_source="instagram", utm_medium="social", utm_campaign=camp)
        elif channel == "newsletter":
            a.update(source_type="utm", utm_source="newsletter", utm_medium="email",
                     utm_campaign=f"nl_{d.year}_{d.month:02d}")
        return a

    def _coupon(self, c: dict, d: datetime, channel: str, is_first: bool):
        rng = self.rng
        if c["is_pro"]:
            return "PRO40", 0.40
        if channel == "salon":
            return "", 0.0
        if is_first and c["newsletter"] and (channel == "newsletter" or rng.random() < 0.45):
            return "BIENVENUE10", 0.10
        if d.month == 12 and d.day <= 20 and rng.random() < 0.30:
            return "NOEL15", 0.15
        if (d.month == 1 and d.day >= 8) or d.month == 7:
            if rng.random() < 0.28:
                return "SOLDES20", 0.20
        return "", 0.0

    def _make_order(self, c: dict, d: date, channel: str, is_first: bool):
        rng = self.rng
        dt = self._sample_time(d)
        aff_channel = "pro" if c["is_pro"] else (c["channel"] if is_first else channel)
        w = self._product_weights(d, aff_channel)
        p = self.products

        if c["is_pro"]:
            n_lines = int(rng.integers(2, 6))
            qty = rng.integers(2, 6, size=n_lines)
        else:
            probs = [0.68, 0.24, 0.06, 0.02] if channel == "instagram_utm" else [0.58, 0.29, 0.09, 0.04]
            n_lines = int(rng.choice([1, 2, 3, 4], p=probs))
            qty = np.where(rng.random(n_lines) < 0.07, 2, 1)
        n_lines = min(n_lines, int((w > 0).sum()))
        idx = list(rng.choice(len(p), size=n_lines, replace=False, p=w))
        qty = list(qty[:n_lines])
        subtotal = float(sum(p.iloc[i]["price"] * q for i, q in zip(idx, qty)))

        # Effet du seuil de livraison offerte : une partie des clients complète
        # leur panier pour dépasser 200 euros.
        if (not c["is_pro"] and channel != "salon" and c["country"] in ("FR", "MC")
                and 140 <= subtotal < FREE_SHIPPING_THRESHOLD and rng.random() < 0.38):
            gap = FREE_SHIPPING_THRESHOLD - subtotal
            avail = (p["launch"] <= d) & (~p.index.isin(idx))
            cand = p[avail & (p["price"] >= gap) & (p["price"] <= gap + 40)]
            if len(cand):
                j = int(rng.choice(cand.index))
                idx.append(j)
                qty.append(1)
                subtotal += float(p.loc[j, "price"])

        code, rate = self._coupon(c, dt, channel, is_first)
        discount = round(subtotal * rate, 2)
        net = subtotal - discount
        country = c["country"]
        if channel == "salon" or c["is_pro"] and net >= 500:
            shipping = 0.0
        elif country in ("FR", "MC") and net >= FREE_SHIPPING_THRESHOLD:
            shipping = 0.0
        else:
            shipping = SHIPPING[country]
        total = round(net + shipping, 2)
        tax = round(total - total / 1.2, 2) if country in EU else 0.0

        r = rng.random()
        if (END - d).days < 6:
            status = "processing"
        elif r < 0.035:
            status = "refunded"
        elif r < 0.065:
            status = "cancelled"
        elif r < 0.075:
            status = "failed"
        else:
            status = "completed"

        if channel == "salon":
            pay = "pos_terminal"
        elif c["is_pro"]:
            pay = "bacs"
        else:
            pay = "stripe" if rng.random() < 0.74 else "ppcp-gateway"

        self._order_id += int(rng.integers(1, 4))
        oid = self._order_id
        att = self._attribution(d, channel if not c["is_pro"] else "pro", c["is_pro"])
        self.orders.append({
            "order_id": oid, "order_number": oid,
            "order_date": dt.strftime("%Y-%m-%d %H:%M:%S"), "status": status,
            "customer_id": c["wc_customer_id"], "billing_email_hash": c["email_hash"],
            "billing_company": c["company"], "billing_postcode": c["postcode"],
            "billing_city": c["city"], "billing_country": country, "shipping_country": country,
            "payment_method": pay, "coupon_code": code,
            "order_subtotal": round(subtotal, 2), "cart_discount": discount,
            "order_shipping": shipping, "order_tax": tax, "order_total": total,
            "order_currency": "EUR", "customer_note": "",
            **{f"_wc_order_attribution_{k}": v for k, v in att.items()},
        })
        for i, q in zip(idx, qty):
            pr = p.loc[i]
            sub = round(pr["price"] * q, 2)
            self.items.append({
                "order_id": oid, "line_item_id": self._line_id, "product_id": int(pr["id"]),
                "sku": pr["sku"], "item_name": pr["name"], "quantity": int(q),
                "item_subtotal": sub, "item_total": round(sub * (1 - rate), 2),
            })
            self._line_id += 1

    def _customer_orders(self, c: dict):
        rng = self.rng
        self._make_order(c, c["acq_date"], c["channel"], True)
        gaps = {"fidele": (115, 14), "regulier": (210, 3), "unique": (320, 1), "pro": (120, 30)}
        mean_gap, max_extra = gaps[c["type"]]
        if c["type"] == "unique" and rng.random() > 0.10:
            return
        d, n = c["acq_date"], 0
        while n < max_extra:
            d = d + timedelta(days=int(rng.exponential(mean_gap)) + 7)
            if d > END:
                break
            # Achats cadeaux : une partie des rachats d'automne glisse vers décembre,
            # et l'été est plus calme.
            if not c["is_pro"] and d.month in (9, 10) and rng.random() < 0.35:
                d = date(d.year, 12, int(rng.integers(1, 21)))
            elif not c["is_pro"] and d.month == 8 and rng.random() < 0.4:
                d = date(d.year, 9, int(rng.integers(1, 29)))
            if d > END:
                break
            ch = "pro" if c["is_pro"] else self._pick(REPEAT_CHANNEL_MIX)
            if ch == "salon" and (d.year, d.month) not in SALONS:
                ch = "typein"
            if ch == "newsletter" and not c["newsletter"]:
                ch = "typein"
            self._make_order(c, d, ch, False)
            n += 1

    # ------------------------------------------------------------------ run
    def run(self):
        rng = self.rng
        months = pd.period_range(START, END, freq="M")
        n_months = len(months)
        for t, per in enumerate(months):
            y, m = per.year, per.month
            base = 32 + 38 * t / (n_months - 1)  # croissance progressive
            n_new = int(rng.poisson(base * NEW_CUSTOMER_SEASON[m]))
            mix = dict(NEW_CHANNEL_MIX)
            mix["newsletter"] *= 1 + t / n_months  # la base d'abonnés grossit
            for _ in range(n_new):
                ch = self._pick(mix)
                if ch == "salon" and (y, m) not in SALONS:
                    ch = "typein"
                self._new_customer(self._sample_day(y, m), ch)
            if (y, m) in INSTA_CAMPAIGNS:
                for _ in range(int(rng.poisson(28))):
                    self._new_customer(self._sample_day(y, m), "instagram_utm")
            if (y, m) in SALONS:
                for _ in range(int(rng.poisson(24))):
                    self._new_customer(self._sample_day(y, m), "salon", salon_city=SALONS[(y, m)])
            if rng.random() < 0.30 or t == 0:  # nouveaux revendeurs
                self._new_customer(self._sample_day(y, m), "typein", is_pro=True)

        for c in self.customers:
            self._customer_orders(c)

        orders = pd.DataFrame(self.orders).sort_values("order_date").reset_index(drop=True)
        items = pd.DataFrame(self.items)
        orders = self._add_quality_issues(orders)
        return orders, items, self._products_export(), self._newsletter()

    def _add_quality_issues(self, orders: pd.DataFrame) -> pd.DataFrame:
        """Petites imperfections réalistes, à traiter dans la couche staging."""
        rng = self.rng
        o = orders.copy()
        # Codes postaux dont le zéro initial a sauté (passage par Excel)
        mask = o["billing_postcode"].str.startswith("0") & (rng.random(len(o)) < 0.15)
        o.loc[mask, "billing_postcode"] = o.loc[mask, "billing_postcode"].str.lstrip("0")
        # Casse incohérente des villes
        r = rng.random(len(o))
        o.loc[r < 0.08, "billing_city"] = o.loc[r < 0.08, "billing_city"].str.upper()
        o.loc[(r >= 0.08) & (r < 0.12), "billing_city"] = o.loc[(r >= 0.08) & (r < 0.12), "billing_city"].str.lower()
        # Commandes de test
        tests = []
        for k, d in enumerate(["2023-01-04 10:12:00", "2024-02-02 15:40:00", "2025-09-15 09:05:00"]):
            self._order_id += 1
            row = o.iloc[0].to_dict()
            row.update(order_id=self._order_id, order_number=self._order_id, order_date=d,
                       status="cancelled", customer_id=1, billing_email_hash=h("test@maison-lumen.example"),
                       billing_company="", billing_postcode="75003", billing_city="Paris",
                       billing_country="FR", shipping_country="FR", payment_method="stripe",
                       coupon_code="", order_subtotal=1.0, cart_discount=0.0, order_shipping=0.0,
                       order_tax=0.17, order_total=1.0, customer_note="commande test, ne pas expédier")
            tests.append(row)
        o = pd.concat([o, pd.DataFrame(tests)]).sort_values("order_date").reset_index(drop=True)
        return o

    def _products_export(self) -> pd.DataFrame:
        p = self.products
        return pd.DataFrame({
            "ID": p["id"], "Type": "simple", "SKU": p["sku"], "Name": p["name"], "Published": 1,
            "Regular price": p["price"], "Categories": p["parent"] + " > " + p["child"],
            "Tags": p["collection"], "Stock": p["stock"],
            "Attribute 1 name": "Collection", "Attribute 1 value(s)": p["collection"],
            "Date created": p["launch"].astype(str),
        })

    def _newsletter(self) -> pd.DataFrame:
        """Abonnés newsletter : clients abonnés + prospects qui n'ont jamais acheté."""
        rng = self.rng
        rows = []
        for c in self.customers:
            if not c["newsletter"]:
                continue
            if c["channel"] == "newsletter":
                sub = c["acq_date"] - timedelta(days=int(rng.integers(5, 240)))
            else:
                sub = c["acq_date"] + timedelta(days=int(rng.integers(-3, 60)))
            form = "salon" if c["channel"] == "salon" else rng.choice(["popup_bienvenue", "footer"], p=[.6, .4])
            rows.append((c["email_hash"], max(sub, START - timedelta(days=200)), form))
        total_days = (END - (START - timedelta(days=200))).days
        n_prospects = 4200
        for _ in range(n_prospects):
            # inscriptions plus nombreuses dans le temps et autour des salons
            u = rng.random() ** 0.8
            sub = START - timedelta(days=200) + timedelta(days=int(u * total_days))
            form = rng.choice(["popup_bienvenue", "footer", "salon", "jeu_concours_instagram"],
                              p=[.48, .27, .13, .12])
            rows.append((self._new_email(), sub, form))
        nl = pd.DataFrame(rows, columns=["email_hash", "subscribed_at", "signup_form"])
        nl["subscribed_at"] = pd.to_datetime(nl["subscribed_at"]).dt.strftime("%Y-%m-%d")
        nl["status"] = np.where(rng.random(len(nl)) < 0.12, "unsubscribed", "subscribed")
        age = (pd.Timestamp(END) - pd.to_datetime(nl["subscribed_at"])).dt.days
        base_open = np.where(nl["signup_form"].eq("jeu_concours_instagram"), 0.8, 2.6)
        nl["opens_last_90d"] = rng.poisson(base_open * np.exp(-age / 900))
        nl.loc[nl["status"].eq("unsubscribed"), "opens_last_90d"] = 0
        return nl.sample(frac=1, random_state=1).reset_index(drop=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="data/raw")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    orders, items, products, newsletter = Generator(args.seed).run()
    orders.to_csv(out / "wc_orders.csv", index=False)
    items.to_csv(out / "wc_order_items.csv", index=False)
    products.to_csv(out / "wc_products.csv", index=False)
    newsletter.to_csv(out / "newsletter_subscribers.csv", index=False)
    print(f"Commandes : {len(orders):,} | Lignes : {len(items):,} | "
          f"Produits : {len(products)} | Abonnés : {len(newsletter):,}")


if __name__ == "__main__":
    main()
