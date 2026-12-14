import time
import argparse
from graph_auth import get_token
import requests

parser = argparse.ArgumentParser(description="Show a user and optionally revoke sessions")
parser.add_argument("upn")
parser.add_argument("--execute", action="store_true", help="Run execution")
args = parser.parse_args()

token=get_token()
upn = args.upn

def get_user(token,upn):
    url = f'https://graph.microsoft.com/v1.0/users/{upn}'
    header = {"Authorization": f"Bearer {token}"}
    params = {"$select": "displayName,accountEnabled,refreshTokensValidFromDateTime"}
    response = requests.get(url, headers=header, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()
    return data

def revoke_user(token,upn):
    url = f'https://graph.microsoft.com/v1.0/users/{upn}/revokeSignInSessions'
    header = {"Authorization": f"Bearer {token}"}
    response = requests.post(url, headers=header, timeout=30)
    response.raise_for_status()
    data = response.json()
    return data



response=get_user(token,upn)
before = response['refreshTokensValidFromDateTime']
print(f"Display Name: {response['displayName']}, Account Enabled: {response['accountEnabled']}, Refresh Token valid since: {response['refreshTokensValidFromDateTime']}")


if args.execute:
    print(f'Revoking sessions for {upn}')    
    revoke=revoke_user(token,upn)
    time.sleep(5)
    response=get_user(token,upn)
    after = response['refreshTokensValidFromDateTime']
    print(revoke)
    print(f'Tokens valid from before:{before} and after:{after}')
else:
    print(f'Would revoke sessions for {upn}')
