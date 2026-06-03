class Article:
    """Un article du panier.

    - id    : identifiant (ex: "A1")
    - label : nom affiche (ex: "Clavier")
    - prix  : prix en euros (ex: 49.9)
    - type  : "STANDARD", "SPECIAL" ou "CLEARANCE"
    """

    def __init__(self, id, label, prix, type):
        self.id = id
        self.label = label
        self.prix = prix
        self.type = type
