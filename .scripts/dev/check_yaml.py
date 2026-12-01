# ///////////////////////////////////////////////////////////////
# CHECK_YAML - Pre-commit hook: YAML syntax validator
# Project: ezqt-app
# ///////////////////////////////////////////////////////////////

"""Pre-commit hook: validate YAML syntax."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import sys

# Third-party
import yaml

# ///////////////////////////////////////////////////////////////

rc = 0
for path in sys.argv[1:]:
    try:
        with open(path, encoding="utf-8") as f:
            # BaseLoader accepts MkDocs tags without executing Python constructors.
            yaml.compose(f, Loader=yaml.BaseLoader)
    except yaml.YAMLError as exc:
        print(f"{path}: {exc}")
        rc = 1
    except OSError as exc:
        print(f"{path}: {exc}")
        rc = 1

sys.exit(rc)
