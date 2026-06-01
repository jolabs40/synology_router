# Synology Router (SRM) — Intégration Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)

Intégration personnalisée pour les routeurs **Synology** sous **SRM** (Synology Router Manager),
testée sur un **RT2600ac** (SRM 1.3.x). Elle interroge l'API Web locale du routeur et expose
capteurs, présence des appareils et quelques commandes.

## ✨ Fonctionnalités

- **Capteurs** : appareils en ligne, IP publique, statut WAN, charge CPU %, utilisation mémoire %, débits ↓/↑.
- **Binary sensor** : connectivité WAN.
- **Switch** : Wi-Fi invité (on/off).
- **Bouton** : redémarrage du routeur.
- **Device tracker** : présence par adresse MAC, basée sur le **statut online réel** du routeur
  (`SYNO.Core.Network.NSM.Device`), pas seulement les baux DHCP. Inclut les appareils hors-ligne.
  Seuls les appareils « personnes » (smartphone / wearable / ordinateur) sont **activés par défaut**.
- **Liste complète des appareils** exposée en attribut `devices` du capteur de comptage
  (avec catégorie, IP, connexion, statut) — pratique pour une carte Lovelace.

## 📦 Installation

### Via HACS (recommandé)
1. HACS → **Intégrations** → menu ⋮ → **Dépôts personnalisés**.
2. Ajoute `https://github.com/jolabs40/synology_router` — catégorie **Integration**.
3. Installe **Synology Router (SRM)**, puis **redémarre** Home Assistant.

### Manuelle
Copie `custom_components/synology_router/` dans le dossier `config/custom_components/` de Home Assistant, puis redémarre.

## ⚙️ Configuration

Deux possibilités.

### Via l'interface (config flow)
**Paramètres → Appareils et services → Ajouter une intégration → Synology Router**.

### Via YAML (`configuration.yaml` + `secrets.yaml`)
```yaml
# configuration.yaml
synology_router:
  host: 192.168.2.1
  port: 8000
  username: !secret srm_username
  password: !secret srm_password
  scan_interval: 60
```
```yaml
# secrets.yaml
srm_username: "votre_utilisateur"
srm_password: "votre_mot_de_passe"
```

> 💡 Crée de préférence un **compte admin dédié** sur le routeur pour l'intégration.

## 🧩 Entités créées

| Entité | Description |
|--------|-------------|
| `sensor.appareils_connectes` | Nombre d'appareils en ligne (+ attribut `devices` = liste complète) |
| `sensor.ip_publique` | IP publique (WAN) |
| `sensor.statut_wan` | Statut de la connexion WAN |
| `sensor.charge_cpu` / `sensor.utilisation_memoire` | Charge CPU % / RAM % |
| `sensor.debit_descendant` / `sensor.debit_montant` | Débits réseau (kB/s) |
| `binary_sensor.wan_en_ligne` | Connectivité WAN |
| `switch.wi_fi_invite` | Wi-Fi invité on/off |
| `button.redemarrer` | Redémarrage du routeur |
| `device_tracker.<appareil>` | Présence par MAC (statut online réel) |

## 🎴 Exemple de carte Lovelace (liste des appareils)

```yaml
type: markdown
content: |
  {% set devices = state_attr('sensor.appareils_connectes', 'devices') or [] %}
  ## 📡 Appareils réseau — {{ devices | selectattr('is_online') | list | count }} en ligne / {{ devices | count }}
  | Nom | IP | Catégorie | Conn. | État |
  |---|---|---|---|---|
  {% for d in devices | sort(attribute='is_online', reverse=true) %}| {{ d.hostname }} | {{ d.ip or '—' }} | {{ d.category or '' }} | {{ d.connection or '' }} | {{ '✅' if d.is_online else '❌' }} |
  {% endfor %}
```

## ⚠️ Notes & limites

- **HTTP local** sur le port d'admin (8000 par défaut). À utiliser sur un réseau de confiance.
- Certaines actions d'écriture (Wi-Fi invité, redémarrage) dépendent de la version de SRM ;
  signale un souci via les *issues* si une commande échoue.
- Pour la présence **des personnes**, l'intégration `mobile_app` (GPS) reste plus fiable que la
  présence Wi-Fi du routeur (veille Wi-Fi, MAC aléatoires). Les trackers routeur conviennent bien
  comme **condition secondaire** ou pour des appareils fixes.
- Non affilié à Synology. Fourni « tel quel », sans garantie.

## 📄 Licence

[MIT](LICENSE)
