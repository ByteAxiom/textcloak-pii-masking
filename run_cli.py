#-------------------------------------------#
# Start the terminal app: python run_cli.py
#-------------------------------------------#

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from textcloak.cli.app import main  # noqa: E402

if __name__ == "__main__":
    main()
