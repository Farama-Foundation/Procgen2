from .native_lifecycle import check_native_lifecycle


def test_chaser_native_lifecycle():
    check_native_lifecycle("procgen2/Chaser-v0", action=5)
