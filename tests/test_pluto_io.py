import pytest

from radar import pluto_io


BAD_REQUESTS = [
    ({"fc": 2.5e9},              "fc above ISM band"),
    ({"fc": 2.39e9},             "fc below ISM band"),
    ({"fc": float("nan")},       "fc is NaN"),
    ({"tx_atten_db": -10},       "TX too loud"),
    ({"tx_atten_db": float("nan")}, "TX atten is NaN"),
]


@pytest.mark.parametrize(
    "kwargs",
    [case for case, _ in BAD_REQUESTS],
    ids=[label for _, label in BAD_REQUESTS],
)
def test_configure_rejects_before_touching_device(kwargs):
    # sdr=None: if the check ran AFTER a device write, we'd get
    # AttributeError ('NoneType' has no attribute ...) instead of ValueError,
    # and this test would fail. So passing proves "validate first".
    with pytest.raises(ValueError):
        pluto_io.configure(None, **kwargs)