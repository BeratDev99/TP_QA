import pytest

from article import Article
from shopping_cart import ShoppingCart, PanierVerrouilleError
from discount_engine import DiscountEngine


# =====================================================================
# REGLE 2 : remise de base selon le total brut (seuils progressifs)
# =====================================================================

def test_aucune_remise_en_dessous_de_100():
    # REGLE 2 : il faut un total STRICTEMENT superieur a 100 pour avoir 5%.
    panier = ShoppingCart()
    moteur = DiscountEngine()
    # un seul article a 100 : on est a 100 pile, donc PAS de remise
    panier.ajouter(Article("1", "Article", 100, "STANDARD"))
    moteur.appliquer(panier)
    # aucune remise -> total net = total brut
    assert panier.remise_cumulee == 0
    assert panier.total_net == 100


def test_remise_de_base_5_pourcent():
    # REGLE 2 : total > 100 -> 5%
    panier = ShoppingCart()
    moteur = DiscountEngine()
    panier.ajouter(Article("1", "Article", 150, "STANDARD"))
    moteur.appliquer(panier)
    # 5% de 150 = 7.5
    assert panier.remise_cumulee == 7.5
    assert panier.total_net == 142.5


def test_remise_de_base_8_pourcent():
    # REGLE 2 : total > 300 -> 8%
    panier = ShoppingCart()
    moteur = DiscountEngine()
    panier.ajouter(Article("1", "Article", 350, "STANDARD"))
    moteur.appliquer(panier)
    # 8% de 350 = 28
    assert panier.remise_cumulee == 28


def test_remise_de_base_10_pourcent():
    # REGLE 2 : total > 500 -> 10%
    panier = ShoppingCart()
    moteur = DiscountEngine()
    panier.ajouter(Article("1", "Article", 600, "STANDARD"))
    moteur.appliquer(panier)
    # 10% de 600 = 60
    assert panier.remise_cumulee == 60


def test_un_seul_seuil_le_plus_haut():
    # REGLE 2 : a 600, on prend SEULEMENT le 10% (pas 5 + 8 + 10)
    panier = ShoppingCart()
    moteur = DiscountEngine()
    panier.ajouter(Article("1", "Article", 600, "STANDARD"))
    moteur.appliquer(panier)
    # si on cumulait les seuils, on aurait 23% = 138. Ici on veut 60.
    assert panier.remise_cumulee == 60


# =====================================================================
# REGLE 3 : bonus si un article SPECIAL est present (cumulatif)
# =====================================================================

def test_bonus_special_ajoute_3_pourcent():
    # REGLE 3 : un article SPECIAL ajoute +3%, en plus de la remise de base
    panier = ShoppingCart()
    moteur = DiscountEngine()
    # total = 200 -> base 5% ; presence d'un SPECIAL -> +3% ; donc 8%
    panier.ajouter(Article("1", "Standard", 100, "STANDARD"))
    panier.ajouter(Article("2", "Special", 100, "SPECIAL"))
    moteur.appliquer(panier)
    # 8% de 200 = 16
    assert panier.remise_cumulee == 16


def test_bonus_special_passe_a_8_au_dessus_de_500():
    # REGLE 3 : si total > 500 ET article SPECIAL -> le bonus passe a +8%
    panier = ShoppingCart()
    moteur = DiscountEngine()
    # total = 600 -> base 10% ; SPECIAL + >500 -> +8% ; donc 18%
    panier.ajouter(Article("1", "Standard", 400, "STANDARD"))
    panier.ajouter(Article("2", "Special", 200, "SPECIAL"))
    moteur.appliquer(panier)
    # 18% de 600 = 108
    assert panier.remise_cumulee == 108


# =====================================================================
# REGLE 4 : plus de 3 articles identiques -> le moins cher est gratuit
# =====================================================================

def test_quatre_articles_identiques_un_gratuit():
    # REGLE 4 : 4 articles identiques -> 1 devient gratuit (montant en euros)
    panier = ShoppingCart()
    moteur = DiscountEngine()
    # 4 fois le meme article a 20 (total 80, donc PAS de pourcentage)
    panier.ajouter(Article("X", "Stylo", 20, "STANDARD"))
    panier.ajouter(Article("X", "Stylo", 20, "STANDARD"))
    panier.ajouter(Article("X", "Stylo", 20, "STANDARD"))
    panier.ajouter(Article("X", "Stylo", 20, "STANDARD"))
    moteur.appliquer(panier)
    # un article a 20 est offert
    assert panier.remise_cumulee == 20
    assert panier.total_net == 60


def test_exactement_3_identiques_ne_declenche_rien():
    # REGLE 4 : "plus de 3" = strictement plus de 3. Donc 3 ne suffit pas.
    panier = ShoppingCart()
    moteur = DiscountEngine()
    panier.ajouter(Article("X", "Stylo", 20, "STANDARD"))
    panier.ajouter(Article("X", "Stylo", 20, "STANDARD"))
    panier.ajouter(Article("X", "Stylo", 20, "STANDARD"))
    moteur.appliquer(panier)
    # rien d'offert, et total 60 < 100 donc aucune remise
    assert panier.remise_cumulee == 0


def test_article_gratuit_compte_avant_les_pourcentages():
    # REGLE 4 : l'article offert est retire AVANT d'appliquer les pourcentages
    panier = ShoppingCart()
    moteur = DiscountEngine()
    # 4 articles a 100 (un offert = 100) + 1 article a 200 -> total brut 600
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("Y", "Ecran", 200, "STANDARD"))
    moteur.appliquer(panier)
    # offert 100 ; base des pourcentages = 600 - 100 = 500 ; 10% de 500 = 50
    # remise totale = 100 + 50 = 150
    assert panier.remise_cumulee == 150


# =====================================================================
# REGLE 5 : articles CLEARANCE (destockage)
# =====================================================================

def test_clearance_exclu_des_pourcentages():
    # REGLE 5 : un CLEARANCE ne profite pas des remises en pourcentage
    panier = ShoppingCart()
    moteur = DiscountEngine()
    # total brut 400 -> 8% ; mais SEUL le STANDARD (200) est concerne
    panier.ajouter(Article("1", "Standard", 200, "STANDARD"))
    panier.ajouter(Article("2", "Destockage", 200, "CLEARANCE"))
    moteur.appliquer(panier)
    # 8% de 200 = 16 (et NON 8% de 400 = 32)
    assert panier.remise_cumulee == 16


def test_clearance_peut_devenir_gratuit_par_quantite():
    # REGLE 5 : un CLEARANCE peut quand meme devenir gratuit via la regle 4
    panier = ShoppingCart()
    moteur = DiscountEngine()
    # 4 CLEARANCE identiques a 30 -> un offert = 30
    panier.ajouter(Article("Z", "Soldes", 30, "CLEARANCE"))
    panier.ajouter(Article("Z", "Soldes", 30, "CLEARANCE"))
    panier.ajouter(Article("Z", "Soldes", 30, "CLEARANCE"))
    panier.ajouter(Article("Z", "Soldes", 30, "CLEARANCE"))
    moteur.appliquer(panier)
    # un article a 30 offert (les pourcentages eux ne touchent pas les CLEARANCE)
    assert panier.remise_cumulee == 30


def test_remise_directe_sur_clearance_est_refusee():
    # REGLE 5 : on verifie dans l'historique que la remise directe est REFUSEE
    panier = ShoppingCart()
    moteur = DiscountEngine()
    panier.ajouter(Article("1", "Standard", 200, "STANDARD"))
    panier.ajouter(Article("2", "Destockage", 200, "CLEARANCE"))
    moteur.appliquer(panier)
    # on cherche la ligne de la regle 5 dans l'historique
    ligne_clearance = None
    for ligne in panier.historique:
        if "CLEARANCE" in ligne.nom:
            ligne_clearance = ligne
    # elle existe et son resultat est REFUSED
    assert ligne_clearance is not None
    assert ligne_clearance.resultat == "REFUSED"


# =====================================================================
# REGLE 6 : la remise ne depasse jamais 30% du total brut
# =====================================================================

def test_plafond_ecrete_a_30_pourcent():
    # REGLE 6 : si la remise calculee depasse 30%, on la ramene a 30%
    panier = ShoppingCart()
    moteur = DiscountEngine()
    # 4 articles a 100 (un offert = 100) + 1 SPECIAL a 200 -> brut 600
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("Y", "Special", 200, "SPECIAL"))
    moteur.appliquer(panier)
    # remise "naturelle" = 100 (offert) + 18% de 500 = 100 + 90 = 190
    # mais le plafond est 30% de 600 = 180 -> on ecrete a 180
    assert panier.remise_cumulee == 180


def test_le_plafond_est_marque_partially_applied():
    # REGLE 6 : quand on ecrete, l'historique doit dire PARTIALLY_APPLIED
    panier = ShoppingCart()
    moteur = DiscountEngine()
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("Y", "Special", 200, "SPECIAL"))
    moteur.appliquer(panier)
    ligne_plafond = None
    for ligne in panier.historique:
        if "Plafond" in ligne.nom:
            ligne_plafond = ligne
    assert ligne_plafond.resultat == "PARTIALLY_APPLIED"


# =====================================================================
# REGLE 7 : gel automatique du panier si la remise depasse 25%
# =====================================================================

def test_gel_automatique_au_dessus_de_25_pourcent():
    # REGLE 7 : si la remise depasse 25%, le panier passe en VALIDATED
    panier = ShoppingCart()
    moteur = DiscountEngine()
    # 4 articles a 200 (un offert = 200) + 1 CLEARANCE a 100 -> brut 900
    panier.ajouter(Article("X", "Casque", 200, "STANDARD"))
    panier.ajouter(Article("X", "Casque", 200, "STANDARD"))
    panier.ajouter(Article("X", "Casque", 200, "STANDARD"))
    panier.ajouter(Article("X", "Casque", 200, "STANDARD"))
    panier.ajouter(Article("Y", "Soldes", 100, "CLEARANCE"))
    moteur.appliquer(panier)
    # offert 200 + 10% de (800-200)=60 -> 260. 260/900 = 28.9% > 25%
    assert panier.remise_cumulee == 260
    assert panier.statut == "VALIDATED"


def test_pas_de_gel_a_25_pourcent_ou_moins():
    # REGLE 7 : une remise de 10% ne gele pas le panier
    panier = ShoppingCart()
    moteur = DiscountEngine()
    panier.ajouter(Article("1", "Article", 600, "STANDARD"))
    moteur.appliquer(panier)
    # 10% < 25% -> le panier reste OPEN
    assert panier.statut == "OPEN"


# =====================================================================
# REGLE 1 : statut du panier (OPEN / VALIDATED / LOCKED)
# =====================================================================

def test_panier_valide_est_fige():
    # REGLE 1 : un panier VALIDATED ne se recalcule plus
    panier = ShoppingCart()
    moteur = DiscountEngine()
    panier.ajouter(Article("1", "Article", 600, "STANDARD"))
    panier.statut = "VALIDATED"   # on le fige manuellement
    moteur.appliquer(panier)
    # aucun calcul : remise reste a 0 et l'historique reste vide
    assert panier.remise_cumulee == 0
    assert panier.historique == []


def test_panier_locked_refuse_l_ajout():
    # REGLE 1 : on ne peut rien ajouter a un panier LOCKED
    panier = ShoppingCart()
    panier.statut = "LOCKED"
    # ajouter doit lever une erreur
    with pytest.raises(PanierVerrouilleError):
        panier.ajouter(Article("1", "Article", 100, "STANDARD"))


def test_panier_locked_refuse_le_calcul():
    # REGLE 1 : le moteur refuse aussi de calculer un panier LOCKED
    panier = ShoppingCart()
    moteur = DiscountEngine()
    panier.statut = "LOCKED"
    with pytest.raises(PanierVerrouilleError):
        moteur.appliquer(panier)


def test_recalcul_apres_gel_ne_change_rien():
    # REGLE 1 + 7 : apres un gel automatique, relancer le calcul ne change rien
    panier = ShoppingCart()
    moteur = DiscountEngine()
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("Y", "Special", 200, "SPECIAL"))
    moteur.appliquer(panier)              # -> remise 180, panier VALIDATED
    remise_apres_1er_calcul = panier.remise_cumulee
    nb_lignes = len(panier.historique)
    moteur.appliquer(panier)              # 2e appel : le panier est fige
    # rien n'a bouge
    assert panier.remise_cumulee == remise_apres_1er_calcul
    assert len(panier.historique) == nb_lignes


# =====================================================================
# REGLE 8 : historique de chaque regle evaluee
# =====================================================================

def test_historique_enregistre_chaque_regle():
    # REGLE 8 : chaque regle evaluee laisse une trace dans l'historique
    panier = ShoppingCart()
    moteur = DiscountEngine()
    panier.ajouter(Article("1", "Article", 600, "STANDARD"))
    moteur.appliquer(panier)
    # on recupere tous les noms de regles enregistres
    noms = [ligne.nom for ligne in panier.historique]
    assert any("Regle 2" in n for n in noms)
    assert any("Regle 3" in n for n in noms)
    assert any("Regle 4" in n for n in noms)
    assert any("Regle 6" in n for n in noms)
    assert any("Regle 7" in n for n in noms)


def test_chaque_ligne_a_ses_quatre_informations():
    # REGLE 8 : une ligne contient nom, condition, effet et resultat
    panier = ShoppingCart()
    moteur = DiscountEngine()
    panier.ajouter(Article("1", "Article", 150, "STANDARD"))
    moteur.appliquer(panier)
    ligne = panier.historique[0]
    assert ligne.nom != ""
    assert ligne.condition != ""
    assert ligne.effet != ""
    assert ligne.resultat in ["APPLIED", "REFUSED", "PARTIALLY_APPLIED"]


def test_historique_respecte_l_ordre_d_execution():
    # REGLE 8 : la regle 4 (quantite) s'execute AVANT la regle 2 (pourcentage)
    panier = ShoppingCart()
    moteur = DiscountEngine()
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("X", "Souris", 100, "STANDARD"))
    panier.ajouter(Article("Y", "Ecran", 200, "STANDARD"))
    moteur.appliquer(panier)
    noms = [ligne.nom for ligne in panier.historique]
    # la position de la regle 4 doit etre AVANT celle de la regle 2
    position_regle_4 = noms.index("Regle 4 - Quantite identique")
    position_regle_2 = noms.index("Regle 2 - Remise de base")
    assert position_regle_4 < position_regle_2
