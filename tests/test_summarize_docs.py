import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
import summarize_docs


def test_no_txt_files_exits(tmp_path):
    """main() exits with SystemExit(1) when no .txt files exist in DATA_DIR."""
    with patch("summarize_docs.DATA_DIR", tmp_path):
        with pytest.raises(SystemExit) as exc_info:
            summarize_docs.main()
    assert exc_info.value.code == 1
