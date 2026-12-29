"""ResolveNexa AI — interactive workspace page."""

import os
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

from complaint_system.secrets_bridge import apply_secrets

apply_secrets()

from complaint_system.ui.app import main

if __name__ == "__main__":
    main()
