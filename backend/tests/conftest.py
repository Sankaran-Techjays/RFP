import sys
from unittest.mock import MagicMock

# Mock google.generativeai before it's imported by any module
mock_genai = MagicMock()
sys.modules['google.generativeai'] = mock_genai
sys.modules['google'] = MagicMock()
sys.modules['google.ai'] = MagicMock()
sys.modules['google.ai.generativelanguage'] = MagicMock()
