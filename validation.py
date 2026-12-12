"""Validation of keyboard input coming from the GUI."""

from television import InvalidChannelError


def parse_channel(text: str, minimum: int, maximum: int) -> int:
    """Convert typed text into a valid channel number.

    Args:
        text: Raw text from the channel entry box.
        minimum: Lowest allowed channel.
        maximum: Highest allowed channel.

    Returns:
        The channel as an integer.

    Raises:
        InvalidChannelError: If the text is empty, not a whole number, or out of range.
    """
    cleaned = text.strip()
    if not cleaned:
        raise InvalidChannelError("Enter a channel number first.")
    if not cleaned.isdigit():
        raise InvalidChannelError("Channel must be a whole number.")
    channel = int(cleaned)
    if not minimum <= channel <= maximum:
        raise InvalidChannelError(f"Channel must be between {minimum} and {maximum}.")
    return channel
