class PanierVerrouilleError(Exception):
    """Erreur levee quand on essaie de modifier un panier LOCKED."""
    pass


class ShoppingCart:
    """Le panier d'achat."""

    def __init__(self):
        self.articles = []          # la liste des articles
        self.statut = "OPEN"        # "OPEN", "VALIDATED" ou "LOCKED"
        self.remise_cumulee = 0     # la remise totale (calculee par le moteur)
        self.historique = []        # la liste des lignes d'historique

    def ajouter(self, article):
        # REGLE 1 : si le panier est LOCKED, on refuse toute modification
        if self.statut == "LOCKED":
            raise PanierVerrouilleError("Panier LOCKED : modification refusee")
        self.articles.append(article)

    @property
    def total_brut(self):
        # le total brut = la somme des prix de tous les articles
        somme = 0
        for a in self.articles:
            somme = somme + a.prix
        return round(somme, 2)

    @property
    def total_net(self):
        # le total net = le total brut moins la remise
        return round(self.total_brut - self.remise_cumulee, 2)
