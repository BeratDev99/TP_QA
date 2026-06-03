from shopping_cart import PanierVerrouilleError


class LigneHistorique:
    """Une ligne d'historique (REGLE 8) : nom, condition, effet, resultat."""

    def __init__(self, nom, condition, effet, resultat):
        self.nom = nom
        self.condition = condition
        self.effet = effet
        self.resultat = resultat


# =====================================================================
# Petites fonctions de calcul (une idee = une fonction).
# C'est le SEUL changement par rapport a la version green : on a coupe
# la grosse fonction en morceaux faciles a lire et a nommer.
# Le comportement, lui, est exactement le meme (memes tests).
# =====================================================================

def calculer_remise_quantite(articles):
    """REGLE 4 : plus de 3 articles identiques -> un offert.

    Renvoie 3 valeurs :
    - montant_offert        : total offert (en euros)
    - offert_hors_clearance : la part offerte qui n'est pas du CLEARANCE
    - un_offert             : True si au moins un article a ete offert
    """
    # on compte les articles identiques (memes id/label/prix/type)
    compteur = {}
    for a in articles:
        cle = (a.id, a.label, a.prix, a.type)
        compteur[cle] = compteur.get(cle, 0) + 1

    montant_offert = 0
    offert_hors_clearance = 0
    un_offert = False
    for cle, nombre in compteur.items():
        if nombre > 3:
            prix = cle[2]
            type_article = cle[3]
            montant_offert = montant_offert + prix
            un_offert = True
            if type_article != "CLEARANCE":
                offert_hors_clearance = offert_hors_clearance + prix
    return round(montant_offert, 2), round(offert_hors_clearance, 2), un_offert


def calculer_base_pourcentage(articles, offert_hors_clearance):
    """Somme des prix hors CLEARANCE (regle 5) et hors articles offerts (regle 4)."""
    total = 0
    for a in articles:
        if a.type != "CLEARANCE":
            total = total + a.prix
    return round(total - offert_hors_clearance, 2)


def pourcentage_de_base(brut):
    """REGLE 2 : on garde uniquement le seuil le plus eleve."""
    if brut > 500:
        return 10
    if brut > 300:
        return 8
    if brut > 100:
        return 5
    return 0


def bonus_special(articles, brut):
    """REGLE 3 : +8% si SPECIAL et brut > 500, sinon +3% si SPECIAL, sinon 0."""
    y_a_special = any(a.type == "SPECIAL" for a in articles)
    if y_a_special and brut > 500:
        return 8
    if y_a_special:
        return 3
    return 0


def contient_clearance(articles):
    """REGLE 5 : y a-t-il au moins un article CLEARANCE ?"""
    return any(a.type == "CLEARANCE" for a in articles)


class DiscountEngine:
    """Calcule la remise d'un panier (regles 1 a 8).

    VERSION 2 (branche refactor) : appliquer() ne fait plus qu'appeler les
    petites fonctions ci-dessus et enregistrer l'historique. Plus lisible.
    """

    def appliquer(self, panier):
        # REGLE 1 : statut du panier
        if panier.statut == "LOCKED":
            raise PanierVerrouilleError("Panier LOCKED : calcul refuse")
        if panier.statut == "VALIDATED":
            return

        articles = panier.articles
        brut = panier.total_brut

        # REGLE 4 : quantite (avant les pourcentages)
        remise_fixe, offert_hors_clearance, un_offert = calculer_remise_quantite(articles)
        panier.historique.append(LigneHistorique(
            "Regle 4 - Quantite identique",
            "plus de 3 articles strictement identiques",
            f"-{remise_fixe} EUR" if un_offert else "0 EUR",
            "APPLIED" if un_offert else "REFUSED",
        ))

        base = calculer_base_pourcentage(articles, offert_hors_clearance)

        # REGLE 2 : remise de base
        pct_base = pourcentage_de_base(brut)
        panier.historique.append(LigneHistorique(
            "Regle 2 - Remise de base",
            f"total brut = {brut} EUR",
            f"{pct_base}%",
            "APPLIED" if pct_base > 0 else "REFUSED",
        ))

        # REGLE 3 : bonus SPECIAL
        pct_special = bonus_special(articles, brut)
        panier.historique.append(LigneHistorique(
            "Regle 3 - Bonus SPECIAL",
            f"article SPECIAL present = {pct_special > 0}",
            f"+{pct_special}%",
            "APPLIED" if pct_special > 0 else "REFUSED",
        ))

        # REGLE 5 : CLEARANCE
        if contient_clearance(articles):
            panier.historique.append(LigneHistorique(
                "Regle 5 - Articles CLEARANCE",
                "remise directe sur un article CLEARANCE",
                "ignoree (exclus des pourcentages)",
                "REFUSED",
            ))

        # remise en pourcentage
        pct_total = pct_base + pct_special
        remise_pourcentage = round(base * pct_total / 100, 2)
        remise_totale = round(remise_fixe + remise_pourcentage, 2)

        # REGLE 6 : plafond 30%
        plafond = round(brut * 30 / 100, 2)
        if remise_totale > plafond:
            remise_totale = plafond
            panier.historique.append(LigneHistorique(
                "Regle 6 - Plafond global",
                "remise superieure a 30% du brut",
                f"ecretee a {plafond} EUR",
                "PARTIALLY_APPLIED",
            ))
        else:
            panier.historique.append(LigneHistorique(
                "Regle 6 - Plafond global",
                "remise inferieure ou egale a 30% du brut",
                "aucun ecretage",
                "REFUSED",
            ))

        panier.remise_cumulee = remise_totale

        # REGLE 7 : gel automatique > 25%
        pct_remise = (remise_totale / brut * 100) if brut > 0 else 0
        if pct_remise > 25:
            panier.statut = "VALIDATED"
            panier.historique.append(LigneHistorique(
                "Regle 7 - Gel automatique",
                f"remise = {round(pct_remise, 2)}% (superieure a 25%)",
                "le panier passe en VALIDATED",
                "APPLIED",
            ))
        else:
            panier.historique.append(LigneHistorique(
                "Regle 7 - Gel automatique",
                f"remise = {round(pct_remise, 2)}% (25% ou moins)",
                "pas de gel",
                "REFUSED",
            ))
