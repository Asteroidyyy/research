from data_providers.index_selector import select_reference_index


def test_select_chinext_for_300():
    assert select_reference_index("300442")["code"] == "399006"


def test_select_star50_for_688():
    assert select_reference_index("688008")["code"] == "000688"


def test_select_shanghai_for_600():
    assert select_reference_index("600875")["code"] == "000001"


def test_select_shanghai_for_601():
    assert select_reference_index("601899")["code"] == "000001"


def test_select_csi300_for_002():
    assert select_reference_index("002475")["code"] == "000300"
