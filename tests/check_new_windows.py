"""Goes online. Run at GitHub after forget-certificates.ps1: connects the way a new Windows PC would have to."""
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import online


def reach(link, **how):
    try:
        with urllib.request.urlopen(link, timeout=20, **how) as reply:
            return str(reply.status)
    except Exception as err:
        return str(err)


plain, ours = reach("https://github.com"), reach("https://github.com", context=online.context())
fake = reach("https://self-signed.badssl.com", context=online.context())
print("Plain Python: %s\nThis program: %s\nA site with a bad certificate: %s" % (plain, ours, fake))
if "CERTIFICATE_VERIFY_FAILED" not in plain:
    sys.exit("Plain Python was not turned away, so this does not copy a new PC")
if ours != "200":
    sys.exit("The program could not connect")
if fake == "200":
    sys.exit("The program accepted a bad certificate")
