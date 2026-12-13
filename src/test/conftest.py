import json
import os
 
import pytest
 
 
@pytest.fixture
def bloom_dir(tmp_path):
    """A folder holding a miniature bloom.json (one or two verbs per level).
    Returned with a trailing separator because BloomTaxonomy uses DIR + 'bloom.json'."""
    verbs = {
        "Remembering": ["define"],
        "Understanding": ["explain"],
        "Applying": ["use"],
        "Analyzing": ["compare"],
        "Evaluating": ["evaluate"],
        "Creating": ["create"],
    }
    data = {
        "Levels": {name: {"verbs": {"verbs": v, "weight": 1.0}} for name, v in verbs.items()},
        "Title": {"weight": 2.0, "length": 100},
        "Body": {"weight": 1.0, "length": 500},
    }
    folder = tmp_path / "cfg"
    folder.mkdir()
    (folder / "bloom.json").write_text(json.dumps(data))
    return str(folder) + os.sep
 