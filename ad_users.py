import os
import ssl
from datetime import datetime, timedelta, timezone
from ldap3 import Server, Connection, Tls, SUBTREE
from getpass import getpass
from dotenv import load_dotenv

def filetime_to_datetime(raw_list):
    if not raw_list or int(raw_list[0]) == 0:
        return None
    ticks = int(raw_list[0])
    return datetime(1601, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=ticks / 10)

def is_enabled(uac):
    return (int(uac) & 2) == 0

if __name__ == "__main__":
    load_dotenv()
    server_name = os.getenv("LDAP_SERVER")
    base = os.getenv("LDAP_BASE")
    user = os.getenv("LDAP_USER")
    ca_file = os.getenv("LDAP_CA_FILE")

    password = getpass("Password for " + user + ": ")
    tls = Tls(validate=ssl.CERT_REQUIRED, ca_certs_file=ca_file)
    server = Server(server_name, port=636, use_ssl=True, tls=tls)
    conn = Connection(server, user=user, password=password, auto_bind=True)
    print("bound:", conn.bound)

    results = conn.extend.standard.paged_search(
        search_base=base,
        search_filter="(&(objectClass=user)(objectCategory=person))",
        search_scope=SUBTREE,
        attributes=["sAMAccountName", "userAccountControl", "lastLogonTimestamp", "pwdLastSet", "memberOf"],
        paged_size=5,
        generator=True,
    )

    entries = [r for r in results if r["type"] == "searchResEntry"]
    print(f"{'Account':<16}{'Enabled':<9}{'Groups':<8}{'Last logon':<28}{'Password set'}")
    for e in entries:
        raw = e["raw_attributes"]
        name = raw["sAMAccountName"][0].decode()
        enabled = is_enabled(raw["userAccountControl"][0])
        groups = len(raw["memberOf"])
        last = filetime_to_datetime(raw["lastLogonTimestamp"]) or "never"
        pwd = filetime_to_datetime(raw["pwdLastSet"]) or "never"
        print(f"{name:<16}{str(enabled):<9}{groups:<8}{str(last)[:19]:<28}{str(pwd)[:19]}")
