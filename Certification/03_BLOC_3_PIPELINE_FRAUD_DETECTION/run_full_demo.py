"""
run_full_demo.py — scénario de démo complet, en une seule commande.

Pour la soutenance ou la vidéo QuickTime : plutôt que d'alterner entre
inject_fraud.py, inject_bad_tx.py et make check dans trois terminaux
différents, ce script joue tout le scénario d'un coup et affiche un
bilan structuré à la fin.

Scénario (durée ~40 s) :
  1. Deux transactions légitimes (grocery_pos, gas_transport) — le
     consumer doit les logger en ✅ ok avec une proba < 45 %.
  2. Une transaction frauduleuse « profil modéré » (shopping_net, 02h30 UTC,
     distance ~80°, montant ~$4800) — proba > 45 % → 🚨 FRAUD + email.
  3. Une transaction frauduleuse « profil extrême » (shopping_net, 03h UTC,
     Honolulu → Moscou ~228°, montant $9987, porteur 92 ans) — proba > 45 %
     → 🚨 FRAUD + email d'alerte envoyé immédiatement.
  4. Une transaction corrompue (6 violations Pandera simultanées) — le
     consumer doit afficher ⚠ Batch rejeté avec le détail des règles.

Puis affiche un bilan Kafka + un dump de la base Neon via check_db.py.

Lancer (consumer et pipeline Docker déjà up) :

    python run_full_demo.py
"""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

from confluent_kafka import Producer

# On réutilise les payloads déjà éprouvés
from inject_fraud import build_suspicious_tx
from inject_bad_tx import build_bad_tx


TOPIC = "transactions"
BOOTSTRAP = "localhost:9092"

# Pause entre chaque injection : laisse le temps au consumer de parser,
# scorer, logger et éventuellement envoyer l'email d'alerte.
WAIT_BETWEEN = 4  # secondes


# ---------------------------------------------------------------------
# Présentation
# ---------------------------------------------------------------------
def banner(title: str):
    print()
    print("╔" + "═" * 72 + "╗")
    print(f"║  {title:<70}  ║")
    print("╚" + "═" * 72 + "╝")


def step(num: int, text: str):
    print()
    print(f"▶ Étape {num} — {text}")
    print("─" * 74)


# ---------------------------------------------------------------------
# Payloads légitimes
# ---------------------------------------------------------------------
def build_legit_tx(variant: int) -> dict:
    """
    Construit une transaction légitime réaliste : petit montant, catégorie
    courante, horaire actuel, distance domicile↔marchand faible.
    """
    cases = [
        # Cas 1 : courses au supermarché
        {
            "cc_num": 4716392837421903,
            "trans_num": f"legit_grocery_{int(time.time())}",
            "amt": 42.18,
            "merchant": "fraud_Monahan-Bogisich",   # le préfixe fraud_ est
                                                     # juste la convention
                                                     # du dataset Sparkov
            "category": "grocery_pos",
            "first": "Marie", "last": "Durand",
            "street": "15 Main Street", "city": "Los Angeles",
            "state": "CA", "zip": 90001, "job": "Teacher",
            "dob": "1985-03-22", "gender": "F",
            "lat": 34.0522, "long": -118.2437,
            "merch_lat": 34.0530, "merch_long": -118.2440,  # <1 km
            "city_pop": 3_990_000,
            "current_time": int(time.time() * 1000),
        },
        # Cas 2 : station essence
        {
            "cc_num": 5432109876543210,
            "trans_num": f"legit_gas_{int(time.time())}",
            "amt": 56.45,
            "merchant": "fraud_Spinka Inc",
            "category": "gas_transport",
            "first": "Pierre", "last": "Martin",
            "street": "42 Oak Avenue", "city": "Dallas",
            "state": "TX", "zip": 75201, "job": "Engineer",
            "dob": "1978-11-05", "gender": "M",
            "lat": 32.7767, "long": -96.7970,
            "merch_lat": 32.7800, "merch_long": -96.8005,  # <1 km
            "city_pop": 1_345_000,
            "current_time": int(time.time() * 1000),
        },
    ]
    return cases[variant % len(cases)]


# ---------------------------------------------------------------------
# Payload fraude critique (signaux empilés pour maximiser la proba)
# ---------------------------------------------------------------------
def build_critical_fraud_tx() -> dict:
    """
    Construit une transaction aux signaux de fraude EXTRÊMES, calibrée
    pour franchir le seuil d'alerte opérationnel à 45 %.

    Signaux empilés (vs build_suspicious_tx qui est "modéré") :
      - Montant : $9 987 (vs $4 812) — bord supérieur du vraisemblable
      - Distance : ~228° (Honolulu → Moscou) vs ~80° — géographiquement absurde
      - Horaire : 03h UTC (vs 02h30) — pic absolu de fraude nocturne
      - Âge : 92 ans (vs 60) — profil atypique pour du shopping_net
    """
    # Timestamp = aujourd'hui à 03h00 UTC
    now_s = int(time.time())
    today_midnight = now_s - (now_s % 86400)
    three_am_utc_ms = (today_midnight + 3 * 3600) * 1000

    return {
        # Identifiants techniques
        "cc_num": 4532015112830366,
        "trans_num": f"critical_{int(time.time())}",

        # SIGNAL EXTRÊME #1 — montant très élevé
        "amt": 9987.43,
        "merchant": "fraud_Beer-Jast",
        "category": "shopping_net",

        # PII client (seront droppées)
        "first": "Martha", "last": "Kowalski",
        "street": "4821 Kalakaua Ave", "city": "Honolulu",
        "state": "HI", "zip": 96815,
        "job": "Retired", "dob": "1932-04-08",     # 92 ans — SIGNAL #2

        # SIGNAL EXTRÊME #3 — géoloc absurde (Honolulu → Moscou)
        "lat": 21.3069,
        "long": -157.8583,
        "merch_lat": 55.7558,
        "merch_long": 37.6173,
        "city_pop": 350_964,

        # SIGNAL EXTRÊME #4 — horaire 03h UTC pile
        "current_time": three_am_utc_ms,
        "gender": "F",
    }


# ---------------------------------------------------------------------
# Publication Kafka
# ---------------------------------------------------------------------
def publish(producer: Producer, tx: dict, label: str):
    """Publie une transaction au format split (comme l'API HF le renvoie)."""
    payload = {
        "columns": list(tx.keys()),
        "index": [0],
        "data": [list(tx.values())],
    }
    producer.produce(TOPIC, value=json.dumps(payload).encode("utf-8"))
    producer.poll(0)
    print(f"    → {label}")


# ---------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------
def _inject_legit(producer, variant):
    """Inject une tx légitime (variant 0 = grocery, 1 = gas)."""
    tx = build_legit_tx(variant)
    publish(
        producer, tx,
        f"[LEGIT_{variant+1}] ${tx['amt']:>8.2f}  "
        f"{tx['category']:<15}  {tx['merchant']}"
    )


def _inject_suspect(producer):
    """Inject la 1ʳᵉ fraude (profil modéré — déclenche alerte à 45 %)."""
    tx = build_suspicious_tx()
    publish(
        producer, tx,
        f"[SUSPECT]  ${tx['amt']:>8.2f}  shopping_net     {tx['merchant']}  "
        "— 02h30 UTC · distance ~80°"
    )


def _inject_critical(producer):
    """Inject la 2ᵉ fraude (profil extrême — déclenche alerte à 45 %)."""
    tx = build_critical_fraud_tx()
    publish(
        producer, tx,
        f"[CRITICAL] ${tx['amt']:>8.2f}  shopping_net     {tx['merchant']}  "
        "— 03h UTC · distance ~228° · porteur 92 ans"
    )


def _inject_bad(producer):
    """Inject la tx corrompue (6 violations Pandera)."""
    tx = build_bad_tx()
    publish(
        producer, tx,
        f"[BAD]      amt={tx['amt']:+.1f}  cc_num={tx['cc_num']}  "
        f"category={tx['category']!r}  state={tx['state']!r}  "
        f"lat={tx['lat']}  merch_long={tx['merch_long']}"
    )


def run_single_step(step_num: int):
    """Mode manuel : injecte une seule transaction (pour la démo vidéo)."""
    producer = Producer({"bootstrap.servers": BOOTSTRAP})
    labels = {
        1: "Transaction LÉGITIME #1 (grocery)",
        2: "Transaction LÉGITIME #2 (gas)",
        3: "Fraude #1 (profil modéré) — proba > 45 % → 🚨 FRAUD + email",
        4: "Fraude #2 (profil extrême) — proba > 45 % → 🚨 FRAUD + email",
        5: "Transaction CORROMPUE — 6 violations Pandera → batch rejeté",
    }
    banner(f"ÉTAPE {step_num}/5 — {labels[step_num]}")
    if step_num == 1:
        _inject_legit(producer, 0)
    elif step_num == 2:
        _inject_legit(producer, 1)
    elif step_num == 3:
        _inject_suspect(producer)
    elif step_num == 4:
        _inject_critical(producer)
    elif step_num == 5:
        _inject_bad(producer)
    producer.flush(timeout=5)
    print()
    print("✅ Publié. Bascule sur le terminal consumer pour voir la réaction.")


def main():
    parser = argparse.ArgumentParser(description="Démo Bloc 3 — flow complet ou étape unique.")
    parser.add_argument(
        "--step", type=int, choices=[1, 2, 3, 4, 5],
        help="Injecte UNIQUEMENT l'étape N (défaut : enchaîne les 5 étapes + bilan)."
    )
    args = parser.parse_args()

    # ─── MODE MANUEL (une seule étape) ─────────────────────
    if args.step:
        run_single_step(args.step)
        return

    # ─── MODE AUTO (toutes les étapes + bilan) ─────────────
    banner("DÉMO END-TO-END · BLOC 3 · FRAUD DETECTION PIPELINE")
    print("Scénario : 2 légitimes → 1 suspecte → 1 critique → 1 corrompue → bilan Neon")
    print()
    print("👉 Ouvre le terminal CONSUMER en parallèle pour voir le scoring en direct.")
    print(f"   Pause de {WAIT_BETWEEN} s entre chaque étape pour laisser les logs sortir.")
    print()
    print("💡 Astuce : `python run_full_demo.py --step N` pour injecter manuellement l'étape N.")

    producer = Producer({"bootstrap.servers": BOOTSTRAP})
    stats = {"legit": 0, "suspect": 0, "critical": 0, "rejected": 0}

    # ── Étape 1-2 : 2 légit ────────────────────────────────
    step(1, "Deux transactions légitimes (profil normal)")
    for i in range(2):
        _inject_legit(producer, i)
        stats["legit"] += 1
        time.sleep(WAIT_BETWEEN)

    # ── Étape 3 : fraude suspecte ──────────────────────────
    step(2, "Fraude #1 — profil modéré (proba > 45 %) → 🚨 FRAUD + email")
    _inject_suspect(producer)
    stats["suspect"] += 1
    time.sleep(WAIT_BETWEEN)

    # ── Étape 4 : fraude critique ──────────────────────────
    step(3, "Fraude #2 — profil extrême (proba > 45 %) → 🚨 FRAUD + email")
    _inject_critical(producer)
    stats["critical"] += 1
    time.sleep(WAIT_BETWEEN + 2)   # on laisse partir l'email d'alerte

    # ── Étape 4 : corrompue ────────────────────────────────
    step(4, "Transaction CORROMPUE (6 violations Pandera simultanées)")
    _inject_bad(producer)
    stats["rejected"] += 1
    producer.flush(timeout=5)
    time.sleep(WAIT_BETWEEN)

    # ── Bilan streaming ────────────────────────────────────
    banner("BILAN STREAMING KAFKA")
    total = sum(stats.values())
    print(f"    Transactions émises :  {total}")
    print(f"       ├─  légitimes      :  {stats['legit']}")
    print(f"       ├─  suspectes      :  {stats['suspect']}   (prédite ≥ 50 %, pas d'alerte)")
    print(f"       ├─  critiques      :  {stats['critical']}   (profil extrême, email d'alerte)")
    print(f"       └─  corrompues     :  {stats['rejected']}   (rejet Pandera attendu)")
    print()
    print("    Côté consumer tu dois voir :")
    print("       ✅  2 lignes « ok »       avec proba < 50 %")
    print("       🚨  2 lignes « FRAUD »     avec proba > 45 % + 2 emails d'alerte")
    print("       🚨  2 lignes « FRAUD »    avec proba > 45 % + emails envoyés")
    print("       ⚠   1 bloc « Batch rejeté » avec les 6 règles Pandera listées")

    # ── Check DB ───────────────────────────────────────────
    banner("ÉTAT DE LA BASE NEON POSTGRES")
    check_db = Path(__file__).parent / "check_db.py"
    if check_db.exists():
        subprocess.run([sys.executable, str(check_db)], check=False)
    else:
        print("    ⚠  check_db.py introuvable — lance `make check` manuellement.")

    print()
    print("Démo terminée. Tu peux arrêter la vidéo.")


if __name__ == "__main__":
    main()
