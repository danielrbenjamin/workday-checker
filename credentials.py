import json

with open("constants.json","r") as f:
    constants = json.load(f)

wdUser = constants.get("Workday-Username")
wdPw = constants.get("Workday-Password")
ntfy_topic = constants.get("Ntfy-Topic")
ntfy_email = constants.get("Ntfy-Email")
sessionName = constants.get("SessionName")