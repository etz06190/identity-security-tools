# Week 1 (November 2026): tokens, claims and the two flows

What is a token

A token is issued by an authorization server after a successful authentication. It is a signed statement of authorization, created by the authorization server and checked by the resource server.

It is made of three parts, separated by dots in its encoded form: the header, which gives the token type, the algorithm used to create the signature and the ID of the key that signed it; the payload, which contains the claims; and the signature.

The issuer signs the token with its own private key. The checker verifies the signature with the matching public key, which the issuer publishes, and uses the key ID (kid) in the header to know which public key to use. A valid signature proves that the token came from that issuer and lets the checker detect any tampering. The checker also verifies that the issuer is one it trusts, that it is itself the intended audience, and that the token has not expired.

A token is valid for a limited time (3,600 seconds in my case). This short lifetime is a security mechanism for two reasons. First, the checker has no way to verify the identity of whoever presents the token: anyone who presents it is granted the rights it represents, which is why it is called a bearer token. A stolen token therefore works for the thief until it expires. Second, if the authorization is revoked at the issuer, the checker has no way of knowing, because it only examines the token itself.

The content of a token is not hidden. It is base64url encoded, not encrypted, and can easily be decoded, so it must never contain a password or any other secret. The token itself, however, must be stored and handled as securely as a password. 


What the claims mean

Who issued this token?
Delegated flow: "iss": "https://sts.windows.net/<tenant-id>/"
App-only flow: "iss": "https://sts.windows.net/<tenant-id>/"
In both flows this is answered by the iss (issuer) claim. It identifies the authorization server, and the tenant, that issued the token. The checker compares it with the issuer it trusts.

Who is it meant for?
Delegated flow: "aud": "00000003-0000-0000-c000-000000000000"
App-only flow: "aud": "https://graph.microsoft.com"
This is answered by the aud (audience) claim, which names the resource the token is intended for. The two values look different but both refer to Microsoft Graph: the first is Graph’s application ID and the second is its address. A resource server accepts a token only if the audience is itself.

When is it valid?
Three claims answer this: iat (issued at), nbf (not before) and exp (expiry). Each is a point in time, written as the number of seconds since January 1, 1970 (UTC). The token is valid from nbf until exp. Subtracting iat from exp gives the lifetime, which was about one hour for both of my tokens.

Who or what is it about?
The delegated token carries several claims that describe the user, such as "name": "alice.lab" and "upn": "alice.lab@<lab-tenant>.onmicrosoft.com", along with her object ID in oid.
The app-only token describes no person. It identifies the application through "oid": "3b94…" (the object ID of its service principal) and "app_displayname": "graph-lab-clientcred".

What is it allowed to do?
Delegated flow: "scp": "openid profile User.Read email"
App-only flow: "roles": ["User.Read.All"]
Each flow uses its own claim. In the delegated flow the rights are in scp (scope). Here the application may sign the user in and read that user’s own profile and email address. In the app-only flow the rights are in roles. Here the application may read the profile of every user in the tenant.

How the two flows differ

Who proves their identity, and with what?
In the delegated flow, the user proves her identity with a password. The token records this in "amr": ["pwd"].
In the app-only flow, the application proves its own identity with its application ID and its client secret.

Is a human present? Is a browser involved?
A human and a browser are involved in the delegated flow. Neither is involved in the app-only flow.

Which claims appear in one token and not the other?
scp, name and upn appear only in the delegated token.
roles and idp appear only in the app-only token.

How are the permissions expressed, and who granted them?
In the delegated flow, permissions are expressed in scp and were granted by the user herself, who consented when she signed in.
In the app-only flow, permissions are expressed in roles and were granted by an administrator. An application cannot grant permissions to itself.

What can a thief do with each kind of stolen token, and for how long?
A thief could do more damage with the app-only token, because it gives read access to every user in the tenant’s directory. That is valuable reconnaissance against the organization. The delegated token is limited to one user’s data, so the impact is smaller. In both cases the token works until it expires, about an hour after it was issued.

The delegated flow is used when a person is present at the screen. The app-only flow is used for automations that run in the background.

A stolen token is only useful for about an hour, so the more serious theft in each flow is the credential that can obtain new ones. In the app-only flow that is the client secret. A thief who has it can request new access tokens as the application until an administrator deletes or replaces the secret, or until the secret reaches its own expiry date, which can be months or years away. In the delegated flow it is the refresh token, which lets the client obtain new access tokens and lives much longer than they do. It stops working when the user’s password is changed, when an administrator revokes the user’s sessions, when the account is disabled, or when the user removes the application’s access. In both cases, an access token that was already issued keeps working until it expires. The difference is that ordinary events such as a password change cut off a stolen refresh token, while nothing interrupts a stolen client secret except someone deliberately removing it.



# Week 2 (November 2026): OAuth 2.0 authorization code flow: the authorization request

The client starts the flow by redirecting the user’s browser to the Microsoft identity platform’s /authorize endpoint. The tenant is part of the URL path (/{tenant}/oauth2/v2.0/authorize) and identifies the directory the user signs in to.

Required parameters:

client_id: the application (client) ID assigned when the app was registered in Entra ID.
response_type: must be code for the authorization code flow.
redirect_uri: must exactly match one of the redirect URIs registered for the app. It is the client’s address, where the identity platform sends the authorization response.
scope: the permissions the client is requesting, which the user is asked to consent to if they have not already.

Recommended parameters:

response_mode: how the identity platform returns the authorization code: query (in the URL), fragment, or form_post.
state: a random value generated by the client and returned unchanged with the code. The client checks that it matches the value it sent. This confirms the response belongs to a request the client started, which protects against cross-site request forgery (CSRF).

Refresh tokens: to receive a refresh token in addition to the access token, the client must include offline_access in the scopes of the authorization request. Without it, the token endpoint returns only an access token and an ID token.

The difference between the access token and the ID token

The access token is what the client uses to access resources on a resource server. It is addressed to the resource server’s API and deals with authorization. The ID token deals with authentication. It describes a user’s sign-in: who signed in, when, and how.

The two tokens have different audiences. In my case, the audience of the access token is the Microsoft Graph API, whereas the audience of the ID token is the client itself, identified by its client ID.
 
### Interactive vs non-interactive sign-ins

**Interactive sign-in**
A sign-in is interactive when the user signs in to the authorization server
(Entra ID) and must do something to complete it: enter credentials, complete
MFA, or give consent.

**Non-interactive sign-in**
A sign-in is non-interactive when the client application obtains tokens on the
user's behalf without the user doing anything. Instead of credentials, the
client presents something it received from the authorization server after an
earlier interactive sign-in, such as an authorization code, a refresh token or
a session token. The sign-in is still recorded under the user's account, but
the user takes no action. A non-interactive sign-in therefore always depends
on an earlier interactive one.

**Evidence from the lab (Sentinel)**

Interactive sign-ins to the lab app (`SigninLogs`), times as displayed:

| Time | App | ClientAppUsed | AuthenticationRequirement | ConditionalAccessStatus | ResultType | Meaning |
|---|---|---|---|---|---|---|
| 11/20 03:58:43 | lab-authcode-flow | Browser | singleFactorAuthentication | notApplied | 0 | Sign-in succeeded |
| 11/20 03:58:58 | lab-authcode-flow | Browser | singleFactorAuthentication | notApplied | 65001 | Consent required: consent screen shown |
| 11/20 04:01:01 | lab-authcode-flow | Browser | singleFactorAuthentication | notApplied | 0 | Sign-in completed |
| 11/20 04:07:40 | lab-authcode-flow | Browser | singleFactorAuthentication | notApplied | 0 | New code requested |
| 11/20 04:21:43 | lab-authcode-flow | Browser | singleFactorAuthentication | notApplied | 0 | Sign-in after consent was revoked |
| 11/20 04:22:24 | lab-authcode-flow | Browser | singleFactorAuthentication | notApplied | 50140 | "Stay signed in?" prompt |

Every row has the user present in a browser, single-factor authentication, and
no Conditional Access policy applied.

Non-interactive sign-ins (`AADNonInteractiveUserSignInLogs`):

| App | ClientAppUsed | IncomingTokenType | ResultType | Meaning |
|---|---|---|---|---|
| lab-authcode-flow | Browser | none | 70008 | Code redemption failed: code expired or already used |
| lab-authcode-flow | Browser | none | 70008 | Code redemption failed: code expired or already used |
| lab-authcode-flow | Browser | none | 0 | Code redeemed for tokens (the curl POST to `/token`) |
| Microsoft Authentication Broker | Mobile Apps and Desktop clients | primaryRefreshToken | 0 | Broker on a device silently obtaining tokens with a Primary Refresh Token |
| Graph Explorer | Browser | none | 0 | Graph Explorer obtaining a token silently |

Findings:
- Redeeming the authorization code at the token endpoint is logged as a
  non-interactive sign-in. The user is not involved in that step: the client
  presents the code it received from the interactive sign-in.
- The two `70008` failures match the lab's main pitfall: an authorization code
  is single-use and expires after about 10 minutes.
- No refresh-token renewals appear for the lab app, because `offline_access`
  was not requested and no refresh token was issued.
- The `primaryRefreshToken` rows show the other common source of
  non-interactive sign-ins: a device broker reusing a device-level token to
  obtain new tokens with no user action.

**Why a SOC cares**
An attacker holding a stolen refresh token can obtain access tokens with at
least the same scopes as the original client, without the user doing anything
and without a new MFA prompt. These sign-ins appear only in the
non-interactive table, so an analyst watching interactive sign-ins alone will
miss them. To contain this, the SOC must revoke the compromised user's
sessions and reset the user's password. Access tokens already issued remain
valid until they expire.

# Week 2 build (November 2026): one report, two directories

I built the same user report twice: `list_users.py` against Entra ID through Microsoft Graph, and `ad_users.py` against Active Directory through LDAP. Production AD is out of scope for my lab work, so the AD script runs against a lab domain controller I built on a Windows Server VM in Azure, reached over LDAPS with certificate validation.

To reuse my week 1 code, I moved the token logic in `graph_auth.py` into a function, `get_token()`, and put the lines that print the claims under `if __name__ == "__main__":`. The file now does nothing when imported except make the function available.

### Five differences between the two directories

**1. How the script proves who it is**

- Entra ID: the app ID and secret go to the sign-in service, not to Graph. The service returns a token, and the script presents that token on every request. Graph never sees the secret.
- Active Directory: the script sends a username and password directly to the directory at the start of the connection. This is the bind. The connection stays authenticated afterwards.

**2. How I ask for objects and fields**

- Entra ID: the address path selects the type of object (`/users`), and the `$select` parameter lists the fields.
- Active Directory: the search base says where to look, the filter says which objects (`(&(objectClass=user)(objectCategory=person))`), and the attributes list says which fields.

**3. How paging works**

- Entra ID: each reply contains `@odata.nextLink`, the address of the next page. I wrote the loop myself and stopped when the key was missing.
- Active Directory: I set `paged_size` and the `ldap3` library fetched every page for me. Without paging, AD returns at most 1,000 results.

**4. How dates are stored**

- Entra ID: readable text in a standard format, for example `2026-11-10T14:03:22Z`. No conversion needed.
- Active Directory: a count of 100-nanosecond intervals since January 1, 1601. I divide by 10 to get microseconds and add that to the 1601 start date. An empty value means the account has never signed in.

**5. How "disabled" is represented**

- Entra ID: a property, `accountEnabled`, that is true or false.
- Active Directory: one flag, worth 2, inside `userAccountControl`, a single number that holds many settings. I test it with `& 2` instead of comparing the whole number, because other flags can be set at the same time.

### What went wrong and what I learned

- A failed bind returned `invalidCredentials`. The code after `data` in the server's message gave the real reason: `52e` means the account exists and the password is wrong.
- Mixing tabs and spaces stopped Python with `TabError`. I converted the file to spaces and set my editor to insert spaces.
- I ran a server command on my own PC by mistake. I now run `hostname` first when I have a remote session open.
- A certificate is tied to the server's name, so I connect to the lab server by name and trust its certificate authority explicitly. I did not turn validation off.
