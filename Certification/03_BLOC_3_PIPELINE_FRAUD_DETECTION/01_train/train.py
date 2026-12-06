"""
Entraînement du modèle de détection de fraude (classification binaire).

Rôle dans le pipeline : étape OFFLINE. On entraîne UNE fois sur l'historique
labellisé (fraudTest.csv), on enregistre le modèle dans le Model Registry MLflow
avec l'alias @champion, puis le consumer Kafka (online) chargera ce modèle pour
scorer les transactions qui arrivent en temps réel.

Prérequis :
    - serveur MLflow lancé (docker compose up) sur http://localhost:4000
    - fichier data/fraudTest.csv téléchargé (voir scripts/download_data.sh)
    - env conda activé : conda activate fraud-pipeline

Lancer :
    python train.py
"""

import os

import mlflow
import pandas as pd
from mlflow.models import infer_signature
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:4000")
MODEL_NAME = "fraud_detector"
EXPERIMENT_NAME = "fraud_detection_v1"
DATA_PATH = "data/fraudTest.csv"

# -------------------------------------------------------------------
# 1. Chargement + nettoyage du dataset
# -------------------------------------------------------------------
# Schéma attendu de fraudTest.csv (Sparkov Credit Card Fraud dataset) :
#   trans_date_trans_time, cc_num, merchant, category, amt, first, last,
#   gender, street, city, state, zip, lat, long, city_pop, job, dob,
#   trans_num, unix_time, merch_lat, merch_long, is_fraud (target 0/1)
#
# On DROP les colonnes à cardinalité trop élevée ou directement identifiantes
# (PII qui ne doivent pas servir à prédire — fairness + RGPD) :
#   - trans_num         : identifiant unique
#   - first, last       : nom/prénom (PII pures)
#   - street, city, zip : adresse exacte (PII, redondant avec lat/long)
#   - cc_num            : numéro de carte (PII absolu)
#   - dob               : date de naissance (PII — on dérivera `age` à la place)
#   - job               : trop de cardinalité pour un one-hot naïf
#   - trans_date_trans_time, unix_time : timestamps bruts (on dérive `hour` à la place)
# -------------------------------------------------------------------

print(f"Chargement {DATA_PATH} ...")
df = pd.read_csv(DATA_PATH)

# Drop les colonnes "Unnamed:*" ajoutées par pandas si le CSV a un index non-nommé.
# L'API runtime ne les renvoie pas, donc le modèle doit être entraîné sans.
unnamed_cols = [c for c in df.columns if c.startswith("Unnamed")]
if unnamed_cols:
    print(f"  Drop colonnes index pandas : {unnamed_cols}")
    df = df.drop(columns=unnamed_cols)

print(f"  Dataset : {len(df):,} transactions, {df['is_fraud'].mean():.2%} de fraudes")

# Feature engineering minimal : âge et heure de transaction (signaux
# importants pour la fraude — les fraudeurs opèrent souvent la nuit).
df["trans_date_trans_time"] = pd.to_datetime(df["trans_date_trans_time"])
df["hour"] = df["trans_date_trans_time"].dt.hour
df["dow"] = df["trans_date_trans_time"].dt.dayofweek  # 0 = Monday
df["dob"] = pd.to_datetime(df["dob"])
df["age"] = (df["trans_date_trans_time"] - df["dob"]).dt.days // 365

# Distance Haversine simplifiée (approximation plate) merchant <-> cardholder.
# Un gros écart = signal classique de fraude (carte volée utilisée au loin).
df["distance"] = (
    (df["merch_lat"] - df["lat"]).abs() + (df["merch_long"] - df["long"]).abs()
)

PII_COLS = [
    "trans_num",
    "first",
    "last",
    "street",
    "city",
    "zip",
    "cc_num",
    "dob",
    "job",
    "trans_date_trans_time",
    "unix_time",
]
df = df.drop(columns=[c for c in PII_COLS if c in df.columns])

TARGET = "is_fraud"
y = df[TARGET].astype(int)
X = df.drop(columns=[TARGET])

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# -------------------------------------------------------------------
# 2. Pipeline sklearn
# -------------------------------------------------------------------
# On sépare les colonnes par TYPE (pas de liste écrite à la main → robuste
# si le dataset évolue). Les colonnes numériques sont standardisées, les
# catégorielles one-hot encoded.
# -------------------------------------------------------------------

categorical_cols = X.select_dtypes(include="object").columns.tolist()
numeric_cols = X.select_dtypes(exclude="object").columns.tolist()
print(f"  Features : {len(numeric_cols)} numériques + {len(categorical_cols)} catégorielles")

preprocessor = ColumnTransformer(
    transformers=[
        ("num", StandardScaler(), numeric_cols),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), categorical_cols),
    ]
)

model = Pipeline(
    steps=[
        ("preprocessing", preprocessor),
        # class_weight="balanced" obligatoire : <0.5% de fraudes dans le dataset,
        # un modèle naïf prédirait "no fraud" tout le temps et aurait 99.5% d'accuracy.
        (
            "classifier",
            RandomForestClassifier(
                n_estimators=200,
                max_depth=12,
                class_weight="balanced",
                n_jobs=-1,
                random_state=42,
            ),
        ),
    ]
)

# -------------------------------------------------------------------
# 3. Entraînement + tracking MLflow
# -------------------------------------------------------------------

mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
mlflow.set_experiment(EXPERIMENT_NAME)

print(f"\nEntraînement sur {len(X_train):,} transactions ...")
with mlflow.start_run() as run:
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]  # proba classe "fraud=1"

    metrics = {
        "accuracy": accuracy_score(y_test, y_pred),
        "precision_fraud": precision_score(y_test, y_pred),
        "recall_fraud": recall_score(y_test, y_pred),
        "f1_fraud": f1_score(y_test, y_pred),
        "roc_auc": roc_auc_score(y_test, y_proba),
        "fraud_rate_train": float(y_train.mean()),
    }
    mlflow.log_params(
        {
            "model": "RandomForestClassifier",
            "n_estimators": 200,
            "max_depth": 12,
            "class_weight": "balanced",
            "n_features": X_train.shape[1],
        }
    )
    mlflow.log_metrics(metrics)
    print("\nMétriques test :")
    for k, v in metrics.items():
        print(f"  {k:20s} = {v:.4f}")

    mlflow.sklearn.log_model(
        model,
        name="model",
        signature=infer_signature(X_train, y_pred),
        input_example=X_train.head(2),
        registered_model_name=MODEL_NAME,
    )

# -------------------------------------------------------------------
# 4. Poser l'alias "champion" sur la dernière version enregistrée
# -------------------------------------------------------------------
# C'est ce que le consumer chargera avec "models:/fraud_detector@champion".
# Pattern canary possible plus tard : "@candidate" sur une nouvelle version,
# comparer les métriques, puis bascule "@champion" si meilleure.
# -------------------------------------------------------------------

client = mlflow.MlflowClient()
versions = client.search_model_versions(f"name='{MODEL_NAME}'")
last_version = max(int(v.version) for v in versions)
client.set_registered_model_alias(MODEL_NAME, "champion", last_version)
print(f"\n✅ Modèle '{MODEL_NAME}' v{last_version} enregistré avec l'alias @champion")
print(f"   MLflow UI : {MLFLOW_TRACKING_URI}")
