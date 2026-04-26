import json

with open("constants.json", "r") as f:
    constants = json.load(f)

WD_USER = constants.get("Workday-Username")
WD_PW = constants.get("Workday-Password")
NTFY_TOPIC = constants.get("Ntfy-Topic")
NTFY_EMAIL = constants.get("Ntfy-Email")
NTFY_TOKEN = constants.get("Ntfy-Token")
SESSION_NAME = constants.get("SessionName")