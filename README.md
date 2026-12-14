# Gestionnaire de mots de passe

Application de bureau locale, développée en Python avec Tkinter et SQLite, pour enregistrer et consulter des identifiants de sites.

> **Projet de démonstration pour portfolio — non audité et non destiné au stockage de secrets réels ou professionnels.**

## Fonctionnalités

- Création de comptes locaux et authentification.
- Ajout, affichage, copie et suppression d’identifiants.
- Chiffrement AES-GCM des données enregistrées : site, nom d’utilisateur et mot de passe associé.
- Base de données SQLite locale.
- Tests automatisés du chiffrement et des principales opérations backend.

Les mots de passe des comptes sont stockés sous forme de hachage, et non en clair.

## Prérequis

- Python 3.9 ou ultérieur.
- Les dépendances indiquées dans `requirements.txt`.

## Installation

Clonez le dépôt et placez-vous dans son dossier :

    git clone https://github.com/TheoCaudan/password_manager.git
    cd password_manager

Installez les dépendances :

    python -m pip install -r requirements.txt

## Lancement

Démarrez l’application :

    python ui.py

La base `password_manager.db` est créée localement au premier lancement si elle n’existe pas.

## Utilisation

1. Créez un compte avec un nom d’utilisateur et un mot de passe principal.
2. Connectez-vous avec ce compte.
3. Ajoutez un site, le nom d’utilisateur associé et son mot de passe.
4. Sélectionnez une entrée pour afficher ou copier son mot de passe.
5. Utilisez le bouton **Supprimer** pour retirer une entrée.

Les mots de passe copiés sont placés dans le presse-papiers du système. Pensez à le vider après utilisation.

## Exécuter les tests

Depuis la racine du projet, lancez :

    python -m unittest discover -s tests -v

Les tests couvrent notamment le chiffrement et le déchiffrement AES-GCM, le rejet d’un mauvais mot de passe, la détection d’une donnée altérée et les principales opérations de la base de données.

## Structure du projet

- `backend.py` : chiffrement, authentification et opérations sur la base de données.
- `db_setup.py` : création du schéma SQLite.
- `ui.py` : interface graphique Tkinter.
- `tests/test_crypto.py` : tests du chiffrement.
- `tests/test_backend.py` : tests du backend.
- `requirements.txt` : dépendances du projet.

## Limites et sécurité

Ce projet est un prototype personnel. Il n’a pas fait l’objet d’un audit de sécurité indépendant et ne doit pas être considéré comme un gestionnaire de mots de passe prêt pour la production.

- La base de données est stockée localement sur la machine.
- Il n’y a ni synchronisation entre appareils, ni partage d’équipe, ni autofill dans le navigateur.
- La sécurité dépend notamment de la protection du poste et du mot de passe principal.
- Le presse-papiers peut conserver un mot de passe après sa copie.
- Toute personne ayant accès au compte système et au fichier de base peut tenter une attaque hors ligne.

N’utilisez pas ce prototype pour protéger des identifiants réels ou sensibles.

## Licence

Ce projet est distribué sous licence MIT. Consultez le fichier `LICENSE` pour les conditions applicables.
