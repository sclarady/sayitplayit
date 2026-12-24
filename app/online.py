"""How the program connects to web sites safely."""
import ssl
import sys


def context():
    """The rules for checking that a web site is who it says it is.

    Windows starts with few certificates and adds others later. Python only looks at the ones already there, so on a new
    PC it turns good sites away. The Windows program brings its own set (certifi), used along with the ones Windows has.
    """
    rules = ssl.create_default_context()
    if sys.platform == "win32":
        try:
            import certifi
            rules.load_verify_locations(certifi.where())
        except (ImportError, OSError):      # run from the source without it, or the file is gone
            pass
    return rules
