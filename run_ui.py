#---------------------------------------------#
# Start the web page: streamlit run run_ui.py
#---------------------------------------------#

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from textcloak.ui.streamlit_app import main  # noqa: E402

main()
