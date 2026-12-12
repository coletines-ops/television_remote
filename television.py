"""Television models: a basic Television and a SmartTelevision that extends it."""

from typing import Iterable, Optional

from device import ElectronicDevice


class InvalidChannelError(ValueError):
    """Raised when a requested channel is not a valid channel number."""


class Television(ElectronicDevice):
    """A television with power, mute, channel and volume controls.

    All state is private; read it through the read-only properties.
    """

    MIN_VOLUME: int = 0
    MAX_VOLUME: int = 2
    MIN_CHANNEL: int = 0
    MAX_CHANNEL: int = 3

    def __init__(self, max_channel: int = MAX_CHANNEL, max_volume: int = MAX_VOLUME) -> None:
        """Set the default state (off, unmuted, minimum volume and channel).

        Args:
            max_channel: Highest channel number this tv has.
            max_volume: Highest volume level this tv has.

        Raises:
            ValueError: If a maximum is not above its minimum.
        """
        super().__init__()
        if max_channel <= Television.MIN_CHANNEL or max_volume <= Television.MIN_VOLUME:
            raise ValueError("Maximum channel and volume must be above their minimums.")
        self.__max_channel: int = max_channel
        self.__max_volume: int = max_volume
        self.__muted: bool = False
        self.__volume: int = Television.MIN_VOLUME
        self.__channel: int = Television.MIN_CHANNEL

    @property
    def is_muted(self) -> bool:
        """Return True when the tv is muted."""
        return self.__muted

    @property
    def volume(self) -> int:
        """Return the stored volume level (unaffected by mute)."""
        return self.__volume

    @property
    def channel(self) -> int:
        """Return the current channel."""
        return self.__channel

    @property
    def max_channel(self) -> int:
        """Return the highest channel number."""
        return self.__max_channel

    @property
    def max_volume(self) -> int:
        """Return the highest volume level."""
        return self.__max_volume

    def mute(self) -> None:
        """Mute or unmute the tv. Does nothing when the tv is off."""
        if self.is_on:
            self.__muted = not self.__muted

    def channel_up(self) -> None:
        """Increase the channel when on, wrapping to the minimum after the maximum."""
        if self.is_on:
            if self.__channel == self.__max_channel:
                self.__channel = Television.MIN_CHANNEL
            else:
                self.__channel += 1

    def channel_down(self) -> None:
        """Decrease the channel when on, wrapping to the maximum after the minimum."""
        if self.is_on:
            if self.__channel == Television.MIN_CHANNEL:
                self.__channel = self.__max_channel
            else:
                self.__channel -= 1

    def set_channel(self, channel: int) -> None:
        """Jump directly to a channel when the tv is on.

        Args:
            channel: The channel number to switch to.

        Raises:
            InvalidChannelError: If the channel is outside the valid range.
        """
        if not Television.MIN_CHANNEL <= channel <= self.__max_channel:
            raise InvalidChannelError(
                f"Channel must be between {Television.MIN_CHANNEL} and {self.__max_channel}."
            )
        if self.is_on:
            self.__channel = channel

    def volume_up(self) -> None:
        """Increase the volume when on (unmutes first). Stays at the maximum."""
        if self.is_on:
            self.__muted = False
            if self.__volume < self.__max_volume:
                self.__volume += 1

    def volume_down(self) -> None:
        """Decrease the volume when on (unmutes first). Stays at the minimum."""
        if self.is_on:
            self.__muted = False
            if self.__volume > Television.MIN_VOLUME:
                self.__volume -= 1

    def __str__(self) -> str:
        """Return 'Power = [status], Channel = [channel], Volume = [volume]'.

        Volume is shown as the minimum while the tv is muted.

        Returns:
            The formatted tv details.
        """
        shown_volume = Television.MIN_VOLUME if self.__muted else self.__volume
        return f"Power = {self.is_on}, Channel = {self.__channel}, Volume = {shown_volume}"


DEFAULT_CHANNEL_LINEUP: dict[int, str] = {0: "News", 1: "Sports", 2: "Movies", 3: "Kids"}


class SmartTelevision(Television):
    """A Television with named channels, previous-channel recall, and favorites."""

    def __init__(self, channel_names: Optional[dict[int, str]] = None,
                 max_volume: int = Television.MAX_VOLUME) -> None:
        """Create a smart tv.

        Args:
            channel_names: Mapping of channel number to name. Defaults to a 4-channel lineup.
            max_volume: Highest volume level.
        """
        names = dict(channel_names) if channel_names else dict(DEFAULT_CHANNEL_LINEUP)
        super().__init__(max_channel=max(names), max_volume=max_volume)
        self.__channel_names: dict[int, str] = names
        self.__previous_channel: Optional[int] = None
        self.__favorites: set[int] = set()

    @property
    def channel_name(self) -> str:
        """Return the name of the current channel."""
        return self.name_of(self.channel)

    @property
    def previous_channel(self) -> Optional[int]:
        """Return the channel watched before the current one, or None."""
        return self.__previous_channel

    @property
    def favorites(self) -> list[int]:
        """Return the favorite channels in ascending order."""
        return sorted(self.__favorites)

    @property
    def is_favorite(self) -> bool:
        """Return True when the current channel is a favorite."""
        return self.channel in self.__favorites

    def name_of(self, channel: int) -> str:
        """Look up a channel's name.

        Args:
            channel: The channel number.

        Returns:
            The channel name, or 'Channel N' if it has none.
        """
        return self.__channel_names.get(channel, f"Channel {channel}")

    def set_favorites(self, channels: Iterable[int]) -> None:
        """Replace the favorites, ignoring channels that do not exist.

        Args:
            channels: Channel numbers to mark as favorites.
        """
        self.__favorites = {c for c in channels if Television.MIN_CHANNEL <= c <= self.max_channel}

    def toggle_favorite(self) -> None:
        """Add or remove the current channel from the favorites. Does nothing when off."""
        if self.is_on:
            self.__favorites ^= {self.channel}

    def recall_previous_channel(self) -> None:
        """Switch back to the previous channel when on and one exists."""
        if self.is_on and self.__previous_channel is not None:
            self.set_channel(self.__previous_channel)

    def channel_up(self) -> None:
        """Increase the channel and remember where we came from."""
        old_channel = self.channel
        super().channel_up()
        self.__remember(old_channel)

    def channel_down(self) -> None:
        """Decrease the channel and remember where we came from."""
        old_channel = self.channel
        super().channel_down()
        self.__remember(old_channel)

    def set_channel(self, channel: int) -> None:
        """Jump to a channel and remember where we came from.

        Args:
            channel: The channel number to switch to.

        Raises:
            InvalidChannelError: If the channel is outside the valid range.
        """
        old_channel = self.channel
        super().set_channel(channel)
        self.__remember(old_channel)

    def __remember(self, old_channel: int) -> None:
        """Store the old channel as 'previous' if the channel actually changed.

        Args:
            old_channel: The channel before the change.
        """
        if self.channel != old_channel:
            self.__previous_channel = old_channel

    def __str__(self) -> str:
        """Return the base tv details followed by the channel name.

        Returns:
            The formatted tv details including 'Name = [channel name]'.
        """
        return f"{super().__str__()}, Name = {self.channel_name}"
