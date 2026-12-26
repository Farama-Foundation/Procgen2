from .native_lifecycle import check_native_lifecycle


def test_caveflyer_native_lifecycle():
    check_native_lifecycle("procgen2/CaveFlyer-v0", action=9)
