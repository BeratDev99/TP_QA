# TP n°2 - Moteur de remise (TDD, Python + pytest)

Un moteur (`DiscountEngine`) qui calcule la remise d'un panier (`ShoppingCart`)
en appliquant 8 règles. Développé en **TDD**.

## Lancer les tests

```bash
pip install pytest
pytest
```

## Les fichiers

| Fichier                    | Rôle                                            |
|----------------------------|-------------------------------------------------|
| `article.py`               | la classe `Article` (id, label, prix, type)     |
| `shopping_cart.py`         | la classe `ShoppingCart` (panier)               |
| `discount_engine.py`       | la classe `DiscountEngine` (les 8 règles)       |
| `test_discount_engine.py`  | tous les tests (un test = un cas)               |

Le `type` d'un article est une simple chaîne : `"STANDARD"`, `"SPECIAL"` ou
`"CLEARANCE"`. Le `statut` du panier aussi : `"OPEN"`, `"VALIDATED"`, `"LOCKED"`.

## Les 2 branches Git (la démarche TDD)

C'est le cycle **Rouge → Vert → Refactor** :
1. on écrit un test (il échoue = rouge),
2. on écrit le code minimal pour qu'il passe (= vert),
3. on nettoie le code sans changer les tests (= refactor).

Les deux dernières étapes sont sur deux branches. **Les tests sont identiques
sur les deux branches** : c'est la preuve que le nettoyage n'a rien cassé.

| Branche    | Ce qu'il y a dedans                                                        |
|------------|----------------------------------------------------------------------------|
| `green`    | `appliquer()` est **une seule grosse fonction** lue de haut en bas.        |
| `refactor` | la même chose, mais **découpée en petites fonctions** bien nommées.        |

```bash
git checkout green     # version 1
git checkout refactor  # version 2 (nettoyée)
pytest                 # 24 tests verts dans les deux cas
```

## Mémo pour l'oral (les 8 règles)

1. **Statut** : `OPEN` = on calcule ; `VALIDATED` = figé, on ne recalcule plus ;
   `LOCKED` = on lève une erreur si on touche au panier.
2. **Remise de base** : >100 → 5 %, >300 → 8 %, >500 → 10 %. On garde **le seuil le plus haut**.
3. **Bonus SPECIAL** : +3 % s'il y a un article SPECIAL ; +8 % si SPECIAL **et** total >500. Ça **s'ajoute** à la base.
4. **Quantité** : plus de 3 articles identiques → un est **gratuit**. C'est un montant en euros, appliqué **avant** les pourcentages.
5. **CLEARANCE** : pas de remise en pourcentage dessus ; mais peut devenir gratuit via la règle 4.
6. **Plafond** : la remise ne dépasse jamais **30 %** du total brut (sinon on « écrête »).
7. **Gel** : si la remise dépasse **25 %**, le panier passe tout seul en `VALIDATED`.
8. **Historique** : chaque règle évaluée laisse une ligne (nom, condition, effet, résultat) dans l'ordre où elle a été exécutée.

## Ordre de calcul (à savoir expliquer)

Règle 4 (gratuité) **d'abord**, ensuite les pourcentages (règles 2 + 3) sur la
base hors CLEARANCE et hors article offert, puis le plafond (règle 6), puis le
gel (règle 7). Les seuils sont **stricts** : 100 € pile = 0 %, 25 % pile = pas de gel.
