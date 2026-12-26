from .native_lifecycle import check_native_lifecycle


def test_bossfight_native_lifecycle():
    check_native_lifecycle("procgen2/BossFight-v0", action=9)
