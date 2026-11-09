"""What each DNS provider's credentials are, in the words of its console.

With `[core] dns_provider` set, Caddy obtains its certificates by writing
a TXT record through the provider's API, and needs credentials for it.
Both places that ask for them say which: the setup question
(`hooks/on_configure.py`) and `stack infra dns-token`, which replaces them.
The secret names each provider needs are `stack.caddy.DNS_CREDENTIALS`.
"""

# What each provider's Caddy plugin authenticates with. Hetzner's plugin
# talks to the Hetzner Cloud API, so a token from the older DNS Console
# does not work.
TOKEN_KIND = {
    "hetzner": "a Hetzner Cloud API token with Read & Write access, created in "
               "the Console project that holds the zone (Security > API tokens)",
    "cloudflare": "a Cloudflare API token with Zone.Zone:Read and Zone.DNS:Edit "
                  "on the zone",
    "route53": "an AWS access key ID and secret access key with Route53 "
               "permissions for the zone (see stacklets/infra/README.md)",
}
