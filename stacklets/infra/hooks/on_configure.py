"""First run: say what infra takes on, then ask for DNS credentials if needed.

Infra is DNS and the entry point for the whole home network, which no
other stacklet is, so its first setup says so once, as a form that needs a
yes (ADR-021): in a terminal a question, without one
`--answer understood=yes`. A no installs nothing.

With `[core] dns_provider` set and its credentials not all stored, they
are asked next, as secrets: read without echo in a terminal, from
`--answers <file>` or stdin otherwise, and kept only in the secret store.
A token provider answers `dns_token`; Route53 answers `aws_access_key_id`
and `aws_secret_access_key`. `stack infra dns-token` replaces them later;
on_start stops a start that lacks one.
"""

from stack.caddy import DNS_CREDENTIALS
from stack.forms import Form
from stack.hooks import Cancelled

from ..dns_token import TOKEN_KIND

NETWORK_WARNING = (
    "Infrastructure runs DNS and the entry point for your whole network. "
    "Once your router hands out this Mac as its DNS server, every device "
    "depends on it: when the Mac or AdGuard is down, nothing on the network "
    "resolves names. Setting it up takes some networking knowledge (your "
    "router's DHCP and DNS settings, DNS records, a domain at a DNS provider "
    "for HTTPS). Read stacklets/infra/README.md first, and note your router's "
    "current DNS setting so you can go back to it."
)

NETWORK = Form(
    id="infra.network",
    title="Infrastructure",
    text=NETWORK_WARNING,
    schema={
        "type": "object",
        "properties": {
            "understood": {
                "type": "boolean",
                "title": "Set up DNS and the entry point for the whole network?",
                "default": False,
            },
        },
        "required": ["understood"],
    },
)


# The answer key of each secret. A token keeps the key it always had.
_ANSWER = {"DNS_API_TOKEN": "dns_token"}


def _answer_key(secret: str) -> str:
    return _ANSWER.get(secret, secret.lower())


def _title(secret: str) -> str:
    return "DNS API token" if secret == "DNS_API_TOKEN" else secret


def _token_form(provider: str) -> Form:
    kind = TOKEN_KIND.get(provider, "an API token")
    secrets = DNS_CREDENTIALS[provider]
    return Form(
        id="infra.dns-token",
        title="DNS provider credentials",
        text=(f"HTTPS through {provider} needs {kind}. Caddy uses it to prove "
              "you own the domain when it asks Let's Encrypt for certificates. "
              "It is kept in the stack's secret store, never in stack.toml."),
        schema={
            "type": "object",
            "properties": {
                _answer_key(name): {
                    "type": "string",
                    "title": _title(name),
                    "writeOnly": True,
                    "pattern": r"\S",
                    "x-pattern-error": f"{_title(name)} is empty.",
                }
                for name in secrets
            },
            "required": [_answer_key(name) for name in secrets],
        },
    )


def questions(ctx, answers):
    if ctx.stack._is_first_run(ctx.stacklet_id) and (open_form := NETWORK.pending(answers)):
        return open_form
    if answers.get("understood") is False:
        return None
    provider = ctx.stack._cfg("core", "dns_provider")
    if provider in DNS_CREDENTIALS and not all(
            ctx.secret(name) for name in DNS_CREDENTIALS[provider]):
        return _token_form(provider).pending(answers)
    return None


def apply(ctx, answers):
    if answers.get("understood") is False:
        raise Cancelled("Cancelled. Infrastructure was not set up.")
    provider = ctx.stack._cfg("core", "dns_provider")
    for name in DNS_CREDENTIALS.get(provider, ()):
        if _answer_key(name) not in answers:
            continue
        value = answers[_answer_key(name)].strip()
        ctx.secret(name, value)
        # The value itself is never printed. Its length tells a complete
        # paste from a truncated one.
        ctx.step(f"{_title(name)} stored ({len(value)} characters)")
