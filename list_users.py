
import requests
import csv

from graph_auth import get_token

token = get_token()

URL = "https://graph.microsoft.com/v1.0/users"
headers = {"Authorization": "Bearer " + token}
params = {"$select": "displayName,userPrincipalName,accountEnabled,createdDateTime", "$top": 2}

users = []
url = URL

while url:
    response = requests.get(url, headers=headers, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()
    users.extend(data["value"])
    url = data.get("@odata.nextLink")
    params = None

print(f"{'Name':<28}{'UPN':<45}{'Enabled':<9}{'Created'}")
for u in users:
    print(f"{u.get('displayName', ''):<28}{u.get('userPrincipalName', ''):<45}{str(u.get('accountEnabled')):<9}{u.get('createdDateTime', '')}")

fields = ["displayName", "userPrincipalName", "accountEnabled", "createdDateTime"]
with open("lab_users.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(users)
