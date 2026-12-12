"""Abstract base class shared by all electronic devices."""

from abc import ABC, abstractmethod


class ElectronicDevice(ABC):
    """Any device that can be powered on and off and described as text."""

    def __init__(self) -> None:
        """Create the device in the powered-off state."""
        self.__status: bool = False

    @property
    def is_on(self) -> bool:
        """Return True when the device is powered on."""
        return self.__status

    def power(self) -> None:
        """Turn the device on if it is off, or off if it is on."""
        self.__status = not self.__status

    @abstractmethod
    def __str__(self) -> str:
        """Return a text description of the device (implemented by subclasses)."""
