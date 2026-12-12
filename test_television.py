"""Pytest unit tests for the Television class."""

import pytest

from television import InvalidChannelError, SmartTelevision, Television
from device import ElectronicDevice
from validation import parse_channel


@pytest.fixture
def tv() -> Television:
    """Provide a fresh Television for each test."""
    return Television()


@pytest.fixture
def tv_on(tv: Television) -> Television:
    """Provide a Television that has been powered on."""
    tv.power()
    return tv


def test_init(tv: Television) -> None:
    """Default status, channel and volume values."""
    assert str(tv) == "Power = False, Channel = 0, Volume = 0"


def test_power_on(tv: Television) -> None:
    """Details when the tv is on."""
    tv.power()
    assert str(tv) == "Power = True, Channel = 0, Volume = 0"


def test_power_off(tv_on: Television) -> None:
    """Details when the tv is turned back off."""
    tv_on.power()
    assert str(tv_on) == "Power = False, Channel = 0, Volume = 0"


def test_mute_on_volume_up_then_muted(tv_on: Television) -> None:
    """Details when on, volume increased once, then muted."""
    tv_on.volume_up()
    tv_on.mute()
    assert str(tv_on) == "Power = True, Channel = 0, Volume = 0"


def test_mute_on_and_unmuted(tv_on: Television) -> None:
    """Details when on, volume increased, muted, then unmuted."""
    tv_on.volume_up()
    tv_on.mute()
    tv_on.mute()
    assert str(tv_on) == "Power = True, Channel = 0, Volume = 1"


def test_mute_off_and_muted(tv: Television) -> None:
    """Details when off and mute is pressed."""
    tv.mute()
    assert str(tv) == "Power = False, Channel = 0, Volume = 0"


def test_mute_off_and_unmuted(tv_on: Television) -> None:
    """Details when muted, then powered off, then mute pressed again."""
    tv_on.volume_up()
    tv_on.mute()
    tv_on.power()
    tv_on.mute()
    assert str(tv_on) == "Power = False, Channel = 0, Volume = 0"


def test_channel_up_off(tv: Television) -> None:
    """Channel does not change when the tv is off."""
    tv.channel_up()
    assert str(tv) == "Power = False, Channel = 0, Volume = 0"


def test_channel_up_on(tv_on: Television) -> None:
    """Channel increases when the tv is on."""
    tv_on.channel_up()
    assert str(tv_on) == "Power = True, Channel = 1, Volume = 0"


def test_channel_up_past_maximum(tv_on: Television) -> None:
    """Channel wraps to the minimum after the maximum."""
    for _ in range(Television.MAX_CHANNEL + 1):
        tv_on.channel_up()
    assert str(tv_on) == "Power = True, Channel = 0, Volume = 0"


def test_channel_down_off(tv: Television) -> None:
    """Channel does not change when the tv is off."""
    tv.channel_down()
    assert str(tv) == "Power = False, Channel = 0, Volume = 0"


def test_channel_down_past_minimum(tv_on: Television) -> None:
    """Channel wraps to the maximum after the minimum."""
    tv_on.channel_down()
    assert str(tv_on) == "Power = True, Channel = 3, Volume = 0"


def test_volume_up_off(tv: Television) -> None:
    """Volume does not change when the tv is off."""
    tv.volume_up()
    assert str(tv) == "Power = False, Channel = 0, Volume = 0"


def test_volume_up_on(tv_on: Television) -> None:
    """Volume increases when the tv is on."""
    tv_on.volume_up()
    assert str(tv_on) == "Power = True, Channel = 0, Volume = 1"


def test_volume_up_muted(tv_on: Television) -> None:
    """Volume up while muted unmutes and increases the volume."""
    tv_on.volume_up()
    tv_on.mute()
    tv_on.volume_up()
    assert str(tv_on) == "Power = True, Channel = 0, Volume = 2"


def test_volume_up_past_maximum(tv_on: Television) -> None:
    """Volume stays at the maximum."""
    for _ in range(Television.MAX_VOLUME + 2):
        tv_on.volume_up()
    assert str(tv_on) == "Power = True, Channel = 0, Volume = 2"


def test_volume_down_off(tv: Television) -> None:
    """Volume does not change when the tv is off."""
    tv.volume_down()
    assert str(tv) == "Power = False, Channel = 0, Volume = 0"


def test_volume_down_on(tv_on: Television) -> None:
    """Volume decreases from the maximum when the tv is on."""
    tv_on.volume_up()
    tv_on.volume_up()
    tv_on.volume_down()
    assert str(tv_on) == "Power = True, Channel = 0, Volume = 1"


def test_volume_down_muted(tv_on: Television) -> None:
    """Volume down while muted unmutes and decreases the volume."""
    tv_on.volume_up()
    tv_on.volume_up()
    tv_on.mute()
    tv_on.volume_down()
    assert str(tv_on) == "Power = True, Channel = 0, Volume = 1"


def test_volume_down_past_minimum(tv_on: Television) -> None:
    """Volume stays at the minimum."""
    tv_on.volume_down()
    assert str(tv_on) == "Power = True, Channel = 0, Volume = 0"


def test_set_channel_on(tv_on: Television) -> None:
    """Jumping to a valid channel works when the tv is on."""
    tv_on.set_channel(2)
    assert tv_on.channel == 2


def test_set_channel_off(tv: Television) -> None:
    """Jumping to a channel is ignored when the tv is off."""
    tv.set_channel(2)
    assert tv.channel == 0


@pytest.mark.parametrize("bad_channel", [-1, 4, 99])
def test_set_channel_invalid(tv_on: Television, bad_channel: int) -> None:
    """Out-of-range channels raise InvalidChannelError."""
    with pytest.raises(InvalidChannelError):
        tv_on.set_channel(bad_channel)


def test_properties_are_read_only(tv: Television) -> None:
    """State cannot be changed directly through properties."""
    with pytest.raises(AttributeError):
        tv.volume = 2  # type: ignore[misc]


def test_smart_television_is_a_television() -> None:
    """SmartTelevision inherits from Television."""
    assert isinstance(SmartTelevision(), Television)


def test_smart_television_channel_name_and_str() -> None:
    """SmartTelevision reports the channel name."""
    smart = SmartTelevision()
    smart.power()
    smart.channel_up()
    assert smart.channel_name == "Sports"
    assert str(smart) == "Power = True, Channel = 1, Volume = 0, Name = Sports"


@pytest.mark.parametrize("text, expected", [("0", 0), (" 3 ", 3), ("2", 2)])
def test_parse_channel_valid(text: str, expected: int) -> None:
    """Valid text becomes a channel number."""
    assert parse_channel(text, 0, 3) == expected


@pytest.mark.parametrize("text", ["", "   ", "abc", "-1", "1.5", "4", "10"])
def test_parse_channel_invalid(text: str) -> None:
    """Bad text raises InvalidChannelError."""
    with pytest.raises(InvalidChannelError):
        parse_channel(text, 0, 3)


def test_television_is_an_electronic_device(tv: Television) -> None:
    """Television inherits from the abstract ElectronicDevice."""
    assert isinstance(tv, ElectronicDevice)


def test_electronic_device_cannot_be_instantiated() -> None:
    """The abstract base class cannot be created directly."""
    with pytest.raises(TypeError):
        ElectronicDevice()  # type: ignore[abstract]


def test_custom_limits_are_used() -> None:
    """A tv built with custom maximums wraps and clamps at those maximums."""
    big_tv = Television(max_channel=9, max_volume=10)
    big_tv.power()
    big_tv.channel_down()
    assert big_tv.channel == 9
    for _ in range(15):
        big_tv.volume_up()
    assert big_tv.volume == 10


@pytest.mark.parametrize("max_channel, max_volume", [(0, 2), (3, 0), (-1, 5)])
def test_invalid_limits_rejected(max_channel: int, max_volume: int) -> None:
    """Maximums must be above the minimums."""
    with pytest.raises(ValueError):
        Television(max_channel=max_channel, max_volume=max_volume)


def test_smart_tv_uses_custom_lineup() -> None:
    """Max channel comes from the lineup."""
    smart = SmartTelevision({0: "A", 1: "B", 2: "C", 3: "D", 4: "E"}, max_volume=10)
    assert smart.max_channel == 4
    assert smart.max_volume == 10
    assert smart.name_of(4) == "E"
    assert smart.name_of(99) == "Channel 99"


def test_previous_channel_recall() -> None:
    """Recall swaps back to the earlier channel."""
    smart = SmartTelevision()
    smart.power()
    smart.set_channel(2)
    smart.channel_up()
    assert smart.previous_channel == 2
    smart.recall_previous_channel()
    assert smart.channel == 2 and smart.previous_channel == 3


def test_previous_channel_none_at_start() -> None:
    """Recall does nothing when there is no previous channel."""
    smart = SmartTelevision()
    smart.power()
    smart.recall_previous_channel()
    assert smart.channel == 0 and smart.previous_channel is None


def test_favorites_toggle_and_off_behavior() -> None:
    """Favorites toggle when on and are ignored when off."""
    smart = SmartTelevision()
    smart.toggle_favorite()
    assert smart.favorites == []
    smart.power()
    smart.set_channel(2)
    smart.toggle_favorite()
    assert smart.favorites == [2] and smart.is_favorite
    smart.toggle_favorite()
    assert smart.favorites == [] and not smart.is_favorite


def test_set_favorites_ignores_invalid_channels() -> None:
    """Stored favorites outside the lineup are dropped."""
    smart = SmartTelevision()
    smart.set_favorites([1, 3, 7, -2])
    assert smart.favorites == [1, 3]
