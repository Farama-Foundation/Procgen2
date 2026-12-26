from .native_lifecycle import check_native_lifecycle


def test_jumper_native_lifecycle():
    check_native_lifecycle("procgen2/Jumper-v0", action=5)
