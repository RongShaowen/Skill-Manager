"""Single source of truth for the application version.

app.py, ui/sidebar.py and the release workflow read the version
from here. installer.iss carries a matching default that the
release workflow overrides with /DMyAppVersion and CI verifies
against this file (tests/test_version.py).
"""

__version__ = "2.0.0"
