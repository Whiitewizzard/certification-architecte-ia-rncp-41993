"""
schemas.py — Schéma Pandera des transactions reçues de l'API HuggingFace.

Utilisé par consumer.py pour valider chaque message Kafka AVANT le feature
engineering. Les messages qui ne respectent pas le contrat sont rejetés et
loggés (pas d'insert dans Neon, pas d'alerte, pas de prédiction faussée).

Pourquoi valider :
  - L'API externe peut changer sans préavis (ajout de colonne, format bizarre)
  - Des valeurs aberrantes (amt négatif, lat > 90, etc.) casseraient le modèle
  - RGPD : on vérifie que les PII attendues sont bien là avant de les drop

Décision de design : on valide la donnée BRUTE (avant PII drop), pas la donnée
transformée. Comme ça on détecte aussi les problèmes sur les champs PII qu'on
va dropper juste après — par exemple un cc_num mal formé indique que le flux
est corrompu à la source.
"""

import pandera.pandas as pa
from pandera.pandas import Column, DataFrameSchema, Check


# Catégories de marchands observées dans le dataset fraudTest.csv
# (14 valeurs stables, pas de risque qu'il y en ait de nouvelles côté API HF)
CATEGORIES_VALIDES = {
    "entertainment", "food_dining", "gas_transport", "grocery_net",
    "grocery_pos", "health_fitness", "home", "kids_pets",
    "misc_net", "misc_pos", "personal_care", "shopping_net",
    "shopping_pos", "travel",
}


# Schéma principal : on fait du strict=False pour tolérer des colonnes
# supplémentaires que l'API pourrait renvoyer à l'avenir (défensif).
FraudTransactionSchema = DataFrameSchema(
    columns={
        # ─── Identifiants techniques ───────────────────────────
        "cc_num": Column(
            int,
            # Numéros observés dans le dataset : 12 à 16 chiffres (certaines cartes
            # régionales US ou préfixes marchands courts). On accepte 10 à 19 chiffres
            # pour couvrir ISO/IEC 7812 et les exceptions du flux HF réel.
            checks=Check.in_range(1_000_000_000, 9_999_999_999_999_999_999),
            nullable=False,
        ),
        "trans_num": Column(str, nullable=True),  # pas toujours renvoyé par l'API HF

        # ─── Montant et marchand ───────────────────────────────
        "amt": Column(
            float,
            # Un paiement négatif n'existe pas, et > 10 k€ en une tx c'est suspect
            # (le dataset d'entraînement max observé est 28 948 $, on laisse marge)
            checks=[
                Check.greater_than(0),
                Check.less_than_or_equal_to(50_000),
            ],
            nullable=False,
        ),
        "merchant": Column(str, nullable=False),
        "category": Column(
            str,
            checks=Check.isin(CATEGORIES_VALIDES),
            nullable=False,
        ),

        # ─── PII client (on les vérifie avant de les drop, cf docstring) ──
        "first": Column(str, nullable=False),
        "last": Column(str, nullable=False),
        "street": Column(str, nullable=False),
        "city": Column(str, nullable=False),
        "state": Column(
            str,
            # Codes US sur 2 lettres majuscules (ex: "NY", "CA")
            checks=Check.str_matches(r"^[A-Z]{2}$"),
            nullable=False,
        ),
        "zip": Column(int, nullable=False),
        "job": Column(str, nullable=True),
        "dob": Column(str, nullable=False),  # string ISO, pandas convertira plus tard

        # ─── Géoloc client + marchand ──────────────────────────
        "lat": Column(float, checks=Check.in_range(-90, 90), nullable=False),
        "long": Column(float, checks=Check.in_range(-180, 180), nullable=False),
        "merch_lat": Column(float, checks=Check.in_range(-90, 90), nullable=False),
        "merch_long": Column(float, checks=Check.in_range(-180, 180), nullable=False),
        "city_pop": Column(int, checks=Check.greater_than_or_equal_to(0), nullable=True),

        # ─── Timestamp ─────────────────────────────────────────
        # L'API HF renvoie TOUJOURS "current_time" (unix ms). Le dataset d'entraînement
        # fraudTest.csv a "trans_date_trans_time" à la place. Dans le flux temps réel
        # on exige current_time, sinon le feature engineering plante sur l'absence
        # de colonne time (bug attrapé en test d'injection — cf docs/DATA_QUALITY.md).
        "current_time": Column(int, nullable=False),
        "unix_time": Column(int, nullable=True, required=False),
        "trans_date_trans_time": Column(str, nullable=True, required=False),

        # ─── Facultatifs selon source ──────────────────────────
        "gender": Column(str, checks=Check.isin({"M", "F"}), nullable=True, required=False),
        "is_fraud": Column(int, nullable=True, required=False),  # parfois renvoyé pour debug
    },
    strict=False,   # tolère les colonnes inattendues au lieu de rejeter tout le batch
    coerce=True,    # essaie de caster les types quand l'API renvoie des strings ("42" → 42)
)


def validate_transaction_batch(df):
    """
    Valide un DataFrame de transactions contre le schéma.

    Returns:
        tuple (df_valide, erreurs) où erreurs est None si tout passe,
        sinon une string multi-ligne décrivant les lignes rejetées.
    """
    try:
        df_valide = FraudTransactionSchema.validate(df, lazy=True)
        return df_valide, None
    except pa.errors.SchemaErrors as exc:
        # lazy=True → récupère TOUTES les erreurs d'un coup au lieu de stopper à la 1ère
        # exc.failure_cases est un DataFrame des échecs (colonne, index, valeur, règle)
        resume = exc.failure_cases.head(20).to_string(index=False)
        return None, resume
