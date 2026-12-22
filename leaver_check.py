import argparse
from ad_users import is_enabled, filetime_to_datetime
import os
import ssl
from datetime import datetime, timedelta, timezone
from ldap3 import Server, Connection, Tls, SUBTREE
from getpass import getpass
from dotenv import load_dotenv
from ldap3.utils.conv import escape_filter_chars

parser = argparse.ArgumentParser()
parser.add_argument("username") 
args = parser.parse_args()

PRIVILEGED_GROUPS = ["Domain Admins", "Enterprise Admins", "Schema Admins",
                     "Administrators", "Account Operators", "Backup Operators",
                     "Server Operators", "Group Policy Creator Owners"]


def connect_ad():
    load_dotenv()
    server_name = os.getenv("LDAP_SERVER")
    base = os.getenv("LDAP_BASE")
    user = os.getenv("LDAP_USER")
    ca_file = os.getenv("LDAP_CA_FILE")
    password = getpass("Password for " + user + ": ")
    tls = Tls(validate=ssl.CERT_REQUIRED, ca_certs_file=ca_file)
    server = Server(server_name, port=636, use_ssl=True, tls=tls)
    conn = Connection(server, user=user, password=password, auto_bind=True)
    return conn


def check_ad(conn, username):
    base = os.getenv("LDAP_BASE")
    safe_name = escape_filter_chars(username)
    conn.search(
        search_base=base,
        search_filter=f"(&(objectClass=user)(sAMAccountName={safe_name}))",
        search_scope=SUBTREE,
        attributes=["sAMAccountName", "userAccountControl", "lastLogonTimestamp", "memberOf"],
    )
    entries = [r for r in conn.response if r["type"] == "searchResEntry"]
    my_dict = {}
    if entries == []:
        my_dict["username"] = username
        my_dict["found"] = False
    else:
        raw = entries[0]["raw_attributes"]
        name = raw["sAMAccountName"][0].decode()
        enabled = is_enabled(raw["userAccountControl"][0])
        last = filetime_to_datetime(raw["lastLogonTimestamp"]) or "never"
        priv_group = [] 
        for d in raw["memberOf"]:
            group_name = d.decode().split(",")[0][3:]
            if group_name in PRIVILEGED_GROUPS:
                priv_group.append(group_name)
        my_dict["privileged_groups"] = priv_group
        my_dict["username"] = name
        my_dict["found"] = True
        my_dict["enabled"] = enabled
        my_dict["last_logon"] = last
    return(my_dict)

def check_salesforce(username):
    sf = {}
    sf["username"] = username
    sf["checked"] = False
    sf["note"] = "Not implemented yet"
    return sf 



conn = connect_ad()
print("bound:", conn.bound)
ad = check_ad(conn,args.username)
sf = check_salesforce(args.username)

def print_report(ad, sf):
    print(f"Leaver check: {ad['username']}")
    print("AD")
    if not ad["found"]:
        print("  not found")
    else:
        print(f"AD found: {ad['found']}, Enabled status: {ad['enabled']}, Last Logon: {str(ad['last_logon'])[:19]}, Privileged groups:  {", ".join(ad['privileged_groups']) or 'none'}")
    print("Salesforce")
    print(f"Not checked ({sf['note']})")
    

print_report(ad, sf)

