"""Constantes pour l'intégration Synology Router (SRM)."""

DOMAIN = "synology_router"

CONF_HOST = "host"
CONF_PORT = "port"
CONF_USERNAME = "username"
CONF_PASSWORD = "password"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_PORT = 8000
DEFAULT_SCAN_INTERVAL = 60  # secondes

# Clés internes
DATA_COORDINATOR = "coordinator"
DATA_API = "api"

# Identité du device dans HA
MANUFACTURER = "Synology"
