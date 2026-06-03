from shopping_cart import PanierVerrouilleError


class LigneHistorique:
    """Une ligne d'historique (REGLE 8).

    On enregistre, pour chaque regle evaluee :
    - nom       : le nom de la regle
    - condition : ce qui a ete teste
    - effet     : le montant ou le pourcentage
    - resultat  : "APPLIED", "REFUSED" ou "PARTIALLY_APPLIED"
    """

    def __init__(self, nom, condition, effet, resultat):
        self.nom = nom
        self.condition = condition
        self.effet = effet
        self.resultat = resultat


class DiscountEngine:
    """Calcule la remise d'un panier en appliquant les regles 1 a 8.

    VERSION 1 (branche green) : tout est dans une seule fonction, lue de
    haut en bas. C'est volontairement simple et lineaire.
    """

    def appliquer(self, panier):
        # ============================================================
        # REGLE 1 : statut du panier
        # ============================================================
        # LOCKED -> on refuse meme de calculer
        if panier.statut == "LOCKED":
            raise PanierVerrouilleError("Panier LOCKED : calcul refuse")
        # VALIDATED -> le calcul est fige, on ne fait plus rien
        if panier.statut == "VALIDATED":
            return

        articles = panier.articles
        brut = panier.total_brut

        # ============================================================
        # REGLE 4 : plus de 3 articles identiques -> 1 article gratuit
        # (cette remise est en EUROS et s'applique AVANT les pourcentages)
        # ============================================================
        # 1) on compte combien de fois chaque article identique apparait.
        #    deux articles sont identiques s'ils ont les memes id/label/prix/type.
        compteur = {}
        for a in articles:
            cle = (a.id, a.label, a.prix, a.type)
            compteur[cle] = compteur.get(cle, 0) + 1

        remise_fixe = 0            # total des articles offerts (en euros)
        offert_hors_clearance = 0  # part offerte qui n'est PAS du CLEARANCE
        un_article_offert = False
        for cle, nombre in compteur.items():
            if nombre > 3:                       # "plus de 3" = strictement > 3
                prix = cle[2]
                type_article = cle[3]
                remise_fixe = remise_fixe + prix  # le moins cher (=ce prix) devient gratuit
                un_article_offert = True
                if type_article != "CLEARANCE":
                    offert_hors_clearance = offert_hors_clearance + prix
        remise_fixe = round(remise_fixe, 2)

        panier.historique.append(LigneHistorique(
            "Regle 4 - Quantite identique",
            "plus de 3 articles strictement identiques",
            f"-{remise_fixe} EUR" if un_article_offert else "0 EUR",
            "APPLIED" if un_article_offert else "REFUSED",
        ))

        # base sur laquelle on applique les pourcentages.
        # on enleve : les CLEARANCE (regle 5) ET les articles offerts (regle 4).
        base_pourcentage = 0
        for a in articles:
            if a.type != "CLEARANCE":
                base_pourcentage = base_pourcentage + a.prix
        base_pourcentage = round(base_pourcentage - offert_hors_clearance, 2)

        # ============================================================
        # REGLE 2 : remise de base selon le total BRUT (la plus haute gagne)
        # ============================================================
        if brut > 500:
            pourcentage_base = 10
        elif brut > 300:
            pourcentage_base = 8
        elif brut > 100:
            pourcentage_base = 5
        else:
            pourcentage_base = 0
        panier.historique.append(LigneHistorique(
            "Regle 2 - Remise de base",
            f"total brut = {brut} EUR",
            f"{pourcentage_base}%",
            "APPLIED" if pourcentage_base > 0 else "REFUSED",
        ))

        # ============================================================
        # REGLE 3 : bonus si au moins un article SPECIAL (cumulatif)
        # ============================================================
        y_a_special = False
        for a in articles:
            if a.type == "SPECIAL":
                y_a_special = True
        if y_a_special and brut > 500:
            pourcentage_special = 8
        elif y_a_special:
            pourcentage_special = 3
        else:
            pourcentage_special = 0
        panier.historique.append(LigneHistorique(
            "Regle 3 - Bonus SPECIAL",
            f"article SPECIAL present = {y_a_special}",
            f"+{pourcentage_special}%",
            "APPLIED" if pourcentage_special > 0 else "REFUSED",
        ))

        # ============================================================
        # REGLE 5 : pas de remise directe sur un CLEARANCE
        # (deja exclu de base_pourcentage ci-dessus ; ici on trace l'info)
        # ============================================================
        y_a_clearance = False
        for a in articles:
            if a.type == "CLEARANCE":
                y_a_clearance = True
        if y_a_clearance:
            panier.historique.append(LigneHistorique(
                "Regle 5 - Articles CLEARANCE",
                "remise directe sur un article CLEARANCE",
                "ignoree (exclus des pourcentages)",
                "REFUSED",
            ))

        # ----- on calcule la remise en pourcentage -----
        pourcentage_total = pourcentage_base + pourcentage_special
        remise_pourcentage = round(base_pourcentage * pourcentage_total / 100, 2)
        remise_totale = round(remise_fixe + remise_pourcentage, 2)

        # ============================================================
        # REGLE 6 : la remise totale ne depasse pas 30% du brut
        # ============================================================
        plafond = round(brut * 30 / 100, 2)
        if remise_totale > plafond:
            remise_totale = plafond  # on "ecrete" a 30%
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

        # ============================================================
        # REGLE 7 : si la remise depasse 25% -> le panier passe en VALIDATED
        # ============================================================
        if brut > 0:
            pourcentage_remise = remise_totale / brut * 100
        else:
            pourcentage_remise = 0
        if pourcentage_remise > 25:
            panier.statut = "VALIDATED"
            panier.historique.append(LigneHistorique(
                "Regle 7 - Gel automatique",
                f"remise = {round(pourcentage_remise, 2)}% (superieure a 25%)",
                "le panier passe en VALIDATED",
                "APPLIED",
            ))
        else:
            panier.historique.append(LigneHistorique(
                "Regle 7 - Gel automatique",
                f"remise = {round(pourcentage_remise, 2)}% (25% ou moins)",
                "pas de gel",
                "REFUSED",
            ))
