from onetoo_search.util import tokenize

def test_tokenize_basic():
    assert tokenize("Trust-First Web Standard!") == ["trust","first","web","standard"]
