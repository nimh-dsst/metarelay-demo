"""Complete MetaRelay's LabArchives browser login from a terminal."""

from getpass import getpass
from urllib.parse import parse_qsl, urlsplit

from metarelay import AuthenticationError, Session, begin_login, complete_login
from metarelay.backends.labarchives import LabArchivesConfig

DEFAULT_CALLBACK_URL = "http://127.0.0.1:8765/callback"


def login(callback_url: str = DEFAULT_CALLBACK_URL) -> Session:
    config = LabArchivesConfig()
    api_url = config.api_url or "https://api.labarchives.com"
    destination = f"labarchives://{urlsplit(api_url).netloc}"
    challenge = begin_login(destination, callback_url, config)
    print("Open this LabArchives login link in your browser:")
    print(challenge.auth_url, flush=True)
    print(
        "After signing in, copy the full redirect URL from the address bar. "
        "A connection error at the local callback address is expected; "
        "this script does not run a callback server."
    )
    redirected = getpass("Paste the full redirect URL here (input hidden): ").strip()
    actual = urlsplit(redirected)
    expected = urlsplit(callback_url)
    if (actual.scheme, actual.netloc, actual.path) != (
        expected.scheme, expected.netloc, expected.path
    ):
        raise AuthenticationError("The pasted URL does not match the requested callback address.")
    params = dict(parse_qsl(actual.query, keep_blank_values=True))
    return complete_login(challenge, params, config)
